"""Read-only research API. No user input or budget is used for model issuance."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Request
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.inventory import require_mode

router = APIRouter(prefix="/api/research", tags=["Model research"])


@router.get("/models")
def models(request: Request):
    try:
        with request.app.state.engine.connect() as conn:
            mode = require_mode(conn)
            runs = (
                conn.execute(
                    text("""SELECT version,horizon,as_of,dataset,feature_version,
                artifact->>'method' AS method,report,created_at FROM model_run WHERE mode=:mode
                ORDER BY created_at DESC,horizon,version"""),
                    {"mode": mode},
                )
                .mappings()
                .all()
            )
            return {
                "mode": mode,
                "usage": "Synthetic research only"
                if mode == "demo"
                else "Authentic training unavailable",
                "models": runs,
            }
    except (SQLAlchemyError, ValueError):
        raise HTTPException(503, "Model inventory unavailable") from None


@router.get("/predictions")
def predictions(
    request: Request,
    version: Annotated[str, Query(pattern="^[0-9a-f]{64}$")],
    symbol: Annotated[str | None, Query(max_length=32)] = None,
):
    try:
        with request.app.state.engine.connect() as conn:
            mode = require_mode(conn)
            run = (
                conn.execute(
                    text("""SELECT horizon,dataset,feature_version,report->>'decision' AS decision
                FROM model_run WHERE version=:v AND mode=:mode"""),
                    dict(v=version, mode=mode),
                )
                .mappings()
                .first()
            )
            if run is None:
                raise HTTPException(404, "Model version unavailable")
            rows = (
                conn.execute(
                    text("""SELECT symbol,decision_at,target_day,issued_at,estimated_return
                FROM prediction WHERE version=:v AND (CAST(:s AS text) IS NULL OR symbol=:s) ORDER BY symbol"""),
                    dict(v=version, s=symbol),
                )
                .mappings()
                .all()
            )
            return dict(
                mode=mode,
                version=version,
                **run,
                methodology="gross close-to-close return on synthetic weekdays",
                calibrated_probability=None,
                usage="Synthetic research only",
                predictions=rows,
            )
    except (SQLAlchemyError, ValueError):
        raise HTTPException(503, "Predictions unavailable") from None


@router.get("/performance")
def performance_report(request: Request):
    from app.performance import performance

    try:
        with request.app.state.engine.connect().execution_options(
            isolation_level="REPEATABLE READ"
        ) as conn:
            return performance(conn)
    except (SQLAlchemyError, ValueError, OSError):
        raise HTTPException(503, "Performance report unavailable") from None
