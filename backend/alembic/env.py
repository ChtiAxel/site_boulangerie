from sqlalchemy import create_engine

from alembic import context
from app.auth import models as _auth_models  # noqa: F401
from app.catalog import models as _catalog_models  # noqa: F401
from app.config import get_settings
from app.db import Base
from app.hours import models as _hours_models  # noqa: F401

config = context.config
target_metadata = Base.metadata


def get_url() -> str:
    # Tests/CLI can set sqlalchemy.url; otherwise use Settings.
    return config.get_main_option("sqlalchemy.url") or get_settings().database_url


def run_migrations_offline() -> None:
    context.configure(url=get_url(), target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    engine = create_engine(get_url())
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
