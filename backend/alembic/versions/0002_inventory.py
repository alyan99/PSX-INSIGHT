"""Persist environment identity, dated evidence, daily bars and import diagnostics."""

from alembic import op
from sqlalchemy import text

from app.database import Settings

revision = "0002_inventory"
down_revision = "0001_foundation"


def upgrade():
    op.execute("""CREATE TABLE database_identity (
        singleton boolean PRIMARY KEY CHECK(singleton), mode text NOT NULL CHECK(mode IN ('demo','private')))""")
    op.get_bind().execute(
        text("INSERT INTO database_identity VALUES (true,:mode)"),
        {"mode": Settings().data_mode},
    )
    op.execute("""CREATE TABLE company (
        symbol text PRIMARY KEY, name text NOT NULL, sector text, source text NOT NULL)""")
    op.execute("""CREATE TABLE membership_snapshot (
        id text PRIMARY KEY, index_code text NOT NULL, published_at timestamptz NOT NULL,
        valid_from date NOT NULL, valid_through date NOT NULL CHECK(valid_through >= valid_from),
        source text NOT NULL, reference text NOT NULL, verified boolean NOT NULL,
        imported_at timestamptz NOT NULL DEFAULT now(), verified_at timestamptz)""")
    op.execute("""CREATE TABLE membership (
        snapshot text REFERENCES membership_snapshot, symbol text REFERENCES company,
        PRIMARY KEY(snapshot,symbol))""")
    op.execute("""CREATE TABLE import_run (
        id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, source text NOT NULL,
        started_at timestamptz NOT NULL DEFAULT clock_timestamp(), finished_at timestamptz,
        outcome text NOT NULL, inserted int DEFAULT 0, duplicates int DEFAULT 0, rejected int DEFAULT 0)""")
    op.execute("""CREATE TABLE daily_bar (
        symbol text REFERENCES company, day date NOT NULL, o numeric NOT NULL, h numeric NOT NULL,
        l numeric NOT NULL, c numeric NOT NULL, volume bigint NOT NULL CHECK(volume>=0),
        source text NOT NULL, currency text NOT NULL CHECK(currency='PKR'), run_id bigint REFERENCES import_run,
        PRIMARY KEY(symbol,day), CHECK(l>0 AND l<=least(o,c) AND h>=greatest(o,c)))""")
    op.execute("""CREATE TABLE rejected_bar (
        run_id bigint NOT NULL REFERENCES import_run, symbol text, day date, reason text NOT NULL)""")


def downgrade():
    for table in (
        "rejected_bar",
        "daily_bar",
        "import_run",
        "membership",
        "membership_snapshot",
        "company",
        "database_identity",
    ):
        op.execute(f"DROP TABLE {table}")
