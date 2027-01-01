import asyncio
import json
import logging
import time
import uuid
from contextlib import asynccontextmanager
import duckdb
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import SQLAlchemyError
from .core.config import (
    ALLOWED_HOSTS,
    ALLOWED_ORIGINS,
    COOKIE_NAME,
    FORCE_HTTPS,
    IS_CLOUD,
    MAX_BODY_BYTES,
    ORIGIN,
    RATE_LIMIT_READ,
    RATE_LIMIT_WRITE,
    TIMEOUT,
    TRUST_PROXY,
)
from .core.security import (
    apply_security_headers,
    client_ip,
    current_actor,
    rate_limiter,
    resolve_auth_session,
    validate_cloud_config,
    verify_csrf,
)
from .db.models import migrate
from .repositories.state import session
from .api.v1 import auth, data, workflow, copilot

PUBLIC_CLOUD_PATHS = {
    ('GET', '/api/v1/health'),
    ('GET', '/api/v1/readiness'),
    ('GET', '/api/v1/auth/session'),
    ('POST', '/api/v1/auth/login'),
}
MUTATING_METHODS = {'POST', 'PATCH', 'PUT', 'DELETE'}


@asynccontextmanager
async def startup(app):
    import anyio
    anyio.to_thread.current_default_thread_limiter().total_tokens = 2 if IS_CLOUD else 4
    validate_cloud_config()
    if IS_CLOUD:
        from cloud.verify_bundle import verify
        from pathlib import Path
        if verify(Path.cwd()):
            raise RuntimeError('Cloud subset failed integrity check')
    migrate()
    yield


app = FastAPI(
    title='MuleTrace AI | Cloud Demo API' if IS_CLOUD else 'MuleTrace AI | Local investigation API',
    version='1.0',
    lifespan=startup,
    description='Synthetic data only. Human review priorities, no bank access. Use benchmark, replay or case0 through case4.',
    docs_url=None if IS_CLOUD else '/docs',
    redoc_url=None if IS_CLOUD else '/redoc',
    openapi_url=None if IS_CLOUD else '/openapi.json',
)
for module in (auth, data, workflow, copilot):
    app.include_router(module.router, prefix='/api/v1', tags=[module.__name__.split('.')[-1]])


def error(request, status, message, headers=None):
    return JSONResponse(dict(error=message, request_id=request.state.rid), status_code=status, headers=headers)


@app.exception_handler(HTTPException)
async def http_error(request, exc):
    return error(request, exc.status_code, exc.detail, headers=getattr(exc, 'headers', None))


@app.exception_handler(RequestValidationError)
async def bad(request, exc):
    return error(request, 422, [dict(field=x['loc'], message=x['msg']) for x in exc.errors()])


