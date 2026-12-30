import os
from pathlib import Path
import duckdb


def connect():
    mem = os.getenv('MULE_DUCKDB_MEMORY_LIMIT', '2GB')
    threads = max(1, int(os.getenv('MULE_DUCKDB_THREADS', '4')))
    temp_dir = os.getenv('MULE_DUCKDB_TEMP_DIR', 'data/spill')
    Path(temp_dir).mkdir(parents=True, exist_ok=True)
    db = duckdb.connect()
    db.execute(f"set memory_limit='{mem}'; set threads={threads}; set temp_directory='{Path(temp_dir).as_posix()}'")
    return db


def save(db, sql, path):
    return db.execute(f"COPY ({sql}) TO 'data/{path}.parquet' (FORMAT parquet, COMPRESSION zstd)").fetchone()[0]
