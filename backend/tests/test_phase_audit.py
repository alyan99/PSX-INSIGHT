import os
from datetime import date

import pytest
from sqlalchemy import text

from app import private_prices
from app.affordability import Screen
from app.database import make_engine
from app.ingest import reason
from app.screening import candidates

D = date(2026, 3, 27)
db = pytest.mark.skipif(
    os.getenv("PSX_TEST_POSTGRES") != "1", reason="requires migrated PostgreSQL"
)


def record(**changes):
    return private_prices.normalize(
        dict(
            dict(
                symbol="OGDC",
                datetime=str(D),
                open="10",
                high="12",
                low="9",
                close="11.50",
                volume=10,
            ),
            **changes,
        )
    )


@pytest.mark.parametrize(
    "change",
    [
        {"volume": "2.5"},
        {"symbol": "DEMO001"},
        {"currency": "USD"},
        {"datetime": "2026-03-27T10:30:00"},
        {"open": None},
        {"volume": True},
    ],
)
def test_sdk_normalization_quarantines_invalid_rows(change):
    assert reason(record(**change), D, ("OGDC",), private_prices.SOURCE)


@db
def test_private_import_uses_mode_rights_overlap_and_quarantine(monkeypatch):
    engine = make_engine()
    with pytest.raises(ValueError, match="retention"):
        private_prices.import_daily(engine, "OGDC", D, D, storage_approved=False)
    with pytest.raises(ValueError, match="private database"):
        private_prices.import_daily(engine, "OGDC", D, D, storage_approved=True)
    # PostgreSQL session-local shadows. No provider test rows enter either persistent database.
    with engine.begin() as c:
        for t in ("database_identity", "import_run", "company", "daily_bar", "rejected_bar"):
            c.execute(text(f"CREATE TEMP TABLE {t} (LIKE public.{t} INCLUDING ALL)"))
        c.execute(text("INSERT INTO database_identity VALUES(true,'private')"))
    monkeypatch.setenv("DATA_MODE", "private")

    def run(rows, start=D):
        def download(symbol, since, until):
            assert since == (D if start else date(2026, 3, 23)) and until == D
            return rows

        monkeypatch.setattr(private_prices, "download", download)
        return private_prices.import_daily(engine, "OGDC", start, D, storage_approved=True)

    assert run([record()])["inserted"] == 1
    assert run([record()], None)["duplicates"] == 1
    assert run([record(close="11"), record(volume="2.5")])["rejected"] == 2
    with pytest.raises(ValueError, match="No observations"):
        run([])
    with engine.connect() as c:
        assert c.scalar(text("SELECT c FROM daily_bar")) == 11.5
        assert c.scalar(text("SELECT count(*) FROM rejected_bar")) == 2
        assert (
            c.scalar(text("SELECT outcome FROM import_run ORDER BY id DESC LIMIT 1"))
            == "failed"
        )
    engine.dispose()


@db
def test_classifications_must_be_current_unambiguous_and_known():
    params = Screen(budget=1000, minimum_shares=1, timeframe="1 month", shariah_only=True)
    with make_engine().connect() as c:
        for symbol, status, verified, until in [
            ("DEMO001", "compliant", "2026-02-01", "2026-03-31"),
            ("DEMO002", "compliant", "2026-04-01", "2026-05-31"),
            ("DEMO003", "compliant", "2026-02-01", "2026-03-01"),
            ("DEMO004", "compliant", "2026-02-01", "2026-03-31"),
            ("DEMO004", "noncompliant", "2026-02-01", "2026-03-31"),
        ]:
            c.execute(
                text("""INSERT INTO shariah_evidence VALUES (:s,:kind,'2026-01-31',
                '2026-02-01',:until,'test',:kind,'quarter',:verified)"""),
                dict(s=symbol, kind=status, until=until, verified=verified),
            )
        assert [r["symbol"] for r in candidates(c, params)["candidates"]] == ["DEMO001"]


@db
def test_migrate_from_empty_schema():
    from datetime import UTC, datetime
    from uuid import uuid4

    from alembic import command
    from alembic.config import Config

    from app.ingest import bootstrap
    from app.inventory import members

    with make_engine().connect() as conn:
        schema = "audit_" + uuid4().hex
        conn.execute(text(f"CREATE SCHEMA {schema}"))
        conn.execute(text(f"SET LOCAL search_path TO {schema}"))
        cfg = Config("alembic.ini")
        cfg.attributes["connection"] = conn
        command.upgrade(cfg, "head")
        assert (
            conn.scalar(text("SELECT version_num FROM alembic_version"))
            == "0006_classifications"
        )
        bootstrap(conn)
        assert len(members(conn, datetime(2026, 2, 1, tzinfo=UTC))["symbols"]) == 100
        # DDL and fixture rows roll back together when the connection closes.
