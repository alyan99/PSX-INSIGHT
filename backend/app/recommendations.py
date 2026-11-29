"""Read-only ranked alternatives and historical round-trip scenarios."""

from collections import defaultdict
from math import ceil

from app.affordability import money, purchase
from app.indicators import WINDOW

METHOD = "historical-deciles-v1"


def scenarios(history, sessions, quantity, acquisition, fees):
    closes = [point["close"] for point in history]
    returns = sorted(end / start - 1 for start, end in zip(closes, closes[sessions:]))
    result = dict(method=METHOD, windows=len(returns), cases=[])
    if len(returns) < 5:
        return result
    for label, percentile in (("Downside", 10), ("Base", 50), ("Upside", 90)):
        change = returns[ceil(len(returns) * percentile / 100) - 1]
        exit_price = money(closes[-1] * (1 + change))
        sell = purchase(exit_price, quantity, fees)
        exit_fees = sell["brokerage"] + sell["fixed"] + sell["other"]
        net_proceeds = sell["gross"] - exit_fees
        pnl = money(net_proceeds - acquisition)
        result["cases"].append(
            dict(
                label=label,
                historical_return=change,
                exit_price=exit_price,
                exit_fees=exit_fees,
                net_proceeds=net_proceeds,
                profit_loss=pnl,
                net_return=pnl / acquisition,
            )
        )
    return result


def alternatives(screen, inputs, histories):
    ranked = screen["candidates"][:5]
    sectors = defaultdict(list)
    for rank, candidate in enumerate(ranked, 1):
        symbol = candidate["symbol"]
        history = histories[symbol]
        if candidate["sector"]:
            sectors[candidate["sector"]].append(symbol)
        candidate.update(
            rank=rank,
            history=history,
            source=screen.get("price_source", "fictional-v1"),
            minimum_shares=inputs.minimum_shares,
            scenarios=scenarios(
                history,
                WINDOW[inputs.timeframe],
                candidate["max_shares"],
                candidate["maximum_order"]["total"],
                inputs.fees,
            ),
        )
    return dict(
        screen,
        candidates=ranked,
        eligible_count=len(screen["candidates"]),
        shared_sectors=[
            dict(sector=sector, symbols=symbols)
            for sector, symbols in sectors.items()
            if len(symbols) > 1
        ],
        unknown_sectors=[c["symbol"] for c in ranked if not c["sector"]],
    )
