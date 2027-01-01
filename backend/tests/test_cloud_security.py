"""Cloud mode security, isolation, persistence, provenance, Copilot, and backup tests."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CLOUD_ROOT = ROOT / '.cloud-data'


def _run_cloud_probe() -> dict:
    """Run cloud-mode FastAPI app in an isolated subprocess against .cloud-data."""
    script = r"""
import concurrent.futures, ctypes, json, os, pathlib, sys, tempfile, time
from pathlib import Path

root = Path(os.environ['MULE_TEST_ROOT']).resolve()
cloud_root = root / '.cloud-data'
tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
state_dir = Path(tmp.name)
db_path = state_dir / 'cloud.sqlite'
bak_dir = state_dir / 'backups'

sys.path.insert(0, str(root))
import shutil
cloud_root = Path(shutil.copytree(cloud_root,state_dir/'bundle',ignore=shutil.ignore_patterns('*.sqlite*')))
os.chdir(cloud_root)

import hashlib, secrets
code = 'Test-MuleTrace-9A-Access-Code!'
_salt = secrets.token_hex(16)
_digest = hashlib.pbkdf2_hmac('sha256', code.encode('utf-8'), bytes.fromhex(_salt), 260_000).hex()
_code_hash = f'pbkdf2_sha256$260000${_salt}${_digest}'

os.environ.update({
    'MULE_MODE': 'cloud',
    'MULE_DB': str(db_path),
    'MULE_SUBSET_MANIFEST': str(cloud_root / 'subset.json'),
    'MULE_SESSION_SECRET': 's' * 48,
    'MULE_ACCESS_CODE_HASH': _code_hash,
    'MULE_ORIGIN': 'https://demo.muletrace.example',
    'MULE_ALLOWED_ORIGINS': 'https://demo.muletrace.example',
    'MULE_ALLOWED_HOSTS': 'api.muletrace.example,testserver',
    'MULE_TRUST_PROXY': 'true',
    'MULE_FORCE_HTTPS': 'true',
    'MULE_COOKIE_SECURE': 'true',
    'MULE_COOKIE_SAMESITE': 'lax',
    'MULE_DUCKDB_MEMORY_LIMIT': '256MB',
    'MULE_DUCKDB_THREADS': '1',
    'MULE_DUCKDB_TEMP_DIR': str(state_dir / 'spill'),
    'COPILOT_PROVIDER': 'gemini',
    'COPILOT_ALLOW_CLOUD_LLM': 'false',
    'GEMINI_API_KEY': 'fake-key-must-stay-disabled',
    'GEMINI_MODEL': 'gemini-2.5-flash',
})

# Copy configs & code symlinks? No, pass cwd via chdir only for data/artifacts/reports/docs,
# wait: configs/ is in repo root! Copy configs into temp working dir or verify.
import shutil
for sub in ('configs',):
    if not (cloud_root / sub).exists():
        shutil.copytree(root / sub, cloud_root / sub)

t0 = time.perf_counter()
from fastapi.testclient import TestClient
from backend.app.main import app
import_ms = round((time.perf_counter() - t0) * 1000, 1)

def rss_bytes():
    if sys.platform == 'win32':
        c = (ctypes.c_size_t * 10)()
        ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(-1), ctypes.byref(c), ctypes.sizeof(c))
        return int(c[1]) # PeakWorkingSetSize
    import resource
    return int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024)

def cur_rss_bytes():
    if sys.platform == 'win32':
        c = (ctypes.c_size_t * 10)()
        ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(-1), ctypes.byref(c), ctypes.sizeof(c))
        return int(c[2]) # WorkingSetSize
    import resource
    return int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024)

