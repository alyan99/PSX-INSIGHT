"""Produce an explicitly retrospective report using dated private archive rosters."""

import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

import pypsx
from sqlalchemy import text

from app.backtest import execute
from app.modeling import digest
from app.private_prices import SOURCE
from app.private_year import private_engine

REPORT = Path(__file__).resolve().parents[2] / ".local" / "private-weekly-report.json"


def rank_members(prices, roster, lookback):
    returns = {}
    for symbol in roster:
        bars = [prices.get((symbol, d)) for d in lookback]
        if all(b and b.volume > 0 for b in bars):
            returns[symbol] = bars[-1].c / bars[0].c - 1
    return sorted(returns, key=lambda s: (-returns[s], s))


def build(conn):
    rows = conn.execute(
        text("""SELECT b.symbol,b.day,b.o,b.c,b.volume FROM daily_bar b
        WHERE source=:src AND NOT EXISTS (SELECT 1 FROM rejected_bar r
        WHERE r.symbol=b.symbol AND r.day=b.day AND r.reason='conflicting_observation')"""),
        dict(src=SOURCE),
    )
    prices = {(r.symbol, r.day): r for r in rows}
    days = sorted({d for _, d in prices})
    decisions = []
    for i in range(5, len(days) - 5, 5):
        day = days[i]
        roster = conn.scalars(
            text("""SELECT m.symbol FROM membership m JOIN membership_snapshot s
            ON m.snapshot=s.id WHERE s.valid_from=:day AND s.valid_through=:day AND s.verified
            AND s.source=:src AND s.index_code='KSE-100'"""),
            dict(day=day, src=SOURCE),
        ).all()
        if len(set(roster)) != 100 or len(roster) != 100:
            raise ValueError(f"Missing unique roster for {day}")
        ranked = rank_members(prices, roster, days[i - 5 : i + 1])
        decisions.append((day, days[i + 1], days[i + 5], ranked))
    if not decisions:
        raise ValueError("No complete decision periods")
    report = execute(prices, decisions, "private")
    first, last = report["periods"][0]["entry"], report["periods"][-1]["exit"]
    idx = pypsx.get_index_history("KSE100", start=str(first), end=str(last))
    points = {str(r.date)[:10]: r for r in idx.itertuples() if str(r.index) == "KSE100"}
    report["index_return"] = float(points[str(last)].close) / float(points[str(first)].open) - 1
    report["basis"] = (
        "Retrospective archive; original publication times unavailable. Unadjusted prices exclude dividends and may reflect splits."
    )
    report.pop("fingerprint")
    report["fingerprint"] = digest(report)
    return report


if __name__ == "__main__":
    with (
        private_engine().connect().execution_options(isolation_level="REPEATABLE READ") as conn
    ):
        result = build(conn)
    REPORT.parent.mkdir(exist_ok=True)
    with NamedTemporaryFile(mode="w", dir=REPORT.parent, delete=False, encoding="utf-8") as f:
        json.dump(result, f, default=str, allow_nan=False)
    os.replace(f.name, REPORT)
    print("Private retrospective periods:", len(result["periods"]))
