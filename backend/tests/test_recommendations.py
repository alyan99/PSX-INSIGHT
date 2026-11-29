import os
from decimal import Decimal as D

import pytest
from fastapi.testclient import TestClient

from app.affordability import Fees
from app.main import app
from app.recommendations import scenarios


def test_flat_prices_lose_both_order_charges():
    fees = Fees(brokerage_pct=1, minimum_brokerage=2, fixed_charge=3, other_pct="0.5")
    history = [{"close": D("10")}] * 7
    result = scenarios(history, 1, 10, D("105.50"), fees)
    for case in result["cases"]:
        assert case["exit_fees"] == D("5.50")
        assert case["net_proceeds"] == D("94.50")
        assert case["profit_loss"] == D("-11.00")


def test_quantiles_use_horizon_and_minimum_sample():
    fees = Fees(brokerage_pct=0, minimum_brokerage=0)
    history = [{"close": D(n)} for n in (100, 90, 99, 99, 99, 99)]
    result = scenarios(history, 1, 1, D(99), fees)
    assert [s["exit_price"] for s in result["cases"]] == [D("89.10"), D(99), D("108.90")]
    assert not scenarios(history, 2, 1, D(99), fees)["cases"]


@pytest.mark.skipif(
    os.getenv("PSX_TEST_POSTGRES") != "1", reason="requires seeded demo PostgreSQL"
)
def test_recommendations_preserve_order_and_full_budget():
    with TestClient(app) as client:
        query = dict(budget="1000", minimum_shares=6, timeframe="1 month")
        all_rows = client.post("/api/candidates", json=query).json()["candidates"]
        reply = client.post("/api/recommendations", json=query).json()
        top = reply["candidates"]
        assert reply["eligible_count"] == len(all_rows) == 100
        assert [r["symbol"] for r in top] == [r["symbol"] for r in all_rows[:5]]
        assert reply["unknown_sectors"] == ["DEMO005"]
        assert reply["shared_sectors"] == [
            dict(sector="Utilities", symbols=["DEMO001", "DEMO004"])
        ]
        for rank, r in enumerate(top, 1):
            assert r["rank"] == rank
            assert D(r["remaining"]) + D(r["maximum_order"]["total"]) == 1000
            assert len(r["history"]) == 60 and r["history"][-1]["day"] == r["day"]
            assert r["scenarios"]["windows"] == 39
            assert len(r["scenarios"]["cases"]) == 3
        for budget, count in (("141.85", 0), ("141.86", 1)):
            result = client.post(
                "/api/recommendations", json={**query, "budget": budget}
            ).json()
            assert len(result["candidates"]) == count and not result["shared_sectors"]
