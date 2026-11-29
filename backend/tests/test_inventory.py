import os
from datetime import UTC, datetime
from decimal import Decimal

import pytest
from sqlalchemy import text

from app.database import make_engine
from app.ingest import START, bootstrap, fixture, ingest, reason
from app.inventory import members, require_mode


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("l", Decimal("500")),
        ("h", Decimal("NaN")),
        ("o", None),
        ("volume", 2.5),
        ("volume", -1),
        ("symbol", "OGDC"),
        ("currency", "USD"),
        ("frequency", "1h"),
        ("day", datetime(2099, 1, 1).date()),
        ("source", "other"),
    ],
)
def test_invalid_bars(field, value):
    row = next(fixture(START, START))
    row[field] = value
    assert reason(row, START)


@pytest.mark.skipif(
    os.getenv("PSX_TEST_POSTGRES") != "1", reason="requires migrated demo PostgreSQL"
)
def test_evidence_and_quarantine(monkeypatch):
    with make_engine().connect() as conn:
        assert require_mode(conn) == "demo"
        bootstrap(conn)
        at = datetime(2026, 2, 1, tzinfo=UTC)
        result = members(conn, at)
        assert len(result["symbols"]) == 100 and "DEMOOUT" not in result["symbols"]
        savepoint = conn.begin_nested()
        conn.execute(
            text("""INSERT INTO membership_snapshot
            SELECT 'ambiguous', index_code, published_at, valid_from, valid_through,
                   source, reference, true, imported_at, verified_at
            FROM membership_snapshot WHERE id='v1'""")
        )
        conn.execute(
            text("INSERT INTO membership_decision VALUES ('ambiguous','2026-01-10',true)")
        )
        assert members(conn, at)["symbols"] == []
        savepoint.rollback()
        for month in (1, 4):
            assert members(conn, at.replace(month=month))["symbols"] == []
        conn.execute(
            text("UPDATE membership_snapshot SET published_at='2026-02-02' WHERE id='v1'")
        )
        assert members(conn, at)["symbols"] == []
        conn.execute(
            text(
                "UPDATE membership_snapshot SET published_at='2026-01-04',verified=false WHERE id='v1'"
            )
        )
        assert (
            len(members(conn, at)["symbols"]) == 100
        )  # today's revocation cannot rewrite February
        conn.execute(text("INSERT INTO membership_decision VALUES ('v1','2026-01-30',false)"))
        assert members(conn, at)["symbols"] == []
        run = conn.scalar(
            text(
                "INSERT INTO import_run(source,outcome) VALUES ('test','running') RETURNING id"
            )
        )
        row = next(fixture(START, START))
        counts = ingest(
            conn, run, [row, dict(row, volume=0), dict(row, volume=0.5)], START, START
        )
        assert counts == dict(inserted=0, duplicates=0, rejected=3)
        assert (
            conn.scalar(text("SELECT count(*) FROM rejected_bar WHERE run_id=:id"), {"id": run})
            == 3
        )
        monkeypatch.setenv("DATA_MODE", "private")
        with pytest.raises(ValueError, match="mode mismatch"):
            require_mode(conn)
        # Connection closes without commit, including all test-only fixture changes.
