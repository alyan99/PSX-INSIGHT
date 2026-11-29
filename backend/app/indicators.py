"""Historical descriptors for contiguous, validated daily closing observations."""

from math import sqrt
from statistics import fmean, stdev

WINDOW = {"1 week": 5, "1 month": 21, "3 months": 63, "6 months": 126, "1 year": 252}


def ema_series(values, period):
    ema = fmean(values[:period])
    result = [ema]
    for value in values[period:]:
        ema += 2 / (period + 1) * (value - ema)
        result.append(ema)
    return result


def rsi14(closes):
    changes = [b - a for a, b in zip(closes, closes[1:])]
    gains = [max(x, 0) for x in changes]
    losses = [max(-x, 0) for x in changes]
    gain, loss = fmean(gains[:14]), fmean(losses[:14])
    for g, lost in zip(gains[14:], losses[14:]):
        gain, loss = (13 * gain + g) / 14, (13 * loss + lost) / 14
    return 100 * gain / (gain + loss) if gain + loss else 50.0


def risk_band(volatility, drawdown, turnover):
    if volatility >= 0.40 or drawdown >= 0.25 or turnover < 250000:
        return "High"
    if volatility >= 0.20 or drawdown >= 0.10 or turnover < 1000000:
        return "Medium"
    return "Low"


def analyze(closes, volumes, horizon):
    n = WINDOW[horizon]
    if len(closes) < max(34, n + 1) or len(closes) != len(volumes):
        return None
    recent = closes[-n - 1 :]
    returns = [b / a - 1 for a, b in zip(recent, recent[1:])]
    volatility = stdev(returns) * sqrt(252)
    peak = recent[0]
    drawdown = 0.0
    for price in recent:
        peak = max(peak, price)
        drawdown = max(drawdown, 1 - price / peak)
    turnover = fmean(p * v for p, v in zip(recent[1:], volumes[-n:]))
    # Align 12-day and 26-day SMA-seeded EMA series at the first slow EMA.
    macd = [
        fast - slow for fast, slow in zip(ema_series(closes, 12)[14:], ema_series(closes, 26))
    ]
    signal = ema_series(macd, 9)[-1]
    prior_volume = fmean(volumes[-n - 1 : -1])
    return dict(
        sessions=n,
        observations=len(closes),
        sma=fmean(recent[1:]),
        ema=ema_series(closes, n)[-1],
        rsi14=rsi14(closes),
        macd=macd[-1],
        macd_signal=signal,
        macd_histogram=macd[-1] - signal,
        momentum=recent[-1] - recent[0],
        historical_return=recent[-1] / recent[0] - 1,
        roc_pct=100 * (recent[-1] / recent[0] - 1),
        annual_volatility=volatility,
        downside_volatility=sqrt(252 * fmean(min(0, r) ** 2 for r in returns)),
        max_drawdown=drawdown,
        average_daily_turnover=turnover,
        volume_change=volumes[-1] / prior_volume - 1 if prior_volume else None,
        risk=risk_band(volatility, drawdown, turnover),
    )
