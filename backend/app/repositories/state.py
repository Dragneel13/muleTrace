from contextlib import contextmanager
from uuid import uuid4
from datetime import datetime, timezone
from sqlalchemy import select, func
from fastapi import HTTPException
from ..core.config import IS_CLOUD
from ..core.security import get_actor
from ..db.models import tables, engine


def now():
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def session(write=False):
    with engine.begin() as db:
        if write:
            db.exec_driver_sql('BEGIN IMMEDIATE')
        yield db


def _scope_actor(sql, t):
    if IS_CLOUD:
        return sql.where(t.c.actor == get_actor())
    return sql


def get(db, name, key, dataset=None):
    t = tables[name]
    sql = select(t).where(t.c.id == key)
    if IS_CLOUD and name != 'analysts':
        sql = sql.where(t.c.actor == get_actor())
    row = db.execute(sql).mappings().first()
    if not row or dataset and row.dataset != dataset:
        raise HTTPException(404, 'Record not found in this dataset')
    return dict(row)


def put(db, name, dataset, body, owner=None, key=None):
    t = tables[name]
    actor = get_actor()
    record = dict(id=key or uuid4().hex, dataset=dataset, owner=owner, actor=actor, created=now(), body=body)
    if key:
        existing = get(db, name, key)
        record['created'] = existing['created']
        db.execute(t.update().where(t.c.id == key).values(**record))
    else:
        db.execute(t.insert().values(**record))
    return record


def listing(db, name, owner=None, dataset=None):
    t = tables[name]
    sql = select(t).order_by(t.c.created.desc())
    if owner:
        sql = sql.where(t.c.owner == owner)
    if dataset:
        sql = sql.where(t.c.dataset == dataset)
    sql = _scope_actor(sql, t)
    return [dict(r) for r in db.execute(sql).mappings()]


def audit(db, case, action, reason, previous=None):
    put(db, 'audit', case['dataset'], dict(action=action, reason=reason, previous=previous), case['id'])


def review_map(dataset):
    with session() as db:
        return {r['owner']: r['body']['outcome'] for r in reversed(listing(db, 'reviews', dataset=dataset))}


def search_cases(db, dataset, status, q, offset, limit,start=None,end=None):
    t = tables['cases']
    query = _scope_actor(select(t), t)
    if dataset:
        query = query.where(t.c.dataset == dataset)
    if start: query=query.where(func.substr(t.c.created,1,19)>=start.isoformat()[:19])
    if end: query=query.where(func.substr(t.c.created,1,19)<=end.isoformat()[:19])
    if status:
        query = query.where(t.c.body['status'].as_string() == status)
    if q:
        query = query.where((t.c.id + t.c.body['title'].as_string()).icontains(q, autoescape=True))
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    page = query.order_by(t.c.created.desc(), t.c.id).offset(offset).limit(limit)
    return dict(items=[dict(r) for r in db.execute(page).mappings()], total=total)
