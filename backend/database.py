from collections.abc import Generator
import threading

from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from . import config


def make_engine(url: str | None = None):
    database_url = url or config.DATABASE_URL
    options = {"pool_pre_ping": True, "pool_size": 5, "max_overflow": 10}
    if database_url.startswith("sqlite"):
        options = {"pool_pre_ping": True, "connect_args": {"check_same_thread": False}}
        if database_url.endswith(":memory:"):
            options["poolclass"] = StaticPool
    connect_args = config.DATABASE_CONNECT_ARGS if database_url == config.DATABASE_URL else {}
    if connect_args:
        options["connect_args"] = connect_args
    return create_engine(database_url, **options)


_engine = None
_session_factory = None
_engine_lock = threading.Lock()


def get_engine():
    global _engine, _session_factory
    if _engine is None:
        with _engine_lock:
            if _engine is None:
                _engine = make_engine()
                _session_factory = sessionmaker(bind=_engine, autoflush=False, expire_on_commit=False)
    return _engine


def SessionLocal():
    get_engine()
    return _session_factory()


def get_session() -> Generator[Session, None, None]:
    try:
        session = SessionLocal()
    except (SQLAlchemyError, ImportError) as exc:
        from fastapi import HTTPException
        raise HTTPException(503, "Database is unavailable.") from exc
    try:
        yield session
    finally:
        session.close()
