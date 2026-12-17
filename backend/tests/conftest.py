import pytest
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from sqlalchemy import create_engine

from backend import database, repository, search
from backend.main import app
from backend.models import Base


@pytest.fixture(autouse=True)
def isolated_database():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    TestSession = sessionmaker(bind=engine, expire_on_commit=False)
    with TestSession() as session:
        for record in search.load_schemes():
            repository.upsert_scheme(session, record)
        session.commit()

    def override_session():
        with TestSession() as session:
            yield session

    app.dependency_overrides[database.get_session] = override_session
    yield
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)
    engine.dispose()