@app.middleware('http')
async def boundary(request: Request, call_next):
    start = time.perf_counter()
    request.state.rid = uuid.uuid4().hex
    actor_token = None
    try:
        origin = request.headers.get('origin')
        base_origin = str(request.base_url).rstrip('/')
        host_header = (request.url.hostname or '').lower()
        cl_raw = request.headers.get('content-length', '0')
        content_length = int(cl_raw) if cl_raw.isdigit() else MAX_BODY_BYTES + 1

        if IS_CLOUD:
            # In cloud mode, allowlist hostnames, origins, and HTTPS (when behind proxy).
            probe = request.method=='GET' and request.url.path in ('/api/v1/health','/api/v1/readiness')
            internal = probe and host_header in ('127.0.0.1','localhost','healthcheck.railway.app')
            allowed_host_match = internal or host_header in ALLOWED_HOSTS
            proto=request.headers.get('x-forwarded-proto',request.url.scheme) if TRUST_PROXY else request.url.scheme
            if not allowed_host_match:
                response = error(request, 403, 'Host denied')
            elif FORCE_HTTPS and not internal and proto.lower() != 'https':
                response = error(request, 403, 'HTTPS required')
            elif origin is not None and origin not in ALLOWED_ORIGINS:
                response = error(request, 403, 'Origin denied')
            elif 'transfer-encoding' in request.headers or content_length > MAX_BODY_BYTES or len(request.url.query) > 4096:
                response = error(request, 413, 'Request exceeds cloud limit')
            elif request.method in MUTATING_METHODS and request.headers.get('content-type','').split(';')[0].lower()!='application/json':
                response = error(request,415,'Expected JSON')
            elif request.method == 'OPTIONS':
                response = await call_next(request)
            else:
                method = request.method.upper()
                path = request.url.path
                is_public = (method, path) in PUBLIC_CLOUD_PATHS
                ip = client_ip(request)
                auth_record = None
                if not is_public:
                    raw_token = request.cookies.get(COOKIE_NAME)
                    with session() as db:
                        auth_record = resolve_auth_session(db, raw_token)
                    if not auth_record:
                        response = error(request, 401, 'Authentication required')
                    elif method in MUTATING_METHODS and not verify_csrf(request.headers.get('x-csrf-token'), auth_record['csrf_token']):
                        response = error(request, 403, 'Invalid CSRF token')
                    else:
                        actor_id = auth_record['analyst_id']
                        rl_key = ('write:' if method in MUTATING_METHODS else 'read:')+actor_id
                        limit = RATE_LIMIT_WRITE if method in MUTATING_METHODS else RATE_LIMIT_READ
                        allowed, retry_after = rate_limiter.check(rl_key, limit, 60)
                        if not allowed:
                            response = error(request, 429, 'Rate limit exceeded', headers={'Retry-After': str(retry_after)})
                        else:
                            actor_token = current_actor.set(actor_id)
                            response = await asyncio.wait_for(call_next(request), TIMEOUT)
                else:
                    # Still apply a gentle read rate limit on public endpoints (login has its own tighter limit).
                    if path != '/api/v1/auth/login':
                        allowed, retry_after = rate_limiter.check(f'pub:{ip}', RATE_LIMIT_READ, 60)
                        if not allowed:
                            response = error(request, 429, 'Rate limit exceeded', headers={'Retry-After': str(retry_after)})
                        else:
                            response = await asyncio.wait_for(call_next(request), TIMEOUT)
                    else:
                        response = await asyncio.wait_for(call_next(request), TIMEOUT)
        else:
            # Preserved local loopback boundary.
            if (
                not request.client
                or request.client.host not in ('127.0.0.1', '::1', 'testclient')
                or request.url.hostname not in ('localhost', '127.0.0.1', '::1', 'testserver')
            ):
                response = error(request, 403, 'Loopback demo only')
            elif origin not in (None, ORIGIN, base_origin):
                response = error(request, 403, 'Origin denied')
            elif 'transfer-encoding' in request.headers or content_length > MAX_BODY_BYTES or len(request.url.query) > 4096:
                response = error(request, 413, 'Request exceeds local limit')
            else:
                response = await asyncio.wait_for(call_next(request), TIMEOUT)
    except (TimeoutError, duckdb.InterruptException):
        response = error(request, 504, 'Deadline exceeded. Check saved state before retrying.')
    except (FileNotFoundError, duckdb.Error, SQLAlchemyError):
        response = error(request, 503, 'Check database, Phase 2 features, frozen model and graph build')
    except (ValueError, OverflowError):
        response = error(request, 422, 'Invalid value or incompatible dataset')
    except Exception as exc:
        logging.error(type(exc).__name__)
        response = error(request, 500, 'Internal service error')
    finally:
        if actor_token is not None:
            current_actor.reset(actor_token)

    response.headers['X-Request-ID'] = request.state.rid
    apply_security_headers(response, IS_CLOUD, FORCE_HTTPS)
    logging.getLogger('uvicorn.error').info(
        json.dumps(
            dict(
                id=request.state.rid,
                status=response.status_code,
                method=request.method,
                route=getattr(request.scope.get('route'), 'path', 'unknown'),
                ms=round(1000 * (time.perf_counter() - start), 1),
            )
        )
    )
    return response


app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS if IS_CLOUD else [ORIGIN],
    allow_credentials=IS_CLOUD,
    allow_methods=['GET', 'POST', 'PATCH', 'OPTIONS'] if IS_CLOUD else ['GET', 'POST', 'PATCH'],
    allow_headers=['Content-Type', 'X-CSRF-Token'] if IS_CLOUD else ['Content-Type'],
)
