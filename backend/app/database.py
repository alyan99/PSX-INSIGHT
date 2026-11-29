import os
from pathlib import Path
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL, create_engine


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[1]
        / (".env.private" if os.getenv("DATA_MODE") == "private" else ".env")
    )
    postgres_password: SecretStr
    postgres_port: int = 55432
    data_mode: Literal["demo", "private"] = "demo"
    postgres_db: str = "insights"
    postgres_user: str = "insights"
    pypsx_api_key_id: SecretStr | None = None
    pypsx_api_secret_key: SecretStr | None = None


def make_engine():
    settings = Settings()
    url = URL.create(
        "postgresql+psycopg",
        username=settings.postgres_user,
        password=settings.postgres_password.get_secret_value(),
        host="127.0.0.1",
        port=settings.postgres_port,
        database=settings.postgres_db,
    )
    return create_engine(
        url,
        connect_args={
            "connect_timeout": 3,
            "options": "-c statement_timeout=3000 -c timezone=UTC",
        },
        pool_timeout=3,
    )
