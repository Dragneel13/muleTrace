"""Guest-only quotas. Count all application writes including Copilot citations."""
from datetime import datetime, timezone
from fastapi import HTTPException
from sqlalchemy import select, delete, func, cast, LargeBinary, union_all
from .core.security import auth_sessions
from .db.models import tables


def purge(db):
    current = datetime.now(timezone.utc).isoformat()
    db.execute(delete(auth_sessions).where(auth_sessions.c.role=='guest', auth_sessions.c.expires_at <= current))
    live = select(auth_sessions.c.analyst_id).where(auth_sessions.c.role=='guest')
    for name,t in tables.items():
        if name != 'analysts':
            db.execute(delete(t).where(t.c.actor.like('guest-%'), ~t.c.actor.in_(live)))


def check_write(db, actor):
    if not actor.startswith('guest-'):
        return
    live = db.scalar(select(auth_sessions.c.analyst_id).where(
        auth_sessions.c.analyst_id==actor, auth_sessions.c.role=='guest',
        auth_sessions.c.expires_at > datetime.now(timezone.utc).isoformat()))
    if not live:
        raise HTTPException(401, 'Guest session expired')
    usage = union_all(*(select(func.count().label('rows'), func.sum(
        func.length(cast(t.c.body, LargeBinary))).label('size')).where(t.c.actor==actor)
        for name,t in tables.items() if name!='analysts')).subquery()
    rows,size = db.execute(select(func.sum(usage.c.rows),func.sum(usage.c.size))).one()
    if rows > 500 or (size or 0) > 4*1024**2:
        raise HTTPException(429, 'Storage limit reached. Export your case and start a new guest session.')

