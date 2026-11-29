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
    except (SQLAlchemyError, ValueError):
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
