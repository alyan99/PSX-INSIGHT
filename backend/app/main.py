import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.data_api import router
from app.database import Settings, make_engine
from app.predictions import router as predictions_router
from app.screening import router as screening_router
from app.security import protect


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.windows = {}
    app.state.engine = make_engine()
    try:
        yield
    finally:
        app.state.engine.dispose()


app = FastAPI(title="PSX Investment Insights", lifespan=lifespan)
app.middleware("http")(protect)
app.include_router(router)
app.include_router(screening_router)
app.include_router(predictions_router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:3000"],
    allow_methods=["GET"],
    allow_headers=["Accept"],
)


@app.get("/health/live")
def live():
    return {"status": "live"}


@app.get("/health/ready")
def ready(response: Response):
    try:
        with app.state.engine.connect() as connection:
            revision = connection.scalar(
                text(
                    "SELECT version_num FROM alembic_version CROSS JOIN database_identity WHERE singleton AND mode=:mode"
                ),
                {"mode": Settings().data_mode},
            )
        if revision == "0006_classifications":
            return {"status": "ready"}
    except SQLAlchemyError:
        logging.getLogger("uvicorn.error").warning('{"event":"database_readiness_failed"}')
    response.status_code = 503
    return {"status": "unavailable"}
