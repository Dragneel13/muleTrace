"""Measure disk, startup, peak RAM, and query latencies for local and cloud profiles."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def dir_bytes(path: Path) -> int:
    if not path.exists():
        return 0
    return sum(f.stat().st_size for f in path.rglob('*') if f.is_file())


def package_sizes() -> dict:
    sp = Path(sys.executable).resolve().parents[1] / 'Lib' / 'site-packages'
    if not sp.exists():
        sp = Path(sys.executable).resolve().parents[1] / 'lib'
    sizes = {}
    if sp.exists():
        for item in sp.iterdir():
            if item.name.endswith('.dist-info'):
                continue
            sizes[item.name] = dir_bytes(item) if item.is_dir() else item.stat().st_size
    top = sorted(sizes.items(), key=lambda x: -x[1])[:12]
    cloud_only = {
        'duckdb', '_duckdb.cp311-win_amd64.pyd', 'numpy', 'numpy.libs', 'scipy', 'scipy.libs',
        'xgboost', 'networkx', 'fastapi', 'starlette', 'uvicorn', 'sqlalchemy', 'pydantic',
        'pydantic_core', 'anyio', 'h11', 'click', 'typing_extensions.py', 'typing_inspection',
        'annotated_types', 'idna', 'sniffio', 'greenlet',
    }
    cloud_est = sum(v for k, v in sizes.items() if k in cloud_only)
    return {
        'total_site_packages_bytes': sum(sizes.values()),
        'cloud_runtime_est_bytes': cloud_est,
        'dropped_from_cloud_est_bytes': sum(sizes.values()) - cloud_est,
        'top_packages_mib': {k: round(v / 1048576, 2) for k, v in top},
    }


def probe_profile(mode: str, work_cwd: Path, use_subset: bool) -> dict:
    script = r"""
import concurrent.futures, ctypes, json, os, sys, tempfile, time
from pathlib import Path

root = Path(os.environ['MULE_AUDIT_ROOT']).resolve()
cwd = Path(os.environ['MULE_AUDIT_CWD']).resolve()
mode = os.environ['MULE_AUDIT_MODE']
use_subset = os.environ['MULE_AUDIT_SUBSET'] == '1'

tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
state = Path(tmp.name)
sys.path.insert(0, str(root))
os.chdir(cwd)

env_updates = {
    'MULE_MODE': mode,
    'MULE_DB': str(state / 'audit.sqlite'),
    'MULE_DUCKDB_TEMP_DIR': str(state / 'spill'),
}
if mode == 'cloud':
    import hashlib, secrets
    _salt = secrets.token_hex(16)
    _digest = hashlib.pbkdf2_hmac('sha256', b'Audit-Code-12345', bytes.fromhex(_salt), 260_000).hex()
    env_updates.update({
        'MULE_SUBSET_MANIFEST': str(cwd / 'subset.json'),
        'MULE_SESSION_SECRET': 'a' * 48,
        'MULE_ACCESS_CODE_HASH': f'pbkdf2_sha256$260000${_salt}${_digest}',
        'MULE_ORIGIN': 'https://audit.example',
        'MULE_ALLOWED_ORIGINS': 'https://audit.example',
        'MULE_ALLOWED_HOSTS': 'testserver',
        'MULE_TRUST_PROXY': 'true',
        'MULE_FORCE_HTTPS': 'true',
        'MULE_COOKIE_SECURE': 'false',
        'MULE_DUCKDB_MEMORY_LIMIT': '256MB',
        'MULE_DUCKDB_THREADS': '1',
        'COPILOT_PROVIDER': 'local',
        'COPILOT_ALLOW_CLOUD_LLM': 'false',
    })
else:
    env_updates.update({
        'MULE_DUCKDB_MEMORY_LIMIT': '2GB',
        'MULE_DUCKDB_THREADS': '4',
        'COPILOT_PROVIDER': 'local',
    })
os.environ.update(env_updates)

def mem_mib():
    if sys.platform == 'win32':
        c = (ctypes.c_size_t * 10)()
        ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(-1), ctypes.byref(c), ctypes.sizeof(c))
        return round(c[3] / 1048576, 2), round(c[1] / 1048576, 2) # current, peak
    import resource
    r = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 2)
    return r, r

t_start = time.perf_counter()
from fastapi.testclient import TestClient
from backend.app.main import app
import_s = round(time.perf_counter() - t_start, 3)

