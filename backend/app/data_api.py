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
