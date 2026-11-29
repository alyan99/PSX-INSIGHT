"""Metadata-only news revisions, reserved for permitted feeds."""

from alembic import op

revision = "0004_news"
down_revision = "0003_evidence"


def upgrade():
    op.execute("""CREATE TABLE news_revision (
        publisher text NOT NULL,item_id text NOT NULL,revision int NOT NULL CHECK(revision>0),
        story_id text NOT NULL, title text NOT NULL, url text NOT NULL, published_at timestamptz NOT NULL,
        updated_at timestamptz NOT NULL,ingested_at timestamptz NOT NULL,
        scope text NOT NULL CHECK(scope IN ('company','sector','macro')),
        verified boolean NOT NULL,symbol text REFERENCES company,link_evidence text,
        PRIMARY KEY(publisher,item_id,revision),CHECK(updated_at>=published_at AND ingested_at>=updated_at),
        CHECK(symbol IS NULL OR (scope='company' AND link_evidence IS NOT NULL)))""")


def downgrade():
    op.execute("DROP TABLE news_revision")
