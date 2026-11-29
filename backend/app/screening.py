from collections import defaultdict
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from fastapi import APIRouter, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.affordability import Screen, affordable
from app.evidence import company_evidence
from app.indicators import WINDOW, analyze
from app.inventory import SOURCE, members, require_mode
from app.news import news_at
from app.recommendations import alternatives

router = APIRouter()


def candidates(conn, inputs, *, demo_day=date(2026, 3, 27), price_histories=None):
    mode = require_mode(conn)
    at = (
        datetime.combine(demo_day, time(23, 59), tzinfo=ZoneInfo("Asia/Karachi"))
        if mode == "demo"
        else datetime.now(UTC)
    )
    day = at.astimezone(ZoneInfo("Asia/Karachi")).date()
    source = SOURCE
    if mode == "private":
        from app.private_prices import SOURCE as private_source

        source = private_source
        # Research the latest stored session with its own roster, using evidence known now.
        latest = conn.scalar(
            text("""SELECT max(valid_from) FROM membership_snapshot
            WHERE index_code='KSE-100' AND source=:source AND valid_from=valid_through
            AND published_at<=:at AND valid_from<=:day"""),
            dict(source=source, at=at, day=day),
        )
        if latest:
            day = latest
    evidence = members(conn, at, session_day=day)
    result = dict(
        mode=mode,
        index=evidence["index"],
        as_of=at,
        session_day=day,
        timeframe=inputs.timeframe,
        fees=inputs.fees.model_dump(),
        candidates=[],
        reason=evidence["reason"],
    )
    if not evidence["symbols"]:
        return result
    if mode == "private" and not latest:
        result["reason"] = "No dated pyPSX research session available."
        return result
    if inputs.shariah_only:
        allowed = conn.scalars(
            text("""SELECT symbol FROM shariah_evidence
            WHERE symbol=ANY(:symbols) AND published_at<=:at AND verified_at<=:at
            AND :day BETWEEN valid_from AND valid_through
            GROUP BY symbol HAVING bool_and(classification='compliant')"""),
            dict(symbols=evidence["symbols"], at=at, day=day),
        ).all()
        if not allowed:
            result["reason"] = (
                "Verified classifications are unavailable for the selected filters."
            )
            return result
        evidence["symbols"] = allowed
    rows = conn.execute(
        text("""SELECT b.symbol, company.name, b.c, b.day, b.volume FROM daily_bar b
        JOIN company ON company.symbol=b.symbol
        WHERE b.symbol=ANY(:symbols) AND b.day<=:day AND b.source=:source
        AND company.source=:source AND b.currency='PKR' AND b.volume>=0
        AND b.c BETWEEN 0.01 AND 10000000 AND b.l>0 AND b.h>=greatest(b.o,b.c)
        AND b.l<=least(b.o,b.c)
        AND NOT EXISTS (SELECT 1 FROM rejected_bar r JOIN import_run ir ON ir.id=r.run_id WHERE
          coalesce(ir.finished_at,ir.started_at)<=:at AND r.symbol=b.symbol
          AND r.day=b.day AND r.reason='conflicting_observation')
        ORDER BY b.symbol,b.day DESC"""),
        dict(symbols=evidence["symbols"], day=day, at=at, source=source),
    )
    histories = defaultdict(list)
    for row in rows:
        histories[row.symbol].append(row)
    filings, sectors = company_evidence(conn, at)
    news = news_at(conn, at)
    result["method"] = "demo-momentum-v1" if mode == "demo" else "historical-momentum-v1"
    result["price_source"] = source
    result["required_sessions"] = max(34, WINDOW[inputs.timeframe] + 1)
    reasons = defaultdict(int)
    prior_sessions = {}
    if mode == "private":
        # Require continuity across all observed market sessions, including holiday weeks.
        sessions = conn.scalars(
            text(
                "SELECT DISTINCT day FROM daily_bar WHERE source=:src AND day<=:day ORDER BY day"
            ),
            dict(src=source, day=day),
        ).all()
        prior_sessions = dict(zip(sessions[1:], sessions))
    for symbol in evidence["symbols"]:
        history = histories[symbol]
        if not history or history[0].day != day or history[0].volume <= 0:
            reasons["Missing current tradable bar"] += 1
            continue
        latest = history[0]
        expected = day
        observations = []
        for row in history:
            if row.day != expected:
                break
            observations.append(row)
            if mode == "private":
                expected = prior_sessions.get(row.day)
                continue
            expected -= timedelta(days=1)
            while expected.weekday() >= 5:
                expected -= timedelta(days=1)
        observations.reverse()
        signals = analyze(
            [float(r.c) for r in observations],
            [r.volume for r in observations],
            inputs.timeframe,
        )
        if signals is None:
            reasons["Insufficient consecutive daily observations"] += 1
            continue
        if inputs.risk != "Any" and inputs.risk != signals["risk"]:
            reasons["Outside selected risk category"] += 1
            continue
        estimate = affordable(latest.c, inputs)
        if not estimate:
            reasons["Minimum order exceeds budget"] += 1
            continue
        if price_histories is not None:
            price_histories[symbol] = [dict(day=r.day, close=r.c) for r in observations]
        result["candidates"].append(
            dict(
                symbol=symbol,
                name=latest.name,
                price=latest.c,
                day=latest.day,
                signals=signals,
                news=news[symbol],
                sector=sectors.get(symbol),
                fundamentals=filings[symbol],
                **estimate,
            )
        )
    result["candidates"].sort(key=lambda c: (-c["signals"]["historical_return"], c["symbol"]))
    if not result["candidates"]:
        result["reason"] = "; ".join(
            f"{label} ({count})" for label, count in sorted(reasons.items())
        )
    return result


@router.post("/api/candidates")
def screen(payload: Screen, request: Request):
    return run_screen(payload, request, limited=False)


@router.post("/api/recommendations")
def recommend(payload: Screen, request: Request):
    return run_screen(payload, request, limited=True)


def run_screen(payload, request, limited):
    try:
        with request.app.state.engine.connect().execution_options(
            isolation_level="REPEATABLE READ"
        ) as conn:
            histories = {} if limited else None
            result = candidates(conn, payload, price_histories=histories)
            if limited:
                result = alternatives(result, payload, histories)
        return JSONResponse(
            jsonable_encoder(result, custom_encoder={Decimal: lambda n: format(n, "f")}),
            headers={"Cache-Control": "no-store"},
        )
    except (SQLAlchemyError, ValueError):
        raise HTTPException(503, "Candidate data unavailable") from None
