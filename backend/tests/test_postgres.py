"""Read-only integration check for the local database after alembic upgrade head."""

import os

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.mark.skipif(
    os.getenv("PSX_TEST_POSTGRES") != "1", reason="requires migrated PostgreSQL"
)
def test_migrated_database_readiness():
    with TestClient(app) as client:
        response = client.get("/health/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ready"}
