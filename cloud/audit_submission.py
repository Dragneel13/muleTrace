"""Local, isolated submission checks. Never connects to a hosted service."""
import json
import os
import tempfile
import time
from pathlib import Path


def main():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        os.environ['MULE_DB'] = str(Path(tmp) / 'audit.sqlite')
        from fastapi.testclient import TestClient
        from backend.app.main import app
        results = []
        def check(name, condition, detail=None):
            results.append(dict(check=name, passed=bool(condition), detail=detail))
        with TestClient(app) as client:
            def get(path):
                return client.get('/api/v1/' + path)
            def post(path, body):
                return client.post('/api/v1/' + path, json=body)
            def measure(name, fn):
                print('Checking', name, flush=True)
                times = []
                for _ in range(3):
                    start = time.perf_counter()
                    response = fn()
                    times.append(round((time.perf_counter()-start)*1000, 2))
                check(name, response.is_success, dict(milliseconds=times, status=response.status_code))
                return response
            measure('dashboard', lambda: get('dashboard?dataset=case0'))
            measure('account', lambda: get('accounts/SIM-0?dataset=case4'))
            payroll = get('scenarios/5').json()
            check('separate payroll history', len(payroll.get('timeline', [])) == 240)
            graph = post('investigations/network', dict(dataset='case1',transaction=-1100,hops=5))
            check('split network', graph.is_success and len(graph.json()['timeline']) == 8)
            trace = post('traces', dict(dataset='case1',transaction=-1100,amount=13000,hops=5))
            if not trace.is_success:
                check('trace', False, trace.status_code)
            else:
                t = trace.json()
                check('trace reconciliation', float(t['reported']) == float(t['attributable']) +
                      float(t['unresolved']) and float(t['attributable']) == 12000 and
                      float(t['observed_volume']) == 48000, {k:t[k] for k in
                      ('reported','attributable','unresolved','observed_volume')})
                case = post('cases', dict(dataset='case1',kind='trace',ref=t['id'],
                            title='Submission QA',reason='Review saved trace'))
                check('case creation', case.is_success, case.status_code)
                if case.is_success:
                    key = case.json()['id']
                    start = time.perf_counter()
                    pdf = get('cases/'+key+'/report.pdf')
                    check('PDF export', pdf.is_success and pdf.content.startswith(b'%PDF'),
                          dict(bytes=len(pdf.content), milliseconds=round((time.perf_counter()-start)*1000,2)))
                    check('JSON export', get('cases/'+key+'/export').is_success)
                    if pdf.is_success:
                        out = Path('.cloud-state/submission-qa')
                        out.mkdir(parents=True,exist_ok=True)
                        (out/'case-report.pdf').write_bytes(pdf.content)
            impact = get('evaluation/impact?volume=100000&analysts=1&hours=8&minutes=10&cost=100')
            check('impact capacity', impact.is_success and all(p['capacity']==48 for p in impact.json()['points']))
        path=Path('reports/submission_local_checks.json')
        path.write_text(json.dumps(results,indent=2),encoding='utf8')
        print(json.dumps(results,indent=2))
        return int(not all(r['passed'] for r in results))


if __name__ == '__main__':
    raise SystemExit(main())
