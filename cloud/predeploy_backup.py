"""Create a verified online SQLite backup before the cloud app starts."""
import hashlib
import os
import re
import sqlite3
import time
from contextlib import closing
from pathlib import Path


def backup_before_start(db_path: Path, backup_dir: Path, release: str) -> Path | None:
    if not db_path.is_file():
        return None
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", release):
        raise ValueError("Invalid release identifier")
    backup_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    target = backup_dir / f"predeploy-{release}.sqlite"
    if target.exists():
        with closing(sqlite3.connect(target.resolve().as_uri() + "?mode=ro", uri=True)) as conn:
            if conn.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise RuntimeError("Existing backup failed integrity check")
        return target
    temporary = backup_dir / f".backup-{time.time_ns()}.tmp"
    try:
        with closing(sqlite3.connect(db_path.resolve().as_uri() + "?mode=ro", uri=True)) as source:
            with closing(sqlite3.connect(temporary)) as dest:
                source.backup(dest)
                if dest.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                    raise RuntimeError("Predeployment backup failed integrity check")
        os.replace(temporary, target)
    finally:
        temporary.unlink(missing_ok=True)
    with target.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    print(f"Predeployment SQLite backup verified: {target.name} sha256={digest}", flush=True)
    return target
