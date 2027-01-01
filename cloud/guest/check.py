"""Local guest regressions on a throwaway database. Requires the generated API tree."""
from pathlib import Path
import os,sys,secrets,tempfile,unittest

package=Path(sys.argv.pop(1)).resolve()
sys.path.insert(0,str(package))
import shutil
tmp=tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
folder=Path(tmp.name)/'bundle'
shutil.copytree(package/'.cloud-data',folder)
shutil.copytree(package/'configs',folder/'configs')
os.chdir(folder)
os.environ.update(MULE_MODE='cloud',MULE_DB=str(Path(tmp.name)/'guest.sqlite'),
    MULE_SESSION_SECRET=secrets.token_hex(32),MULE_ALLOWED_ORIGINS='https://testserver',
    MULE_ALLOWED_HOSTS='testserver',MULE_COOKIE_SECURE='true',MULE_FORCE_HTTPS='true',
    MULE_SUBSET_MANIFEST=str(Path.cwd()/'subset.json'),COPILOT_PROVIDER='local')
from fastapi.testclient import TestClient
from fastapi import HTTPException
from backend.app.main import app
from backend.app.repositories.state import session,put
from backend.app.core.security import current_actor,auth_sessions,rate_limiter
from backend.app.db.models import engine,tables
from sqlalchemy import select,func

class Guests(unittest.TestCase):
    def setUp(self):
        rate_limiter._buckets.clear()
        self.c=TestClient(app,base_url='https://testserver',headers={'origin':'https://testserver'})
        self.c.__enter__()
        self.addCleanup(self.c.__exit__,None,None,None)
        self.a=self.c.post('/api/v1/auth/guest',json={}).json()
        self.actor=self.a['analyst_id']

    def test_quota(self):
        t=current_actor.set(self.actor)
        try:
            for rows,body in [(501,'a'),(1,'a'*(4*1024**2))]:
                with self.assertRaises(HTTPException) as e:
                    with session(True) as db:
                        for i in range(rows):
                            put(db,'notes','case1',{'text':body})
                self.assertEqual(e.exception.status_code,429)
                with session() as db:
                    self.assertEqual(db.scalar(select(func.count()).select_from(tables['notes']).where(tables['notes'].c.actor==self.actor)),0)
        finally:
            current_actor.reset(t)

    def test_expire(self):
        t=current_actor.set(self.actor)
        with session(True) as db:
            put(db,'cases','case1',{'title':'expiration'})
        current_actor.reset(t)
        with session(True) as db:
            db.execute(auth_sessions.update().where(auth_sessions.c.analyst_id==self.actor).values(expires_at='2000'))
        self.assertEqual(self.c.get('/api/v1/cases').status_code,401)
        self.assertNotEqual(self.c.post('/api/v1/auth/guest',json={}).json()['analyst_id'],self.actor)
        with session() as db:
            self.assertIsNone(db.execute(select(tables['cases']).where(tables['cases'].c.actor==self.actor)).first())

    def test_limits(self):
        for i in range(30):
            self.c.cookies.clear()
            r=self.c.post('/api/v1/auth/guest',json={})
        self.assertEqual(r.status_code,429)
        with session() as db:
            self.assertLessEqual(db.exec_driver_sql('pragma max_page_count').scalar(),49152)
        self.assertEqual(self.c.post('/api/v1/auth/guest',json={'text':'z'*70000}).status_code,413)

    def test_guest(self):
        self.assertEqual(self.c.post('/api/v1/auth/guest',json={}).json()['analyst_id'],self.actor)
        self.assertEqual(self.c.get('/api/v1/system/info').status_code,403)
        self.assertEqual(self.c.get('/api/v1/admin').status_code,403)
        self.assertEqual(self.c.post('/api/v1/auth/logout',json={}).status_code,403)
        self.assertEqual(self.c.post('/api/v1/auth/guest',json={'role':'admin'}).status_code,422)
        self.assertEqual(self.c.post('/api/v1/auth/guest',headers={'origin':'https://bad.example'},json={}).status_code,403)

    def test_reset(self):
        headers={'X-CSRF-Token':self.a['csrf_token']}
        self.assertEqual(self.c.post('/api/v1/auth/logout',json={},headers=headers).status_code,200)
        self.assertEqual(self.c.get('/api/v1/cases').status_code,401)
        self.assertNotEqual(self.c.post('/api/v1/auth/guest',json={}).json()['analyst_id'],self.actor)

if __name__=='__main__':
    try:
        unittest.main()
    finally:
        engine.dispose()
        os.chdir(package)
        tmp.cleanup()



