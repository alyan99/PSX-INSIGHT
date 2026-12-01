import logging
from datetime import datetime

from fastapi import APIRouter, HTTPException, Request
from sqlalchemy.exc import SQLAlchemyError

from app.inventory import members, status

router = APIRouter(prefix="/api/data")


@router.get("/status")
def inventory(request: Request):
    try:
        with request.app.state.engine.connect() as conn:
            return status(conn)
    except (SQLAlchemyError, ValueError) as exc:
        cause = getattr(exc, "orig", exc)
        message = str(cause).lower()
        reason = next((label for label in (
            "password authentication failed", "could not translate host name",
            "name or service not known", "connection refused", "timeout",
            "does not exist", "unsupported startup parameter", "insecure connection",
            "endpoint id is not specified", "invalid port", "certificate verify failed",
        ) if label in message), "unclassified")
        logging.getLogger("uvicorn.error").warning(
            "Inventory query failed: %s SQLSTATE=%s reason=%s", type(cause).__name__, getattr(cause, "sqlstate", None), reason
        )
        raise HTTPException(503, "Inventory unavailable") from None


@router.get("/membership")
def membership(request: Request, as_of: datetime):
    if as_of.tzinfo is None:
        raise HTTPException(422, "Supply an explicit timezone")
    try:
        with request.app.state.engine.connect() as conn:
            return members(conn, as_of)
    except (SQLAlchemyError, ValueError):
        raise HTTPException(503, "Membership unavailable") from None


@router.get("/quote/OGDC")
def latest_quote(request: Request):
    import subprocess

    from fastapi.responses import JSONResponse

    from app.inventory import require_mode
    from app.private_quote import quote

    with request.app.state.engine.connect() as conn:
        if require_mode(conn) != "private":
            raise HTTPException(404)
    try:
        return JSONResponse(quote(), headers={"Cache-Control": "no-store"})
    except (ValueError, AttributeError, subprocess.SubprocessError):
        raise HTTPException(503, "Provider quote unavailable") from None


@router.get("/closes")
def closing_history(request: Request, symbol: str | None = None):
    from sqlalchemy import text

    from app.inventory import SOURCE, require_mode
    from app.private_prices import SOURCE as private_source

    try:
        with request.app.state.engine.connect() as conn:
            mode = require_mode(conn)
            src = private_source if mode == "private" else SOURCE
            companies = (
                conn.execute(
                    text("""SELECT symbol,name FROM company c
                WHERE EXISTS (SELECT 1 FROM daily_bar b WHERE b.symbol=c.symbol AND b.source=:src)
                ORDER BY symbol"""),
                    dict(src=src),
                )
                .mappings()
                .all()
            )
            selected = symbol or ("OGDC" if mode == "private" else "DEMO001")
            history = (
                conn.execute(
                    text("""SELECT day,c::text AS close FROM daily_bar b
                WHERE symbol=:symbol AND source=:src AND currency='PKR' AND c>0
                AND NOT EXISTS (SELECT 1 FROM rejected_bar r WHERE r.symbol=b.symbol AND
                    r.day=b.day AND r.reason='conflicting_observation')
                ORDER BY day DESC LIMIT 63"""),
                    dict(src=src, symbol=selected),
                )
                .mappings()
                .all()
            )
            return dict(
                mode=mode, companies=companies, symbol=selected, history=list(reversed(history))
            )
    except (SQLAlchemyError, ValueError):
        raise HTTPException(503, "Closing history unavailable") from None
