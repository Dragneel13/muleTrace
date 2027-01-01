"""Online SQLite backup, verification, and atomic rollback helper for MuleTrace cloud state."""
import argparse
import hashlib
import json
import os
import sqlite3
import sys
import time
from contextlib import closing
from pathlib import Path


def sha256_file(path: Path) -> str:
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def backup(db_path: Path, out_dir: Path) -> Path:
    if not db_path.is_file():
        raise FileNotFoundError(f'Database not found: {db_path}')
    out_dir.mkdir(parents=True, exist_ok=True)
    ts = time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())
    target = out_dir / f'{db_path.stem}-{ts}-{time.time_ns() % 1_000_000:06d}.sqlite'
    with closing(sqlite3.connect(db_path.resolve().as_uri() + '?mode=ro', uri=True)) as src, closing(sqlite3.connect(target)) as dst:
        src.backup(dst)
        check = dst.execute('PRAGMA integrity_check').fetchone()[0]
        if check != 'ok':
            dst.close()
            target.unlink(missing_ok=True)
            raise RuntimeError(f'Backup integrity check failed: {check}')
        version = dst.execute('PRAGMA user_version').fetchone()[0]
    meta = {
        'source': str(db_path),
        'backup': target.name,
        'bytes': target.stat().st_size,
        'sha256': sha256_file(target),
        'user_version': version,
        'created_utc': ts,
    }
    target.with_suffix('.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
    return target


def verify_backup(backup_path: Path) -> dict:
    if not backup_path.is_file():
        raise FileNotFoundError(f'Backup not found: {backup_path}')
    meta_path = backup_path.with_suffix('.json')
    meta = json.loads(meta_path.read_text(encoding='utf-8')) if meta_path.is_file() else {}
    actual_hash = sha256_file(backup_path)
    if meta.get('sha256') != actual_hash:
        raise RuntimeError('Backup SHA-256 mismatch!')
    with closing(sqlite3.connect(backup_path.resolve().as_uri() + '?mode=ro', uri=True)) as conn:
        check = conn.execute('PRAGMA integrity_check').fetchone()[0]
        if check != 'ok':
            raise RuntimeError(f'Backup integrity check failed: {check}')
        version = conn.execute('PRAGMA user_version').fetchone()[0]
        tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
    return {'backup': str(backup_path), 'sha256': actual_hash, 'user_version': version, 'tables': sorted(tables), 'integrity': 'ok'}


def restore(backup_path: Path, db_path: Path, safety_backup_dir: Path | None = None) -> dict:
    report = verify_backup(backup_path)
    safety = None
    if any(Path(str(db_path)+s).exists() for s in ('-wal','-shm','-journal')):
        raise RuntimeError('Restore to a fresh path without SQLite sidecars')
    if db_path.exists() and not safety_backup_dir:
        raise RuntimeError('Use a fresh destination or supply a safety backup directory')
    if db_path.is_file() and safety_backup_dir is not None:
        safety = str(backup(db_path, safety_backup_dir))
    db_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = db_path.with_name(f'.{db_path.name}.restore-{time.time_ns()}')
    try:
        with closing(sqlite3.connect(backup_path.resolve().as_uri() + '?mode=ro', uri=True)) as src, closing(sqlite3.connect(tmp_path)) as dst:
            src.backup(dst)
            if dst.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
                raise RuntimeError('Staged restore failed integrity check')
        os.replace(tmp_path, db_path)
    finally:
        tmp_path.unlink(missing_ok=True)
    return {'restored_to': str(db_path), 'safety_backup': safety, **report}


def main():
    parser = argparse.ArgumentParser(description='MuleTrace SQLite backup and restore utility.')
    sub = parser.add_subparsers(dest='cmd', required=True)

    p_bak = sub.add_parser('backup', help='Create a verified online SQLite backup.')
    p_bak.add_argument('--db', required=True, type=Path)
    p_bak.add_argument('--out-dir', required=True, type=Path)

    p_ver = sub.add_parser('verify', help='Verify backup SHA-256 and SQLite integrity.')
    p_ver.add_argument('--backup', required=True, type=Path)

    p_res = sub.add_parser('restore', help='Atomically restore a verified backup (stop app first!).')
    p_res.add_argument('--backup', required=True, type=Path)
    p_res.add_argument('--db', required=True, type=Path)
    p_res.add_argument('--safety-dir', type=Path, default=None)

    args = parser.parse_args()
    if args.cmd == 'backup':
        path = backup(args.db, args.out_dir)
        print(json.dumps({'backup': str(path), 'meta': json.loads(path.with_suffix('.json').read_text())}, indent=2))
    elif args.cmd == 'verify':
        print(json.dumps(verify_backup(args.backup), indent=2))
    elif args.cmd == 'restore':
        print(json.dumps(restore(args.backup, args.db, args.safety_dir), indent=2))


if __name__ == '__main__':
    main()
