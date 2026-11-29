"""Timestamped verification decisions and immutable research artifacts."""

from alembic import op

revision = "0005_models"
down_revision = "0004_news"


def upgrade():
    op.execute("""CREATE TABLE membership_decision (
        snapshot text NOT NULL REFERENCES membership_snapshot ON DELETE CASCADE,
        known_at timestamptz NOT NULL, verified boolean NOT NULL, PRIMARY KEY(snapshot,known_at))""")
    # Only the documented original fixture has a simulated verification clock.
    op.execute("""INSERT INTO membership_decision SELECT id,
        CASE WHEN id='v1' AND source='fictional-v1' AND index_code='DEMO-100' THEN published_at
             ELSE greatest(imported_at,coalesce(verified_at,imported_at)) END, verified
        FROM membership_snapshot""")
    op.execute("""CREATE FUNCTION capture_verification() RETURNS trigger LANGUAGE plpgsql AS $$
      DECLARE stamp timestamptz := clock_timestamp();
      BEGIN
        IF TG_OP='INSERT' AND NEW.id='v1' AND NEW.index_code='DEMO-100' AND NEW.source='fictional-v1'
           THEN stamp:=NEW.published_at; END IF;
        INSERT INTO membership_decision VALUES (NEW.id,stamp,NEW.verified);
        RETURN NEW;
      END $$""")
    op.execute("""CREATE TRIGGER capture_verification AFTER INSERT OR UPDATE OF verified ON membership_snapshot
      FOR EACH ROW EXECUTE FUNCTION capture_verification()""")
    op.execute("""CREATE TABLE model_run (
       version text PRIMARY KEY, mode text NOT NULL CHECK(mode='demo'), horizon text NOT NULL,
       as_of date NOT NULL, dataset text NOT NULL, feature_version text NOT NULL,
       artifact jsonb NOT NULL, report jsonb NOT NULL, created_at timestamptz NOT NULL DEFAULT now())""")
    op.execute("""CREATE TABLE prediction (
       version text NOT NULL REFERENCES model_run, symbol text NOT NULL REFERENCES company,
       decision_at timestamptz NOT NULL, target_day date NOT NULL, issued_at timestamptz NOT NULL DEFAULT now(),
       estimated_return double precision NOT NULL, features jsonb NOT NULL,
       PRIMARY KEY(version,symbol,decision_at))""")
    op.execute("""CREATE FUNCTION reject_model_write() RETURNS trigger LANGUAGE plpgsql AS $$
      BEGIN RAISE EXCEPTION 'Research records are append-only'; END $$""")
    for table in ("model_run", "prediction", "membership_decision"):
        op.execute(f"""CREATE TRIGGER preserve_records BEFORE UPDATE OR DELETE OR TRUNCATE ON {table}
            FOR EACH STATEMENT EXECUTE FUNCTION reject_model_write()""")


def downgrade():
    op.execute("DROP TABLE prediction,model_run,membership_decision")
    op.execute("DROP TRIGGER capture_verification ON membership_snapshot")
    op.execute("DROP FUNCTION capture_verification(),reject_model_write()")
