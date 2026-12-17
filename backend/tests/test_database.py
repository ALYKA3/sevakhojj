import json
import shutil

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend import config, repository, search
from backend.models import Base, Scheme, SchemeEmbedding, SchemePassage, SchemeTranslation
from database.import_json import run_import


def test_initial_migration_creates_schema_on_isolated_database(tmp_path, monkeypatch):
    path = tmp_path / "migration.sqlite"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path.as_posix()}")
    monkeypatch.setenv("DATABASE_URL_UNPOOLED", "")
    alembic_config = Config("alembic.ini")
    alembic_config.set_main_option("path_separator", "os")

    command.upgrade(alembic_config, "head")

    engine = create_engine(f"sqlite:///{path.as_posix()}")
    assert set(__import__("sqlalchemy").inspect(engine).get_table_names()) >= {
        "alembic_version", "schemes", "scheme_translations", "scheme_passages", "scheme_embeddings",
    }
    engine.dispose()


@pytest.fixture
def db_session():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory() as session:
        yield session
    engine.dispose()


def test_scheme_insert_retrieve_translations_eligibility_and_embedding(db_session, monkeypatch):
    monkeypatch.setattr(config, "MODE", "mock")
    record = search.load_schemes()[0]
    repository.upsert_scheme(db_session, record)
    db_session.commit()

    found = repository.get_schemes(db_session, category=record["category"])
    assert any(item["id"] == record["id"] for item in found)
    hindi = next((item for item in search.load_schemes() if item["localized"]), None)
    repository.upsert_scheme(db_session, hindi)
    db_session.commit()
    translated = repository.get_schemes(db_session)
    translated = next(item for item in translated if item["id"] == hindi["id"])
    assert translated["localized"]["hi"]["title"]
    assert translated["eligibility"]

    vendor = next(item for item in search.load_schemes() if item.get("multilingual_passages"))
    repository.upsert_scheme(db_session, vendor)
    db_session.commit()
    assert any(item.language_code == "bn" for item in db_session.scalars(
        select(SchemePassage).where(SchemePassage.scheme_id == vendor["id"])))

    text = repository.scheme_text(record)
    vector = [1.0] * config.MOCK_EMBEDDING_DIMENSIONS
    repository.save_embedding(db_session, record["id"], text, vector)
    db_session.commit()
    cached = repository.get_embedding(db_session, record["id"], text)
    assert cached.vector == vector
    assert cached.dimensions == len(vector)


def test_duplicate_scheme_ids_are_rejected_by_primary_key(db_session):
    record = search.load_schemes()[0]
    repository.upsert_scheme(db_session, record)
    db_session.commit()
    duplicate = Scheme(id=record["id"], title="duplicate")
    db_session.add(duplicate)
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_json_import_is_idempotent_and_reports_counts(db_session, tmp_path, monkeypatch):
    monkeypatch.setattr(config, "MODE", "mock")
    source = tmp_path / "services.json"
    shutil.copyfile(config.DATA, source)
    cache_path = tmp_path / "mock-vectors.json"
    records = json.loads(source.read_text(encoding="utf-8"))
    sample = records[0]
    cache_path.write_text(json.dumps({search.scheme_cache_key(repository.scheme_text(sample)):
                                      [1.0] * config.MOCK_EMBEDDING_DIMENSIONS}), encoding="utf-8")
    factory = sessionmaker(bind=db_session.get_bind(), expire_on_commit=False)

    first = run_import(source, cache_path, factory)
    second = run_import(source, cache_path, factory)

    assert first["imported"] == len(records)
    assert first["failed"] == 0
    assert first["embeddings_imported"] == 1
    assert second["imported"] == len(records)
    assert second["inserted"] == 0
    assert second["updated"] == len(records)
    assert second["embeddings_imported"] == 1
    assert db_session.scalar(select(func.count()).select_from(Scheme)) == len(records)
    assert db_session.scalar(select(func.count()).select_from(SchemeEmbedding)) == 1
