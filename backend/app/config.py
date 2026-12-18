from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=None, extra="ignore")

    database_url: str = "postgresql+psycopg://boulangerie:boulangerie@db:5432/boulangerie"
    test_database_url: str = (
        "postgresql+psycopg://boulangerie:boulangerie@db:5432/boulangerie_test"
    )
    admin_email: str = "boulanger@aupaindedunkerque.example"
    admin_password: str = ""
    session_days: int = 7
    media_dir: str = "/data/media"
    cookie_secure: bool = False


@lru_cache
def get_settings() -> Settings:
    return Settings()
