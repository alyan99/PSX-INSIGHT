import os
from datetime import UTC, datetime, timedelta
from math import sqrt

import pytest
from sqlalchemy import text

from app.affordability import Screen
from app.database import make_engine
from app.evidence import company_evidence
from app.indicators import analyze, risk_band
from app.news import news_at, normalize
from app.screening import candidates


def test_linear_prices_have_known_indicators():
    values = list(range(1, 41))
    s = analyze(values, [100] * 40, "1 week")
    assert s["sma"] == pytest.approx(38)
    assert s["ema"] == pytest.approx(38)
    assert s["macd"] == pytest.approx(7)
    assert s["macd_signal"] == pytest.approx(7)
    assert s["macd_histogram"] == pytest.approx(0)
    assert s["rsi14"] == 100
    assert s["momentum"] == 5
    assert s["roc_pct"] == pytest.approx(100 * (40 / 35 - 1))
    assert s["max_drawdown"] == s["volume_change"] == 0
    assert s["average_daily_turnover"] == 3800


def test_drop_and_flat_series():
    prices = [100] * 39 + [80]
    s = analyze(prices, [100] * 39 + [200], "1 week")
    assert s["rsi14"] == 0
    assert s["max_drawdown"] == pytest.approx(0.20)
    assert s["historical_return"] == pytest.approx(-0.20)
    assert s["annual_volatility"] == pytest.approx(sqrt(252 * 0.008))
    assert s["downside_volatility"] == pytest.approx(sqrt(252 * 0.008))
    assert s["volume_change"] == 1
    assert analyze([1] * 34, [1] * 34, "1 month")["rsi14"] == 50
    assert analyze(prices, [1] * 40, "3 months") is None
    assert analyze(prices[:33], [1] * 33, "1 week") is None


@pytest.mark.parametrize(
    "vol,dd,turnover,band",
    [
        (0.19, 0.09, 1000000, "Low"),
        (0.2, 0, 1000000, "Medium"),
        (0, 0.10, 1000000, "Medium"),
        (0, 0, 250000, "Medium"),
        (0, 0, 249999, "High"),
        (0.4, 0, 1e8, "High"),
        (0, 0.25, 1e8, "High"),
    ],
)
def test_thresholds(vol, dd, turnover, band):
    assert risk_band(vol, dd, turnover) == band


def article(at, **changes):
    return dict(
        dict(
            publisher="Test desk",
            item_id="a",
            title="Test metadata",
            url="https://example.org/a?utm_source=x",
            revision=1,
            scope="company",
            issuer_symbols=["DEMO001"],
            verified=True,
            published_at=at,
            updated_at=at,
            ingested_at=at,
        ),
        **changes,
    )


def test_news_entity_and_date_validation():
    at = datetime(2026, 3, 2, tzinfo=UTC)
    for fields in (
        {"scope": "macro"},
        {"scope": "sector"},
        {"issuer_symbols": ["DEMO001", "OTHER"]},
        {"issuer_symbols": ["OTHER"]},
    ):
        assert normalize(article(at, **fields), {"DEMO001"})["symbol"] is None
    with pytest.raises(ValueError):
        normalize(article(at, updated_at=at + timedelta(days=1)), {"DEMO001"})
    with pytest.raises(ValueError):
        normalize(article(at, url="javascript:alert(1)"), {"DEMO001"})


db = pytest.mark.skipif(
    os.getenv("PSX_TEST_POSTGRES") != "1", reason="requires seeded demo PostgreSQL"
)


@db
def test_evidence_and_rank_cutoff():
    def asof(day):
        return datetime.fromisoformat(day + "T12:00:00+00:00")

    with make_engine().connect() as c:
        assert not company_evidence(c, asof("2026-02-01"))[0]
        assert company_evidence(c, asof("2026-02-02"))[0]["DEMO001"][0]["revision"] == 1
        facts, sectors = company_evidence(c, asof("2026-03-27"))
        assert facts["DEMO001"][0]["revision"] == 2
        assert "DEMO005" not in sectors and "DEMO005" not in facts
        p = Screen(budget="10000", timeframe="1 week", minimum_shares=1)
        before = candidates(c, p)
        rows = before["candidates"]
        assert len(rows) == 100
        assert rows == sorted(
            rows, key=lambda r: (-r["signals"]["historical_return"], r["symbol"])
        )
        c.execute(
            text("""INSERT INTO daily_bar SELECT symbol,'2026-03-30',999,999,999,999,volume,
           source,currency,run_id FROM daily_bar WHERE day='2026-03-27'""")
        )
        assert candidates(c, p) == before
        c.execute(text("DELETE FROM daily_bar WHERE symbol='DEMO001' AND day='2026-03-25'"))
        assert "DEMO001" not in [r["symbol"] for r in candidates(c, p)["candidates"]]


@db
def test_news_corrections_syndication_and_ingestion_cutoff():
    at = datetime(2026, 3, 2, tzinfo=UTC)
    later = at + timedelta(days=2)
    with make_engine().connect() as c:
        for item in (
            article(at),
            article(
                at, item_id="syndicated", publisher="Copy", story_id="https://example.org/a"
            ),
            article(
                at,
                revision=2,
                updated_at=at + timedelta(hours=1),
                ingested_at=later,
                verified=False,
            ),
        ):
            row = normalize(item, {"DEMO001"})
            fields = ",".join(row)
            params = ",".join(":" + k for k in row)
            c.execute(text(f"INSERT INTO news_revision ({fields}) VALUES ({params})"), row)
        assert not news_at(c, later)
        assert not news_at(c, at - timedelta(seconds=1), ["Test desk"])
        assert len(news_at(c, at, ["Test desk", "Copy"])["DEMO001"]) == 1
        assert (
            news_at(c, later - timedelta(seconds=1), ["Test desk"])["DEMO001"][0]["revision"]
            == 1
        )
        assert not news_at(c, later, ["Test desk"])
