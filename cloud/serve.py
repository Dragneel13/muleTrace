"""Prepare a fresh mounted volume, drop privileges and run a single worker."""
import os
import time
from pathlib import Path

state = Path("/srv/muletrace/state")
if os.getuid() == 0:
    state.mkdir(parents=True, exist_ok=True)
    os.chown(state, 10001, 10001)
    os.chmod(state, 0o700)
    os.setgroups([])
    os.setgid(10001)
    os.setuid(10001)
os.umask(0o077)
if os.environ.get("MULE_MODE") != "cloud":
    raise RuntimeError("Cloud image requires MULE_MODE=cloud")
from predeploy_backup import backup_before_start

backup_before_start(
    Path(os.environ.get("MULE_DB", "/srv/muletrace/state/cloud.sqlite")),
    state / "predeploy-backups",
    os.environ.get("RAILWAY_DEPLOYMENT_ID") or str(time.time_ns()),
)
os.execvp("uvicorn", ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0",
    "--port", str(int(os.environ.get("PORT", "8000"))), "--workers", "1",
    "--no-access-log", "--no-proxy-headers"])
