import json
import os
from functools import lru_cache
from pathlib import Path

MODE = os.getenv('MULE_MODE', 'local').strip().lower()
if MODE not in ('local', 'cloud'):
    raise RuntimeError(f'Invalid MULE_MODE: {MODE!r}. Expected "local" or "cloud".')
IS_CLOUD = MODE == 'cloud'

DB = os.getenv('MULE_DB', 'data/application.sqlite')
EPHEMERAL_STORAGE = os.getenv('MULE_EPHEMERAL_STORAGE', 'false').strip().lower() in ('1', 'true', 'yes')
TIMEOUT = float(os.getenv('MULE_TIMEOUT', '30'))
GRAPH = float(os.getenv('MULE_GRAPH_SECONDS', '8'))
ORIGIN = os.getenv('MULE_ORIGIN', 'http://localhost:5173').rstrip('/')

def _csv_env(name: str, default: list[str]) -> list[str]:
    raw = os.getenv(name, '')
    if not raw.strip():
        return default
    return [item.strip().rstrip('/') for item in raw.split(',') if item.strip()]

ALLOWED_ORIGINS = _csv_env('MULE_ALLOWED_ORIGINS', [ORIGIN])
ALLOWED_HOSTS = [h.lower() for h in _csv_env('MULE_ALLOWED_HOSTS', [])]
TRUST_PROXY = os.getenv('MULE_TRUST_PROXY', 'false').strip().lower() in ('1', 'true', 'yes')
FORCE_HTTPS = os.getenv('MULE_FORCE_HTTPS', 'true' if IS_CLOUD else 'false').strip().lower() in ('1', 'true', 'yes')

SESSION_SECRET = os.getenv('MULE_SESSION_SECRET', '')
ACCESS_CODE = os.getenv('MULE_ACCESS_CODE', '')
ACCESS_CODE_HASH = os.getenv('MULE_ACCESS_CODE_HASH', '')
SESSION_TTL_SECONDS = max(300, min(86400, int(os.getenv('MULE_SESSION_TTL_SECONDS', '28800'))))
COOKIE_NAME = os.getenv('MULE_COOKIE_NAME', 'mule_session')
COOKIE_SAMESITE = os.getenv('MULE_COOKIE_SAMESITE', 'lax').strip().lower()
COOKIE_SECURE = os.getenv('MULE_COOKIE_SECURE', 'true' if IS_CLOUD else 'false').strip().lower() in ('1', 'true', 'yes')

RATE_LIMIT_LOGIN = max(1, int(os.getenv('MULE_RATE_LIMIT_LOGIN', '10')))
RATE_LIMIT_WRITE = max(1, int(os.getenv('MULE_RATE_LIMIT_WRITE', '30')))
RATE_LIMIT_READ = max(1, int(os.getenv('MULE_RATE_LIMIT_READ', '120')))
MAX_BODY_BYTES = max(1024, int(os.getenv('MULE_MAX_BODY_BYTES', '65536')))

DUCKDB_MEMORY_LIMIT = os.getenv('MULE_DUCKDB_MEMORY_LIMIT', '192MB' if IS_CLOUD else '2GB')
DUCKDB_THREADS = max(1, int(os.getenv('MULE_DUCKDB_THREADS', '1' if IS_CLOUD else '4')))
DUCKDB_TEMP_DIR = os.getenv('MULE_DUCKDB_TEMP_DIR', '/tmp/muletrace-spill' if IS_CLOUD else 'data/spill')

ROOT = Path(os.getenv('MULE_INVESTIGATIONS_DIR', 'data/investigations'))
MODEL = Path(os.getenv('MULE_MODEL_PATH', 'artifacts/models/CTGI.ubj'))
SUBSET_MANIFEST = Path(os.getenv('MULE_SUBSET_MANIFEST', 'subset.json'))
ACTOR = 'demo-analyst'

@lru_cache(1)
def load_subset_info() -> dict | None:
    if not IS_CLOUD or not SUBSET_MANIFEST.is_file():
        return None
    try:
        data = json.loads(SUBSET_MANIFEST.read_text(encoding='utf-8'))
    except Exception:
        return None
    if not isinstance(data, dict) or not data.get('profile'):
        return None
    return {k: v for k, v in data.items() if k != 'files'}
