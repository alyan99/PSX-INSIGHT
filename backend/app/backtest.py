"""Reproducible weekly simulation on the synthetic weekday market."""

import json
from decimal import Decimal

from sqlalchemy import text

from app.affordability import Screen, affordable, purchase
from app.database import make_engine
from app.ingest import END, START
from app.inventory import SOURCE, require_mode
from app.modeling import dataset, digest, session_after


def simulate(conn):
    if require_mode(conn) != "demo":
        raise ValueError("Private simulation awaits historical point-in-time membership.")
    history = dataset(conn, 5)
    prices = {
        (r.symbol, r.day): r
        for r in conn.execute(
            text("""
        SELECT b.symbol,b.day,b.o,b.c,b.volume FROM daily_bar b
        WHERE b.source=:src AND b.day BETWEEN :start AND :end
        AND NOT EXISTS (SELECT 1 FROM rejected_bar r JOIN import_run i ON i.id=r.run_id WHERE r.symbol=b.symbol
        AND coalesce(i.finished_at,i.started_at) <= ((b.day + time '23:59') AT TIME ZONE 'Asia/Karachi')
        AND r.day=b.day AND r.reason='conflicting_observation')
        """),
            dict(src=SOURCE, start=START, end=END),
        )
    }
    decisions = []
    day = session_after(START, 5)
    while session_after(day, 5) <= END:
        signals = [r for r in history if r["day"] == day]
        ranked = sorted(signals, key=lambda r: (-r["x"][1], r["symbol"]))
        exit_day = session_after(day, 5)
        decisions.append((day, session_after(day, 1), exit_day, [r["symbol"] for r in ranked]))
        day = exit_day
    return execute(prices, decisions, "demo")


def execute(prices, decisions, mode):
    cash = Decimal("10000")
    peak = cash
    drawdown = Decimal(0)
    periods = []
    for day, entry, exit_day, ranked in decisions:
        selected = ranked[0] if ranked else None
        record = dict(decision=day, entry=entry, exit=exit_day, symbol=selected)
        first, last = prices.get((selected, entry)), prices.get((selected, exit_day))
        # Compare forecasts with subsequent outcomes only after the ranking is fixed.
        outcomes = {}
        for symbol in ranked:
            start_bar = prices.get((symbol, entry))
            end_bar = prices.get((symbol, exit_day))
            if start_bar and end_bar and start_bar.volume > 0 and end_bar.volume > 0:
                outcomes[symbol] = end_bar.c / start_bar.o - 1
        record["rank_sample"] = len(outcomes)
        record["selected_realized_rank"] = (
            1 + sum(value > outcomes[selected] for value in outcomes.values())
            if selected in outcomes
            else None
        )
        if first is None or first.volume <= 0:
            record["status"] = "No executable entry"
        else:
            order = Screen(budget=cash, minimum_shares=1, timeframe="1 week")
            sized = affordable(first.o, order)
            if not sized:
                record["status"] = "Insufficient cash"
            else:
                # Prior session volume establishes the order cap before the opening fill.
                prior = prices.get((selected, day))
                qty = min(sized["max_shares"], prior.volume // 100 if prior else 0)
                if qty == 0:
                    record["status"] = "Insufficient prior liquidity"
                elif last is None or min(first.volume, last.volume) < qty:
                    record["status"] = "Execution unavailable; subsequent equity unknown"
                    periods.append(record)
                    break
                else:
                    buy = purchase(first.o, qty, order.fees)
                    sale = purchase(last.c, qty, order.fees)
                    sale_fees = sale["total"] - sale["gross"]
                    cash += sale["gross"] - sale_fees - buy["total"]
                    peak = max(peak, cash)
                    drawdown = max(drawdown, 1 - cash / peak)
                    record.update(status="Closed", shares=qty, equity=cash)
        periods.append(record)
    complete = all(not p["status"].startswith("Execution unavailable") for p in periods)
    report = dict(
        mode=mode,
        strategy="weekly-momentum-v1",
        initial_cash=10000,
        periods=periods,
        final_cash=cash if complete else None,
        net_return=cash / 10000 - 1 if complete else None,
        max_period_end_drawdown=drawdown,
        cash_benchmark_return=0,
        news_contribution=None,
    )
    return dict(report, fingerprint=digest(report))


if __name__ == "__main__":
    with make_engine().connect().execution_options(isolation_level="REPEATABLE READ") as conn:
        print(json.dumps(simulate(conn), default=str, indent=2))
