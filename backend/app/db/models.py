from pathlib import Path
from sqlalchemy import MetaData, Table, Column, String, JSON, create_engine, event
from ..core.config import DB, ACTOR, IS_CLOUD

Path(DB).parent.mkdir(parents=True, exist_ok=True)
engine = create_engine('sqlite:///' + DB, connect_args={'check_same_thread': False, 'timeout': 10})

if IS_CLOUD:
    @event.listens_for(engine, 'connect')
    def _set_sqlite_pragma(dbapi_conn, _connection_record):
        cursor = dbapi_conn.cursor()
        cursor.execute('PRAGMA journal_mode=WAL')
        cursor.execute('PRAGMA busy_timeout=10000')
        cursor.execute('PRAGMA synchronous=NORMAL')
        cursor.execute('PRAGMA foreign_keys=ON')
        cursor.close()

meta = MetaData()
tables = {}
for name in ('analysts', 'cases', 'entities', 'investigations', 'traces', 'evidence', 'notes', 'decisions', 'reviews', 'audit', 'sessions', 'citations'):
    tables[name] = Table(
        name, meta,
        Column('id', String, primary_key=True),
        Column('owner', String, index=True),
        Column('dataset', String, index=True),
        Column('created', String),
        Column('actor', String, index=True),
        Column('body', JSON),
    )


def migrate():
    with engine.begin() as db:
        version = db.exec_driver_sql('PRAGMA user_version').scalar()
        if version > 2:
            raise RuntimeError('Unsupported DB version')
        if version == 0:
            meta.create_all(db)
            db.execute(tables['analysts'].insert().values(id=ACTOR, body={'role': 'local demo'}))
        if version < 2:
            tables['citations'].create(db, checkfirst=True)
            db.exec_driver_sql('PRAGMA user_version=2')
        if IS_CLOUD:
            from ..core.security import ensure_auth_table
            ensure_auth_table(db)
