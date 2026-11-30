"""Prepare the synthetic database before a public API deployment."""
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect

from app.database import Settings, make_engine
from app.ingest import seed
from app.inventory import require_mode


def prepare():
    if Settings().data_mode != "demo":
        raise ValueError("Public deployments require demo mode")
    engine = make_engine()
    with engine.begin() as conn:
        if inspect(conn).has_table("database_identity"):
            require_mode(conn)
        config = Config("alembic.ini")
        config.attributes["connection"] = conn
        command.upgrade(config, "head")
        require_mode(conn)
    seed(engine)
    engine.dispose()


if __name__ == "__main__":
    prepare()
