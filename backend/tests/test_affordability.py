import os
from decimal import Decimal as D

import pytest
from pydantic import ValidationError
from sqlalchemy import text

from app.affordability import Screen, affordable, purchase
from app.database import make_engine
from app.screening import candidates


def inputs(**changes):
    return Screen(**({"budget": "1000", "minimum_shares": 6, "timeframe": "1 week"} | changes))


def test_fee_inclusive_boundary_and_breakdown():
    fees = dict(
        brokerage_pct="0.125", minimum_brokerage="1", fixed_charge="3.25", other_pct="0.1"
    )
    # Gross 1004, brokerage 1.255 rounds half-up, other charge 1.004.
    exact = inputs(budget="1009.51", minimum_shares=4, fees=fees)
    result = affordable(D("251"), exact)
    assert result["maximum_order"] == dict(
        gross=D("1004"), brokerage=D("1.26"), fixed=D("3.25"), other=D("1"), total=D("1009.51")
    )
    assert result["max_shares"] == 4 and result["remaining"] == 0
    assert affordable(D("251"), inputs(budget="1009.50", minimum_shares=4, fees=fees)) is None


def test_minimum_brokerage_and_maximum():
    result = affordable(D("120"), inputs())
    assert result["minimum_cost"] == 725
    assert result["max_shares"] == 8 and result["remaining"] == 35
    assert affordable(D("200"), inputs()) is None


@pytest.mark.parametrize("budget", ["4.99", "5.01", "8.43", "20", "100.17"])
def test_binary_search_agrees_with_exhaustive_costs(budget):
    params = inputs(budget=budget, minimum_shares=1)
    price = D("0.384")
    expected = max(
        (n for n in range(1, 300) if purchase(price, n, params.fees)["total"] <= params.budget),
        default=0,
    )
    result = affordable(price, params)
    assert (result["max_shares"] if result else 0) == expected


@pytest.mark.parametrize(
    "change",
    [
        {"budget": "NaN"},
        {"budget": 0},
        {"budget": "1.234"},
        {"budget": "1e10"},
        {"minimum_shares": 1.5},
        {"minimum_shares": True},
        {"minimum_shares": -1},
        {"budget": "abc"},
        {"timeframe": "2 days"},
        {"fees": {"fixed_charge": -1}},
        {"fees": {"brokerage_pct": 11}},
        {"fees": {"other_pct": "0.00001"}},
        {"risk": "unknown"},
        {"shariah_only": "yes"},
    ],
)
def test_invalid_input(change):
    with pytest.raises(ValidationError):
        inputs(**change)


@pytest.mark.skipif(os.getenv("PSX_TEST_POSTGRES") != "1", reason="requires seeded demo DB")
def test_membership_and_price_gates():
    with make_engine().connect() as conn:
        params = inputs(budget=1000)
        results = candidates(conn, params)["candidates"]
        assert len(results) == 100 and "DEMOOUT" not in {r["symbol"] for r in results}
        assert all(r["minimum_cost"] <= 1000 and r["remaining"] >= 0 for r in results)
        low = candidates(conn, inputs(risk="Low"))["candidates"]
        assert low and all(c["signals"]["risk"] == "Low" for c in low)
        assert not candidates(conn, inputs(shariah_only=True))["candidates"]
        conn.execute(
            text("UPDATE daily_bar SET volume=0 WHERE day='2026-03-27' AND symbol='DEMO001'")
        )
        assert len(candidates(conn, params)["candidates"]) == 99
        conn.execute(text("INSERT INTO membership_decision VALUES ('v1','2026-03-01',false)"))
        assert not candidates(conn, params)["candidates"]
