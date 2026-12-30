from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field
from ...core.config import (
    ACTOR,
    COOKIE_NAME,
    COOKIE_SAMESITE,
    COOKIE_SECURE,
    EPHEMERAL_STORAGE,
    IS_CLOUD,
    MODE,
    RATE_LIMIT_LOGIN,
    SESSION_TTL_SECONDS,
    load_subset_info,
)
from ...core.security import (
    client_ip,
    create_auth_session,
    rate_limiter,
    resolve_auth_session,
    revoke_auth_session,
    verify_access_code,
    verify_csrf,
)
from ...repositories.state import session

router = APIRouter(prefix='/auth')


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    access_code: str = Field(min_length=1, max_length=256)


@router.get('/session')
def session_status(request: Request):
    subset = load_subset_info()
    if not IS_CLOUD:
        return {
            'mode': MODE,
            'auth_required': False,
            'authenticated': True,
            'analyst_id': ACTOR,
            'role': 'local demo',
            'csrf_token': None,
            'expires_at': None,
            'ephemeral_storage': False,
            'subset': subset,
        }
    raw_token = request.cookies.get(COOKIE_NAME)
    with session() as db:
        record = resolve_auth_session(db, raw_token)
    if not record:
        return {
            'mode': MODE,
            'auth_required': True,
            'authenticated': False,
            'analyst_id': None,
            'role': None,
            'csrf_token': None,
            'expires_at': None,
            'ephemeral_storage': False,
            'subset': subset,
        }
    return {
        'mode': MODE,
        'auth_required': True,
        'authenticated': True,
        'analyst_id': record['analyst_id'],
        'role': record['role'],
        'csrf_token': record['csrf_token'],
        'expires_at': record['expires_at'],
        'ephemeral_storage': EPHEMERAL_STORAGE,
        'subset': subset,
    }


@router.post('/login')
def login(payload: LoginRequest, request: Request, response: Response):
    if not IS_CLOUD:
        return {
            'mode': MODE,
            'auth_required': False,
            'authenticated': True,
            'analyst_id': ACTOR,
            'role': 'local demo',
            'csrf_token': None,
            'expires_at': None,
            'subset': load_subset_info(),
        }
    ip = client_ip(request)
    allowed, retry_after = rate_limiter.check(f'login:{ip}', RATE_LIMIT_LOGIN, 300)
    if not allowed:
        raise HTTPException(429, 'Too many sign-in attempts. Please wait and retry.', headers={'Retry-After': str(retry_after)})
    if not verify_access_code(payload.access_code):
        raise HTTPException(401, 'Invalid access code')
    with session(True) as db:
        raw_token, info = create_auth_session(db, ip)
    response.set_cookie(
        key=COOKIE_NAME,
        value=raw_token,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite=COOKIE_SAMESITE,
        max_age=SESSION_TTL_SECONDS,
        path='/',
    )
    return {
        'mode': MODE,
        'auth_required': True,
        'authenticated': True,
        **info,
        'ephemeral_storage': EPHEMERAL_STORAGE,
        'subset': load_subset_info(),
    }


@router.post('/logout')
def logout(request: Request, response: Response):
    if IS_CLOUD:
        raw_token = request.cookies.get(COOKIE_NAME)
        with session(True) as db:
            record = resolve_auth_session(db, raw_token)
            if record and not verify_csrf(request.headers.get('x-csrf-token'), record['csrf_token']):
                raise HTTPException(403, 'Invalid CSRF token')
            revoke_auth_session(db, raw_token)
        response.delete_cookie(key=COOKIE_NAME, path='/', httponly=True, secure=COOKIE_SECURE, samesite=COOKIE_SAMESITE)
    return {'authenticated': False}
