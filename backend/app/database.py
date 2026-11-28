from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import settings

if settings.uses_sqlite:
    engine = create_engine(settings.database_url, connect_args={"check_same_thread": False})
else:
    # Managed Postgres (Supabase pooler / Neon / RDS). Two realities shape this:
    #   1. Render's free tier sleeps the service, so every connection in the pool
    #      is stale on wake: pool_pre_ping revalidates before handing one out.
    #   2. Supabase's pooler culls idle connections, so recycle well inside that
    #      window and keep the pool small (free tiers cap connections).
    engine = create_engine(
        settings.database_url,
        pool_pre_ping=True,
        pool_recycle=300,
        pool_size=5,
        max_overflow=5,
    )
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def ensure_schema():
    """Create missing tables, then additively add any columns the models declare
    but an existing SQLite database lacks. This makes an older finbuddy.db
    forward-compatible instead of 500ing on the missing column (the usual cause
    of an out-of-nowhere login/query error after the schema grows). No-op for
    columns that already exist; skipped entirely on non-SQLite backends where
    real migrations (Alembic) should be used."""
    Base.metadata.create_all(bind=engine)
    # create_all only indexes *new* tables; add indexes declared later to existing ones.
    with engine.begin() as conn:
        for table in Base.metadata.sorted_tables:
            for index in table.indexes:
                index.create(bind=conn, checkfirst=True)
    if not engine.url.get_backend_name().startswith("sqlite"):
        return
    insp = inspect(engine)
    tables = set(insp.get_table_names())
    with engine.begin() as conn:
        for table in Base.metadata.sorted_tables:
            if table.name not in tables:
                continue
            have = {c["name"] for c in insp.get_columns(table.name)}
            for col in table.columns:
                if col.name in have:
                    continue
                coltype = col.type.compile(dialect=engine.dialect)
                default = ""
                d = col.default
                if d is not None and getattr(d, "is_scalar", False):
                    val = d.arg
                    if isinstance(val, bool):
                        default = f" DEFAULT {1 if val else 0}"
                    elif isinstance(val, (int, float)):
                        default = f" DEFAULT {val}"
                    elif isinstance(val, str):
                        default = " DEFAULT '{}'".format(val.replace("'", "''"))
                conn.execute(text(
                    f'ALTER TABLE "{table.name}" ADD COLUMN "{col.name}" {coltype}{default}'
                ))
