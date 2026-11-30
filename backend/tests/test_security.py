from fastapi.testclient import TestClient

from app.main import app


def test_limits_and_safe_responses(monkeypatch):
    monkeypatch.setenv("POSTGRES_PASSWORD", "test-only")
    with TestClient(app) as client:
        assert client.post("/api/candidates", content=b"x" * 16385).status_code == 413
        for _ in range(6):
            assert client.get("/api/data/quote/unknown").status_code == 404
        limited = client.get("/api/data/quote/unknown")
        assert limited.status_code == 429
        assert limited.headers["retry-after"] == "60"
        assert client.get("/health/live").status_code == 200
