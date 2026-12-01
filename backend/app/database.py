import os
from pathlib import Path
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL, create_engine, event
from sqlalchemy.engine import make_url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[1]
        / (".env.private" if os.getenv("DATA_MODE") == "private" else ".env")
    )
    postgres_password: SecretStr
    postgres_host: str = "127.0.0.1"
    postgres_sslmode: Literal["require", "verify-ca", "verify-full"] | None = None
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
        host=settings.postgres_host,
        port=settings.postgres_port,
        database=settings.postgres_db,
    )
    if connection_uri := os.getenv("PSX_DATABASE_URL"):
        url = make_url(connection_uri.strip()).set(drivername="postgresql+psycopg")
    host = url.host or ""
    neon_pool = host.endswith(".neon.tech") and host.split(".")[0].endswith("-pooler")
    engine = create_engine(
        url,
        connect_args={
            **({"sslmode": settings.postgres_sslmode} if settings.postgres_sslmode else {}),
            "connect_timeout": 3,
            **({} if neon_pool else {"options": "-c statement_timeout=3000 -c timezone=UTC"}),
        },
        pool_timeout=3,
    )
    if neon_pool:
        @event.listens_for(engine, "begin")
        def configure_transaction(connection):
            connection.exec_driver_sql("SET LOCAL statement_timeout = '3s'")
            connection.exec_driver_sql("SET LOCAL TIME ZONE 'UTC'")
    return engine
