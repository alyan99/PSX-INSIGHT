from datetime import date, datetime, timezone
from decimal import Decimal
from types import SimpleNamespace

from app.performance import outcome


def test_forecast_maturity_and_late_issuance():
    decision = datetime(2026, 3, 2, 12, tzinfo=timezone.utc)
    row = SimpleNamespace(
        decision_at=decision,
        issued_at=decision,
        target_day=date(2026, 3, 9),
        conflict=False,
        start_close=Decimal("20"),
        end_close=Decimal("21"),
    )
    assert outcome(row, date(2026, 3, 9)) == ("Pending", None)
    assert outcome(row, date(2026, 3, 10)) == ("Matured", 0.05)
    row.conflict = True
    assert outcome(row, date(2026, 3, 10))[1] is None
    row.conflict = False
    row.end_close = None
    assert outcome(row, date(2026, 3, 10))[1] is None
    row.issued_at = datetime(2026, 3, 12, tzinfo=timezone.utc)
    assert outcome(row, date(2026, 3, 15))[0] == "Unevaluable: issued after decision"


def test_archive_selection_uses_only_decision_roster_and_trailing_window():
    from app.archive_backtest import rank_members

    prices = {
        (s, d): SimpleNamespace(volume=10, c=100 + slope * d)
        for s, slope in (("EXITED", 2), ("RETAINED", 1), ("FUTURE_MEMBER", 20))
        for d in range(7)
    }
    roster = ["EXITED", "RETAINED"]
    assert rank_members(prices, roster, range(6)) == roster
    prices["RETAINED", 6].c = 10000
    assert rank_members(prices, roster, range(6)) == roster
    del prices["EXITED", 2]
    assert rank_members(prices, roster, range(6)) == ["RETAINED"]
