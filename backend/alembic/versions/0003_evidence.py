"""Publication-aware company evidence. Fictional examples exist only in demo databases."""

from alembic import op

revision = "0003_evidence"
down_revision = "0002_inventory"


def upgrade():
    op.execute("""CREATE TABLE fundamental (
        symbol text REFERENCES company, metric text NOT NULL, period_end date NOT NULL,
        published_at timestamptz NOT NULL, revision int NOT NULL CHECK(revision>0),
        source text NOT NULL, currency text NOT NULL, unit text NOT NULL, value numeric NOT NULL,
        PRIMARY KEY(symbol,metric,period_end,source,revision))""")
    op.execute("""CREATE TABLE sector_evidence (
        symbol text REFERENCES company, sector text NOT NULL, source text NOT NULL,
        published_at timestamptz NOT NULL, valid_from date NOT NULL, valid_through date NOT NULL,
        CHECK(valid_through>=valid_from), PRIMARY KEY(symbol,source,published_at))""")


def downgrade():
    op.execute("DROP TABLE sector_evidence")
    op.execute("DROP TABLE fundamental")