mem_after_import = mem_mib()
timings = {}
with TestClient(app) as client:
    startup_s = round(time.perf_counter() - t_start, 3)
    mem_after_startup = mem_mib()
    headers = {}
    if mode == 'cloud':
        lr = client.post('/api/v1/auth/login', json={'access_code': 'Audit-Code-12345'})
        assert lr.status_code == 200, lr.text
        headers = {'X-CSRF-Token': lr.json()['csrf_token']}

    def measure(name, fn):
        t0 = time.perf_counter()
        r = fn()
        assert r.status_code == 200, f'{name} failed: {r.status_code} {r.text[:200]}'
        timings[name] = round((time.perf_counter() - t0) * 1000, 1)

    measure('readiness', lambda: client.get('/api/v1/readiness'))
    measure('dashboard_replay_cold', lambda: client.get('/api/v1/dashboard?dataset=replay'))
    measure('dashboard_replay_warm', lambda: client.get('/api/v1/dashboard?dataset=replay'))
    measure('dashboard_benchmark_cold', lambda: client.get('/api/v1/dashboard?dataset=benchmark'))
    measure('alerts_high_top25', lambda: client.get('/api/v1/alerts?dataset=benchmark&tier=high&sort=score&limit=25'))
    measure('tx_detail_2146', lambda: client.get('/api/v1/transactions/2146?dataset=replay'))
    measure('shap_2146_cold', lambda: client.get('/api/v1/transactions/2146/explanation?dataset=benchmark'))
    measure('shap_2146_warm', lambda: client.get('/api/v1/transactions/2146/explanation?dataset=benchmark'))
    measure('account_1009483043', lambda: client.get('/api/v1/accounts/1009483043?dataset=replay'))
    measure('graph_1hop_2146', lambda: client.post('/api/v1/investigations/network', json={'dataset':'replay','transaction':2146,'hops':1,'edges':100,'nodes':50}, headers=headers))
    measure('graph_2hop_2146', lambda: client.post('/api/v1/investigations/network', json={'dataset':'replay','transaction':2146,'hops':2,'edges':150,'nodes':100}, headers=headers))
    measure('graph_5hop_2146', lambda: client.post('/api/v1/investigations/network', json={'dataset':'benchmark','transaction':2146,'hops':5,'edges':200,'nodes':100}, headers=headers))
    measure('trace_case1', lambda: client.post('/api/v1/traces', json={'dataset':'case1','transaction':-1100,'hops':5,'amount':13000}, headers=headers))
    measure('scenarios_all', lambda: client.get('/api/v1/scenarios'))
    measure('copilot_2146', lambda: client.post('/api/v1/copilot/query', json={'context':{'dataset':'benchmark','transaction':2146},'question':'Why was this flagged?'}, headers=headers))
    measure('evaluation_comparison', lambda: client.get('/api/v1/evaluation/comparison'))

    mem_after_seq = mem_mib()

    def conc_task(i):
        if i % 2 == 0:
            return client.get('/api/v1/dashboard?dataset=benchmark').status_code
        return client.post('/api/v1/investigations/network', json={'dataset':'replay','transaction':2146,'hops':2,'edges':150,'nodes':100}, headers=headers).status_code

    tc = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        codes = list(ex.map(conc_task, range(4)))
    assert all(x == 200 for x in codes), codes
    timings['concurrent_4x_mixed'] = round((time.perf_counter() - tc) * 1000, 1)

    mem_peak = mem_mib()
    db_bytes = (state / 'audit.sqlite').stat().st_size if (state / 'audit.sqlite').exists() else 0

tmp.cleanup()
print(json.dumps({
    'mode': mode,
    'subset': use_subset,
    'import_seconds': import_s,
    'startup_seconds': startup_s,
    'rss_mib': {
        'after_import': {'current': mem_after_import[0], 'peak': mem_after_import[1]},
        'after_startup': {'current': mem_after_startup[0], 'peak': mem_after_startup[1]},
        'after_sequential': {'current': mem_after_seq[0], 'peak': mem_after_seq[1]},
        'after_concurrent_4x': {'current': mem_peak[0], 'peak': mem_peak[1]},
    },
    'sqlite_bytes': db_bytes,
    'latencies_ms': timings,
}))
"""
    env = dict(
        os.environ,
        MULE_AUDIT_ROOT=str(ROOT),
        MULE_AUDIT_CWD=str(work_cwd),
        MULE_AUDIT_MODE=mode,
        MULE_AUDIT_SUBSET='1' if use_subset else '0',
    )
    proc = subprocess.run([sys.executable, '-c', script], env=env, capture_output=True, text=True, timeout=180)
    if proc.returncode != 0:
        raise RuntimeError(f'Probe {mode} failed:\n{proc.stdout}\n{proc.stderr}')
    return json.loads(proc.stdout.strip().splitlines()[-1])


def main():
    disk = {
        'full_data_dir_bytes': dir_bytes(ROOT / 'data'),
        'investigations_bytes': dir_bytes(ROOT / 'data' / 'investigations'),
        'demo_bytes': dir_bytes(ROOT / 'data' / 'demo'),
        'features_benchmark_bytes': dir_bytes(ROOT / 'data' / 'features' / 'benchmark'),
        'models_bytes': dir_bytes(ROOT / 'artifacts' / 'models'),
        'reports_bytes': dir_bytes(ROOT / 'reports'),
        'frontend_dist_bytes': dir_bytes(ROOT / 'frontend' / 'dist'),
        'venv_bytes': dir_bytes(ROOT / '.venv'),
        'cloud_data_bundle_bytes': dir_bytes(ROOT / '.cloud-data'),
        'backend_code_bytes': dir_bytes(ROOT / 'backend' / 'app'),
        'src_code_bytes': dir_bytes(ROOT / 'src'),
    }
    pkgs = package_sizes()

    local_res = probe_profile('local', ROOT, False)

    # Copy configs temporarily into .cloud-data for the cloud profile probe
    cfg_dst = ROOT / '.cloud-data' / 'configs'
    created = False
    if not cfg_dst.exists():
        shutil.copytree(ROOT / 'configs', cfg_dst)
        created = True
    try:
        cloud_res = probe_profile('cloud', ROOT / '.cloud-data', True)
    finally:
        if created and cfg_dst.exists():
            shutil.rmtree(cfg_dst)

    report = {
        'measured_at_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        'python': sys.version.split()[0],
        'disk': disk,
        'packages': pkgs,
        'local_full_profile': local_res,
        'cloud_subset_profile': cloud_res,
    }
    out_path = ROOT / 'reports' / 'phase9a_resource_audit.json'
    out_path.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
