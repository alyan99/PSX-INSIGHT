"""Dated evidence for the optional Shariah screen."""

from alembic import op

revision = "0006_classifications"
down_revision = "0005_models"


def upgrade():
    op.execute("""CREATE TABLE shariah_evidence (
      symbol text NOT NULL REFERENCES company, classification text NOT NULL
      CHECK (classification IN ('compliant','noncompliant','unknown')),
      published_at timestamptz NOT NULL, valid_from date NOT NULL, valid_through date NOT NULL,
      source text NOT NULL, reference text NOT NULL, review_period text NOT NULL,
      verified_at timestamptz NOT NULL, PRIMARY KEY(symbol,source,reference,published_at),
      CHECK(valid_through>=valid_from))""")


def downgrade():
    op.execute("DROP TABLE shariah_evidence")
