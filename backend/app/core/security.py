import contextvars
import hashlib
import hmac
import secrets
import threading
import time
from collections import deque
from datetime import datetime, timedelta, timezone
from sqlalchemy import Column, MetaData, String, Table, delete, select
from .config import (
    ACCESS_CODE,
    ACCESS_CODE_HASH,
    ACTOR,
    ALLOWED_HOSTS,
    ALLOWED_ORIGINS,
    COOKIE_SAMESITE,
    IS_CLOUD,
    SESSION_SECRET,
    SESSION_TTL_SECONDS,
    COOKIE_SECURE, FORCE_HTTPS, DB, SUBSET_MANIFEST, load_subset_info,
)

current_actor: contextvars.ContextVar[str] = contextvars.ContextVar('current_actor', default=ACTOR)

auth_meta = MetaData()
auth_sessions = Table(
    'auth_sessions',
    auth_meta,
    Column('token_hash', String, primary_key=True),
    Column('analyst_id', String, index=True, nullable=False),
    Column('role', String, nullable=False),
    Column('csrf_token', String, nullable=False),
    Column('created_at', String, nullable=False),
    Column('expires_at', String, nullable=False),
    Column('ip_hash', String, nullable=False),
)

_PBKDF2_ITERS = 260_000


def get_actor() -> str:
    return current_actor.get() if IS_CLOUD else ACTOR


def hash_access_code(code: str, salt: str | None = None, iterations: int = _PBKDF2_ITERS) -> str:
    if salt is None:
        salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac('sha256', code.encode('utf-8'), bytes.fromhex(salt), iterations).hex()
    return f'pbkdf2_sha256${iterations}${salt}${digest}'


def verify_access_code(candidate: str) -> bool:
    if not candidate or len(candidate) > 256:
        return False
    if ACCESS_CODE_HASH:
        try:
            algo, iters_s, salt, expected = ACCESS_CODE_HASH.split('$', 3)
            if algo != 'pbkdf2_sha256':
                return False
            iters = int(iters_s)
            if iters < 10_000:
                return False
            actual = hashlib.pbkdf2_hmac('sha256', candidate.encode('utf-8'), bytes.fromhex(salt), iters).hex()
            return hmac.compare_digest(actual, expected)
        except Exception:
            return False
    return False


def validate_cloud_config() -> None:
    if not IS_CLOUD:
        return
    errors = []
    if len(SESSION_SECRET) < 32 or SESSION_SECRET.startswith('REPLACE_'):
        errors.append('MULE_SESSION_SECRET must be at least 32 characters')
    import re
    from urllib.parse import urlsplit
    from pathlib import Path
    if ACCESS_CODE or not re.fullmatch(r'pbkdf2_sha256\$[0-9]{6,7}\$[0-9a-f]{32}\$[0-9a-f]{64}',ACCESS_CODE_HASH) or not 260000<=int(ACCESS_CODE_HASH.split('$')[1])<=2000000:
        errors.append('Use cloud/hash_password.py and set only MULE_ACCESS_CODE_HASH')
    if not COOKIE_SECURE or not FORCE_HTTPS:
        errors.append('Secure cookies and HTTPS are required')
    if any(urlsplit(o).scheme!='https' or not urlsplit(o).hostname or urlsplit(o).username or o!='https://'+urlsplit(o).netloc for o in ALLOWED_ORIGINS):
        errors.append('Use exact HTTPS origins')
    if not Path(DB).is_absolute() or Path(DB).resolve().is_relative_to(Path('data').resolve()):
        errors.append('Use an absolute state path outside analytical data')
    if SUBSET_MANIFEST.resolve()!=Path('subset.json').resolve() or not load_subset_info():
        errors.append('Missing isolated cloud working directory or manifest')
    if not ALLOWED_ORIGINS or any('*' in o for o in ALLOWED_ORIGINS):
        errors.append('MULE_ALLOWED_ORIGINS must be explicit origins without wildcards')
    if not ALLOWED_HOSTS or any('*' in h for h in ALLOWED_HOSTS):
        errors.append('MULE_ALLOWED_HOSTS must list explicit hostnames without wildcards')
    if COOKIE_SAMESITE not in ('lax', 'strict', 'none'):
        errors.append('MULE_COOKIE_SAMESITE must be lax, strict, or none')
    if errors:
        raise RuntimeError('Invalid cloud security configuration: ' + '; '.join(errors))


