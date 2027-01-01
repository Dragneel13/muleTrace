"""Cloud-only session bootstrap. Never issue a user-selected identity."""
from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select, func
from ...core.config import ALLOWED_ORIGINS, COOKIE_NAME, SESSION_TTL_SECONDS, load_subset_info
from ...core.security import (auth_sessions, client_ip, create_auth_session, rate_limiter,
                              resolve_auth_session, revoke_auth_session)
from ...repositories.state import session
from ...guest import purge
from ...db.models import engine

router = APIRouter(prefix='/auth')


class Empty(BaseModel):
    model_config = ConfigDict(extra='forbid')


def describe(record):
    result = dict(mode='cloud', auth_required=True, authenticated=bool(record),
                  ephemeral_storage=False, subset=load_subset_info())
    for field in ('analyst_id','role','csrf_token','expires_at'):
        result[field] = record[field] if record else None
    return result


@router.get('/session')
def status(request: Request):
    with session() as db:
        return describe(resolve_auth_session(db, request.cookies.get(COOKIE_NAME)))


@router.post('/guest')
def guest(body: Empty, request: Request, response: Response):
    # This endpoint has no prior CSRF token. Require an exact origin and JSON,
    # and never replace an existing live identity.
    if request.headers.get('origin') not in ALLOWED_ORIGINS or request.url.query:
        raise HTTPException(403, 'Invalid guest request')
    with session(True) as db:
        record = resolve_auth_session(db, request.cookies.get(COOKIE_NAME))
        if record:
            return describe(record)
        ip = client_ip(request)
        for key, limit in [('guest:'+ip, 30), ('guest-global', 60)]:
            allowed, delay = rate_limiter.check(key, limit, 60)
            if not allowed:
                raise HTTPException(429, 'Please retry shortly', headers={'Retry-After':str(delay)})
        purge(db)
        if db.scalar(select(func.count()).select_from(auth_sessions).where(auth_sessions.c.role=='guest')) >= 150:
            raise HTTPException(429, 'Guest capacity reached. Please retry later.')
        token, info = create_auth_session(db, ip, role='guest')
    response.set_cookie(COOKIE_NAME, token, secure=True, httponly=True, samesite='lax',
                        max_age=SESSION_TTL_SECONDS, path='/')
    return describe(info)


@router.post('/logout')
def logout(request: Request, response: Response):
    # Middleware has authenticated the cookie and validated CSRF.
    with engine.begin() as db:
        db.exec_driver_sql('BEGIN IMMEDIATE')
        revoke_auth_session(db, request.cookies.get(COOKIE_NAME))
        purge(db)
    response.delete_cookie(COOKIE_NAME, path='/', secure=True, httponly=True, samesite='lax')
    return {'authenticated':False}


