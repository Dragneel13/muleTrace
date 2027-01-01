"""Measure local requests against the sanitized package with disposable state."""
import os, sys, tempfile, secrets, time, statistics, shutil
from pathlib import Path
package=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(package))
with tempfile.TemporaryDirectory() as tmp:
    bundle=Path(tmp)/'bundle'
    shutil.copytree(package/'.cloud-data',bundle)
    shutil.copytree(package/'configs',bundle/'configs')
    os.environ.update(MULE_MODE='cloud',MULE_DB=tmp+'/audit.sqlite',MULE_SESSION_SECRET=secrets.token_hex(32),MULE_ALLOWED_ORIGINS='https://testserver',MULE_ALLOWED_HOSTS='testserver',MULE_COOKIE_SECURE='true',MULE_FORCE_HTTPS='true',COPILOT_PROVIDER='local',MULE_SUBSET_MANIFEST=str(bundle/'subset.json'))
    os.chdir(bundle)
    from fastapi.testclient import TestClient
    from backend.app.main import app
    with TestClient(app,base_url='https://testserver',headers={'origin':'https://testserver'}) as c:
        c.post('/api/v1/auth/guest',json={}).raise_for_status()
        for path in ['dashboard?dataset=replay','accounts?dataset=replay&limit=1','transactions/2146?dataset=benchmark']:
            times=[]
            for i in range(6):
                start=time.perf_counter()
                response=c.get('/api/v1/'+path)
                response.raise_for_status()
                times.append(round((time.perf_counter()-start)*1000,2))
            print(path,'initial_ms',times[0],'warm_ms',times[1:],'median',statistics.median(times[1:]),flush=True)
    from backend.app.db.models import engine
    engine.dispose()
    os.chdir(package)
