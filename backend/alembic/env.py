from alembic import context

from app.database import make_engine


def run(connection):
    context.configure(connection=connection)
    context.run_migrations()


provided = context.config.attributes.get("connection")
if provided is None:
    engine = make_engine()
    try:
        with engine.begin() as connection:
            run(connection)
    finally:
        engine.dispose()
else:
    run(provided)
