"""Independent fixtures and Windows launcher smoke test. No external service."""
import json, os, shutil, subprocess, sys, tempfile, unittest, sqlite3
from pathlib import Path
from decimal import Decimal
from urllib.request import build_opener,ProxyHandler
from backend.launcher import ROOT,required
from src.graph.tracing import trace
from src.graph.evidence import inspect
from backend.app.services.copilot.answer import trace_line
from backend.app.services.copilot.language import feature
from src.models.train import names
from fastapi import HTTPException

def transfer(i,a,b,t,value,received="INR"):
    return dict(id=i,src=a,dst=b,ts=t,amount=value,currency="INR",received=received,
                risk_score=None,alert=False)

class Release(unittest.TestCase):
    def test_strict_decimals(self):
        edges=[transfer(71,"A","B",10,"23.47"),transfer(72,"B","C",10,"13.47"),
               transfer(73,"B","D",11,"9.23","USD"),transfer(74,"B","E",12,"2.89")]
        for ordered in [edges,edges[::-1]+edges[:1]]:
            result=trace(ordered,seed=71,amount="30.01")
            self.assertEqual([e['id'] for e in result['links']],[71,74])
            self.assertEqual(result['excluded_currency'],[73])
            self.assertEqual(Decimal(result['unresolved']),Decimal("6.54"))
            self.assertEqual(Decimal(result['observed_volume']),Decimal("26.36"))
            result.update(terminal_amount="23.47",limited=False)
            self.assertIn("6.54",trace_line(result))
            with self.assertRaises(HTTPException): trace_line(result|dict(terminal_amount="23.48"))

    def test_disjoint(self):
        events=[transfer(i,str(i),str(i+10),i,3.25) for i in range(1,5)]
        result=inspect(events)
        self.assertEqual(len(result['networks']),4)
        self.assertFalse(any(n['candidate'] for n in result['networks']))

    def test_feature_contract(self):
        labels=(ROOT/'frontend/src/features/copilot/features.ts').read_text().split('=',1)[1]
        self.assertEqual(json.loads(labels),{k:feature(k) for k in names})
        self.assertEqual(feature("sender_channel_1_share"),"Sender · Cash Deposit share of prior events")
        self.assertIn("distinct prior senders",feature("receiver_in_degree"))

    def test_missing_bundle(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            self.assertIn("frontend/dist/index.html",required(root))
            (root/"frontend/dist").mkdir(parents=True)
            (root/"frontend/dist/index.html").write_text("fixture")
            self.assertNotIn("frontend/dist/index.html",required(root))
            self.assertIn("artifacts/models/CTGI.ubj",required(root))

    @unittest.skipUnless(sys.platform=="win32","Windows command launchers")
    def test_offline(self):
        http=build_opener(ProxyHandler({}))
        base="http://127.0.0.1:18588"
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            root=Path(folder)
            db=root/"demo.sqlite"
            env=dict(os.environ,MULE_LOCAL_PORT="18588",MULE_NO_BROWSER="1",MULE_DB=str(db),
                     GEMINI_API_KEY="",HTTP_PROXY="http://127.0.0.1:1",HTTPS_PROXY="http://127.0.0.1:1")
            def invoke(action,cwd=ROOT,code=0):
                result=subprocess.run([str(cwd/(action+" MuleTrace.cmd"))],cwd=cwd,env=env,
                    capture_output=True,text=True,timeout=80)
                self.assertEqual(result.returncode,code,result.stdout+result.stderr)
                return result.stdout
            shutil.copy(ROOT/"Start MuleTrace.cmd",root)
            self.assertIn("Missing Python",invoke("Start",root,1))
            def get(path):
                with http.open(base+path,timeout=10) as r: return r.read()
            invoke("Start")
            try:
                first=get("/local-instance")
                invoke("Start")
                self.assertEqual(first,get("/local-instance"))
                self.assertIn(b'MuleTrace',get("/"))
                self.assertEqual(json.loads(get("/api/v1/readiness"))["status"],"ready")
                self.assertFalse(json.loads(get("/api/v1/copilot/status"))["cloud_available"])
                self.assertGreater(json.loads(get("/api/v1/dashboard?dataset=replay"))["overview"]["transactions"],0)
            finally: invoke("Stop")
            with sqlite3.connect(db) as conn:
                conn.execute("drop table citations")
                conn.execute("pragma user_version=1")
                conn.execute("insert into notes(id) values ('keep-test-note')")
            invoke("Start")
            try:
                self.assertNotEqual(first,get("/local-instance"))
                self.assertTrue(list(root.glob("demo-backup-*.sqlite")))
                with sqlite3.connect(db) as conn:
                    self.assertEqual(conn.execute("pragma user_version").fetchone()[0],2)
                    self.assertEqual(conn.execute("select id from notes").fetchone()[0],"keep-test-note")
                    self.assertEqual(conn.execute("select count(*) from citations").fetchone()[0],0)
            finally: invoke("Stop")
            with self.assertRaises(OSError): get("/local-instance")

