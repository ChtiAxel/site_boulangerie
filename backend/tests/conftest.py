from pathlib import Path

import pytest
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from alembic import command
from app.auth import models as _auth_models  # noqa: F401
from app.catalog import models as _catalog_models  # noqa: F401
from app.config import get_settings
from app.db import Base, get_db
from app.hours import models as _hours_models  # noqa: F401
from app.main import create_app

KEEP_TABLES = {"allergens"}


@pytest.fixture(scope="session")
def engine():
    url = get_settings().test_database_url
    cfg = Config(str(Path(__file__).resolve().parent.parent / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
    command.upgrade(cfg, "head")
    eng = create_engine(url, pool_pre_ping=True)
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


@pytest.fixture(autouse=True)
def media_dir(tmp_path, monkeypatch):
    """Every test writes media to a temporary directory, never to /data/media."""
    d = tmp_path / "media"
    monkeypatch.setenv("MEDIA_DIR", str(d))
    get_settings.cache_clear()
    yield d
    get_settings.cache_clear()


@pytest.fixture
def client(db):
    app = create_app()
    app.dependency_overrides[get_db] = lambda: db
    with TestClient(app) as c:
        yield c
