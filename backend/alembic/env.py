from alembic import context

from app.database import make_engine

engine = make_engine()
with engine.begin() as connection:
    context.configure(connection=connection)
    context.run_migrations()
engine.dispose()
