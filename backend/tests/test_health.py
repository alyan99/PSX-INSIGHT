from unittest.mock import MagicMock

from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app.main import app


def test_liveness_while_database_offline(monkeypatch):
    monkeypatch.setenv("POSTGRES_PASSWORD", "test-only")
    with TestClient(app) as client:
        engine = MagicMock()
        engine.connect.side_effect = OperationalError("", {}, Exception("sensitive"))
        monkeypatch.setattr(app.state, "engine", engine)
        assert client.get("/health/live").json() == {"status": "live"}
        response = client.get("/health/ready")
        assert response.status_code == 503
        assert response.json() == {"status": "unavailable"}


def test_readiness_requires_expected_revision(monkeypatch):
    monkeypatch.setenv("POSTGRES_PASSWORD", "test-only")
    with TestClient(app) as client:
        engine = MagicMock()
        monkeypatch.setattr(app.state, "engine", engine)
        scalar = engine.connect.return_value.__enter__.return_value.scalar
        scalar.return_value = "unknown"
        assert client.get("/health/ready").status_code == 503
        scalar.return_value = "0006_classifications"
        assert client.get("/health/ready").json() == {"status": "ready"}
