"""Offline Windows launcher. One loopback process serves the built UI and API."""
import json, os, sqlite3, subprocess, sys, threading, time, webbrowser
from pathlib import Path
from urllib.request import build_opener, ProxyHandler
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
PORT = int(os.getenv("MULE_LOCAL_PORT","5188"))
BASE = f"http://127.0.0.1:{PORT}"
STATE = ROOT / "data" / f"launcher-{PORT}"
LOG = STATE.with_suffix(".log")
HTTP = build_opener(ProxyHandler({}))

def required(root):
    paths = ["frontend/dist/index.html","artifacts/models/CTGI.ubj","artifacts/models/frozen.json",
        "data/demo/accounts.parquet","data/demo/sessions.parquet","docs/model_card.md",
        "configs/features.json","configs/graph_config.json","configs/copilot_config.json","configs/model_config.json"]
    paths += ["data/investigations/"+f for f in ["sender.parquet","receiver.parquet","scores.parquet"]+
              [f"case{i}.json" for i in range(5)]]
    paths += ["reports/"+f+".json" for f in ["model_evaluation","ablation_study","model_charts/curves",
             "shap_CTGI","threshold_analysis","graph_evaluation"]]
    paths += [f"data/features/benchmark/period={p}/*.parquet" for p in ("train","test","validation")]
    paths += ["frontend/dist/assets/*.js","frontend/dist/assets/*.css"]
    return [p for p in paths if not any(root.glob(p))]

def status():
    try:
        with HTTP.open(BASE+"/local-instance",timeout=2) as r:
            return json.load(r)["instance"]
    except (OSError, ValueError, KeyError):
        return None

def serve(token):
    os.environ.update(MULE_ORIGIN=BASE,COPILOT_PROVIDER="local")
    import uvicorn
    from fastapi.staticfiles import StaticFiles
    from backend.app.main import app
    @app.get("/local-instance",include_in_schema=False)
    def identity():
        return {"instance":token}
    app.mount("/",StaticFiles(directory="frontend/dist",html=True))
    server=uvicorn.Server(uvicorn.Config(app,host="127.0.0.1",port=PORT,
        proxy_headers=False,access_log=False,log_level="warning"))
    def monitor():
        while not server.should_exit:
            if STATE.exists() and STATE.read_text()=="stop "+token:
                server.should_exit=True
            time.sleep(.25)
    threading.Thread(target=monitor,daemon=True).start()
    try:
        server.run()
    finally:
        if STATE.exists() and STATE.read_text()=="stop "+token:
            STATE.write_text("stopped "+token)

def shutdown(token):
    STATE.write_text("stop "+token)
    for _ in range(80):
        time.sleep(.25)
        if STATE.read_text()=="stopped "+token:
            print("Local demo stopped.")
            return
    raise RuntimeError("Shutdown still in progress. Check "+str(LOG))

def run(action):
    os.chdir(ROOT)
    STATE.parent.mkdir(exist_ok=True)
    token=status()
    if token and (not STATE.exists() or STATE.read_text()!=token):
        raise RuntimeError("Another demo owns this port. No process was changed.")
    if action=="stop":
        if token: shutdown(token)
        else: print("Demo is already stopped.")
        return
    missing=required(ROOT)
    if missing:
        raise RuntimeError("Missing prerequisites: "+", ".join(missing)+". Restore matching artifacts or rebuild frontend/dist. See README.")
    if not token:
        db=Path(os.getenv("MULE_DB","data/application.sqlite")).resolve()
        if db.exists():
            backup=db.with_name(f"{db.stem}-backup-{time.time_ns()}.sqlite")
            with sqlite3.connect(db.as_uri()+"?mode=ro",uri=True) as src,sqlite3.connect(backup) as dst:
                src.backup(dst)
                if dst.execute("pragma integrity_check").fetchone()[0]!="ok":
                    raise RuntimeError("Backup check failed. Startup cancelled.")
        token=uuid4().hex
        with LOG.open("a") as log:
            child=subprocess.Popen([sys.executable,"-m","backend.launcher","serve",token],
                stdin=subprocess.DEVNULL,stdout=log,stderr=log,creationflags=subprocess.CREATE_NO_WINDOW)
        for _ in range(120):
            if child.poll() is not None: break
            if status()==token: break
            time.sleep(.25)
        if status()!=token:
            if child.poll() is None: child.terminate()
            raise RuntimeError("Startup failed. Check port, dependencies and "+str(LOG))
        STATE.write_text(token)
    try:
        with HTTP.open(BASE+"/api/v1/readiness",timeout=30) as r:
            if json.load(r)["status"]!="ready": raise RuntimeError("Readiness failed")
        with HTTP.open(BASE+"/",timeout=5) as r:
            if b'id="root"' not in r.read(): raise RuntimeError("Invalid frontend")
    except Exception:
        shutdown(token)
        raise
    print("Ready",BASE)
    if not os.getenv("MULE_NO_BROWSER"): webbrowser.open(BASE)

if __name__=="__main__":
    if sys.argv[1]=="serve": serve(sys.argv[2])
    else:
        try: run(sys.argv[1])
        except Exception as exc:
            print("MuleTrace:",exc)
            sys.exit(1)