def token_digest(raw_token: str) -> str:
    key = SESSION_SECRET.encode('utf-8') if SESSION_SECRET else b'local-dev-unused'
    return hmac.new(key, raw_token.encode('utf-8'), hashlib.sha256).hexdigest()


def ip_digest(ip: str) -> str:
    key = SESSION_SECRET.encode('utf-8') if SESSION_SECRET else b'local-dev-unused'
    return hmac.new(key, ip.encode('utf-8'), hashlib.sha256).hexdigest()[:24]


def client_ip(request) -> str:
    # Never let a forwarding chain choose the rate limiter bucket.
    return (request.client.host if request.client else 'unknown')[:64]


def ensure_auth_table(db) -> None:
    auth_sessions.create(db, checkfirst=True)


def create_auth_session(db, ip: str, role: str = 'cloud-analyst') -> tuple[str, dict]:
    ensure_auth_table(db)
    raw_token = secrets.token_urlsafe(32)
    csrf_token = secrets.token_urlsafe(24)
    analyst_id = 'analyst-' + secrets.token_hex(8)
    now_dt = datetime.now(timezone.utc)
    exp_dt = now_dt + timedelta(seconds=SESSION_TTL_SECONDS)
    # Opportunistic cleanup of expired sessions.
    db.execute(delete(auth_sessions).where(auth_sessions.c.expires_at <= now_dt.isoformat()))
    db.execute(
        auth_sessions.insert().values(
            token_hash=token_digest(raw_token),
            analyst_id=analyst_id,
            role=role,
            csrf_token=csrf_token,
            created_at=now_dt.isoformat(),
            expires_at=exp_dt.isoformat(),
            ip_hash=ip_digest(ip),
        )
    )
    info = {
        'analyst_id': analyst_id,
        'role': role,
        'csrf_token': csrf_token,
        'expires_at': exp_dt.isoformat(),
    }
    return raw_token, info


def resolve_auth_session(db, raw_token: str | None) -> dict | None:
    if not raw_token or len(raw_token) > 256:
        return None
    ensure_auth_table(db)
    th = token_digest(raw_token)
    row = db.execute(select(auth_sessions).where(auth_sessions.c.token_hash == th)).mappings().first()
    if not row:
        return None
    now_iso = datetime.now(timezone.utc).isoformat()
    if row['expires_at'] <= now_iso:
        db.execute(delete(auth_sessions).where(auth_sessions.c.token_hash == th))
        return None
    return dict(row)


def revoke_auth_session(db, raw_token: str | None) -> None:
    if not raw_token or len(raw_token) > 256:
        return
    ensure_auth_table(db)
    db.execute(delete(auth_sessions).where(auth_sessions.c.token_hash == token_digest(raw_token)))


def verify_csrf(header_token: str | None, expected_token: str | None) -> bool:
    if not header_token or not expected_token:
        return False
    return hmac.compare_digest(header_token.encode('utf-8'), expected_token.encode('utf-8'))


class RateLimiter:
    """Thread-safe sliding-window in-memory rate limiter."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._buckets: dict[str, deque[float]] = {}

    def check(self, key: str, limit: int, window_seconds: int) -> tuple[bool, int]:
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            q = self._buckets.get(key)
            if q is None:
                q = deque()
                self._buckets[key] = q
            while q and q[0] <= cutoff:
                q.popleft()
            if len(q) >= limit:
                retry_after = max(1, int(q[0] + window_seconds - now) + 1)
                return False, retry_after
            q.append(now)
            if len(self._buckets) > 10_000:
                stale = [k for k, v in self._buckets.items() if not v or v[-1] <= cutoff]
                for k in stale:
                    del self._buckets[k]
            return True, 0


rate_limiter = RateLimiter()


def apply_security_headers(response, is_cloud: bool, force_https: bool) -> None:
    response.headers.setdefault('X-Content-Type-Options', 'nosniff')
    response.headers.setdefault('X-Frame-Options', 'DENY')
    response.headers.setdefault('Referrer-Policy', 'no-referrer')
    response.headers.setdefault('Cache-Control', 'no-store')
    if is_cloud:
        response.headers.setdefault('Content-Security-Policy', "default-src 'none'; frame-ancestors 'none'")
        response.headers.setdefault('Permissions-Policy', 'camera=(), microphone=(), geolocation=()')
        if force_https:
            response.headers.setdefault('Strict-Transport-Security', 'max-age=31536000; includeSubDomains')