results = {}
try:
    with TestClient(app, base_url="https://testserver") as anon:
        # 1. Public health/readiness work
        r = anon.get('/api/v1/health')
        assert r.status_code == 200, r.text
        assert r.headers.get('x-content-type-options') == 'nosniff', dict(r.headers)
        assert r.headers.get('x-frame-options') == 'DENY', dict(r.headers)
        assert r.headers.get('cache-control') == 'no-store', dict(r.headers)
        assert 'strict-transport-security' in r.headers, dict(r.headers)

        rd = anon.get('/api/v1/readiness')
        assert rd.status_code == 200, rd.text
        rd_json = rd.json()
        assert rd_json['subset'] is True and rd_json['mode'] == 'cloud', rd_json

        # 2. Protected routes reject unauthenticated access
        for p in ('/api/v1/dashboard', '/api/v1/alerts', '/api/v1/cases', '/api/v1/system/info', '/api/v1/copilot/status'):
            assert anon.get(p).status_code == 401, f'Expected 401 on {p}'
        assert anon.post('/api/v1/cases', json={'dataset':'case4','title':'x','kind':'account','ref':'SIM-0','reason':'r'}).status_code == 401

        # 3. Disallowed host / origin / HTTP downgrade rejected
        assert anon.get('/api/v1/health', headers={'host': 'evil.example'}).status_code == 403
        assert anon.get('/api/v1/health', headers={'origin': 'https://evil.example'}).status_code == 403
        assert anon.get('/api/v1/health', headers={'x-forwarded-proto': 'http'}).status_code == 403

        assert anon.post('/api/v1/auth/login',content='{}').status_code == 415
        assert anon.post('/api/v1/auth/login',json={'access_code':'x'*70000}).status_code == 413
        assert anon.get('http://testserver/api/v1/auth/session').status_code == 403
        # 4. Wrong password rejected
        assert anon.post('/api/v1/auth/login', json={'access_code': 'wrong'}).status_code == 401

        # 5. Session check before login
        st = anon.get('/api/v1/auth/session').json()
        assert st['auth_required'] is True and st['authenticated'] is False and st['subset']['rows'] == 67384

    # 6. Two isolated analyst sessions
    with TestClient(app, base_url="https://testserver") as c1, TestClient(app, base_url="https://testserver") as c2:
        l1 = c1.post('/api/v1/auth/login', json={'access_code': code})
        l2 = c2.post('/api/v1/auth/login', json={'access_code': code})
        assert l1.status_code == 200 and l2.status_code == 200
        s1, s2 = l1.json(), l2.json()
        assert s1['analyst_id'] != s2['analyst_id']
        csrf1 = {'X-CSRF-Token': s1['csrf_token']}
        csrf2 = {'X-CSRF-Token': s2['csrf_token']}

        # CSRF required on writes
        r_nocsrf = c1.post('/api/v1/cases', json={'dataset':'case4','title':'NoCSRF','kind':'account','ref':'SIM-0','reason':'r'})
        assert r_nocsrf.status_code == 403, r_nocsrf.text

        # Gemini stays disabled without COPILOT_ALLOW_CLOUD_LLM=true
        cp = c1.get('/api/v1/copilot/status').json()
        assert cp['cloud_available'] is False, cp

        # Subset provenance on dashboard, datasets, evaluation
        dash = c1.get('/api/v1/dashboard?dataset=replay').json()
        assert dash['overview']['transactions'] == 67384
        assert dash['subset']['full_benchmark_rows'] == 9504852
        assert 'subset' in dash['score_status']

        ds = c1.get('/api/v1/datasets/benchmark').json()
        assert ds['records'] == 67384 and ds['subset']['graph_complete'] is False
        assert 'not recomputed' in ds['quality_scope']

        ev = c1.get('/api/v1/evaluation/comparison').json()
        assert '9,504,852' in ev['benchmark_scope']

        # Case created by Analyst 1 is invisible to Analyst 2
        created = c1.post('/api/v1/cases', json={'dataset':'case4','title':'Private A','kind':'account','ref':'SIM-0','reason':'Check'}, headers=csrf1)
        assert created.status_code == 200, created.text
        case_id = created.json()['id']
        assert len(c1.get('/api/v1/cases').json()['items']) == 1
        assert len(c2.get('/api/v1/cases').json()['items']) == 0
        assert c2.get(f'/api/v1/cases/{case_id}').status_code == 404
        assert c2.patch(f'/api/v1/cases/{case_id}', json={'status':'Closed','reason':'hijack'}, headers=csrf2).status_code == 404

        # Copilot citation isolation for identical scope!
        ask_body = {'context': {'dataset':'benchmark','transaction':2146}, 'question': 'Why was this flagged?'}
        ans1 = c1.post('/api/v1/copilot/query', json=ask_body, headers=csrf1)
        ans2 = c2.post('/api/v1/copilot/query', json=ask_body, headers=csrf2)
        assert ans1.status_code == 200 and ans2.status_code == 200
        ev1 = ans1.json()['evidence'][0]
        ev2 = ans2.json()['evidence'][0]
        assert ev1['id'] != ev2['id'], 'Citation IDs must be actor-isolated in cloud mode'
        assert c1.get(f"/api/v1/copilot/evidence/{ev1['id']}?dataset=benchmark&scope={ev1['scope']}").status_code == 200
        assert c2.get(f"/api/v1/copilot/evidence/{ev1['id']}?dataset=benchmark&scope={ev1['scope']}").status_code == 404

        assert c1.get(f"/api/v1/copilot/evidence/{ev1['id']}?dataset=case4&scope={ev1['scope']}").status_code in (403,404,409,422)
        assert c1.post('/api/v1/cases', json={}, headers=csrf2).status_code == 403
        # Full investigation workflow & latency measurements on cloud subset
        timings = {}
        def bench(name, fn):
            s = time.perf_counter()
            resp = fn()
            assert resp.status_code == 200, f'{name}: {resp.status_code} {resp.text[:200]}'
            timings[name] = round((time.perf_counter() - s) * 1000, 1)
            return resp.json()

        bench('dashboard_replay', lambda: c1.get('/api/v1/dashboard?dataset=replay'))
        bench('alerts_high', lambda: c1.get('/api/v1/alerts?dataset=benchmark&tier=high&sort=score&limit=25'))
        bench('tx_detail_2146', lambda: c1.get('/api/v1/transactions/2146?dataset=replay'))
        shap_resp = bench('shap_2146', lambda: c1.get('/api/v1/transactions/2146/explanation?dataset=benchmark'))
        assert 'increasing' in shap_resp and abs(shap_resp['risk_score'] - 98.6439) < 0.01
        net = bench('graph_2hop_2146', lambda: c1.post('/api/v1/investigations/network', json={'dataset':'replay','transaction':2146,'hops':2,'edges':150,'nodes':100}, headers=csrf1))
        assert net['graph_coverage'] == 'subset'
        bench('graph_5hop_2146', lambda: c1.post('/api/v1/investigations/network', json={'dataset':'benchmark','transaction':2146,'hops':5,'edges':200,'nodes':100}, headers=csrf1))
        tr = bench('trace_case1', lambda: c1.post('/api/v1/traces', json={'dataset':'case1','transaction':-1100,'hops':5,'amount':13000}, headers=csrf1))
        assert float(tr['terminal_amount']) == 12000 and float(tr['unresolved']) == 1000
        sc = bench('scenarios_list', lambda: c1.get('/api/v1/scenarios'))
        assert len(sc['items']) == 5
        bench('copilot_2146', lambda: c1.post('/api/v1/copilot/query', json=ask_body, headers=csrf1))

        # Logout revokes session
        assert c2.post('/api/v1/auth/logout', json={}, headers=csrf2).status_code == 200
        assert c2.get('/api/v1/cases').status_code == 401

        # Concurrent 4 heavy requests test
        def heavy(_):
            return c1.get('/api/v1/transactions/2146/explanation?dataset=benchmark').status_code
        t_conc = time.perf_counter()
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
            codes = list(ex.map(heavy, range(4)))
        assert all(x == 200 for x in codes), codes
        timings['concurrent_4x_shap'] = round((time.perf_counter() - t_conc) * 1000, 1)

    # 7. Backup & restore verification
    from cloud.backup_restore import backup, verify_backup, restore
    bak_file = backup(db_path, bak_dir)
    ver = verify_backup(bak_file)
    assert ver['integrity'] == 'ok' and 'cases' in ver['tables']
    res = restore(bak_file, state_dir / 'restored.sqlite')
    assert res['integrity'] == 'ok'

    try:
        restore(bak_file, db_path)
    except RuntimeError:
        pass
    else:
        raise AssertionError('Restore must protect current state')
    # 8. Persistence across fresh app/DB check
    import sqlite3
    with sqlite3.connect(state_dir / 'restored.sqlite') as conn:
        assert conn.execute('SELECT count(*) FROM cases WHERE id=?', (case_id,)).fetchone()[0] == 1

    # 9. Rate limit test (login brute force protection)
    with TestClient(app, base_url="https://testserver") as rl_client:
        statuses = [rl_client.post('/api/v1/auth/login', json={'access_code': 'bad'}).status_code for _ in range(12)]
        assert 429 in statuses, statuses

    results = {
        'ok': True,
        'import_ms': import_ms,
        'peak_rss_mib': round(rss_bytes() / 1048576, 2),
        'current_rss_mib': round(cur_rss_bytes() / 1048576, 2),
        'timings_ms': timings,
        'db_bytes': db_path.stat().st_size,
        'backup_bytes': bak_file.stat().st_size,
        'all_checks_passed': True,
    }
finally:
    os.chdir(root)
    tmp.cleanup()

print(json.dumps(results))
"""
    env = dict(os.environ, MULE_TEST_ROOT=str(ROOT))
    proc = subprocess.run(
        [sys.executable, '-c', script],
        cwd=str(ROOT),
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    if proc.returncode != 0:
        raise AssertionError(f'Cloud probe failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}')
    import json
    return json.loads(proc.stdout.strip().splitlines()[-1])


class CloudSecurityTests(unittest.TestCase):
    def test_cloud_auth_isolation_provenance_and_backup(self):
        self.assertTrue((CLOUD_ROOT / 'subset.json').is_file(), 'Run cloud/prepare.py first')
        res = _run_cloud_probe()
        self.assertTrue(res['ok'])
        self.assertTrue(res['all_checks_passed'])
        # Ensure peak RAM stays well under 512 MiB for the lightweight cloud profile
        self.assertLess(res['peak_rss_mib'], 512.0, res)
