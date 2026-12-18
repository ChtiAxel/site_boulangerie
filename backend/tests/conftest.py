import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import Base, get_db
from app.main import create_app

KEEP_TABLES = {"allergens"}


@pytest.fixture(scope="session")
def engine():
    eng = create_engine(get_settings().test_database_url, pool_pre_ping=True)
    # Task 2 adds `alembic upgrade head` here.
    yield eng
    eng.dispose()


@pytest.fixture
def db(engine):
    with Session(engine) as session:
        yield session
    tables = [t.name for t in Base.metadata.sorted_tables if t.name not in KEEP_TABLES]
    if tables:
        with engine.begin() as conn:
            quoted = ", ".join(f'"{n}"' for n in tables)
            conn.execute(text(f"TRUNCATE {quoted} RESTART IDENTITY CASCADE"))


@pytest.fixture
def client(db):
    app = create_app()
    app.dependency_overrides[get_db] = lambda: db
    with TestClient(app) as c:
        yield c
