import json
from unittest.mock import Mock

from app import jobs


def test_monitoring_records_failure_and_recovers(tmp_path, monkeypatch):
    monkeypatch.setenv("POSTGRES_PASSWORD", "test-only")
    monkeypatch.setattr(jobs, "DIRECTORY", tmp_path)
    monkeypatch.setattr(jobs, "make_engine", Mock(side_effect=RuntimeError("sensitive text")))
    assert jobs.run("mature") == 1
    path = tmp_path / "demo-mature.json"
    assert json.loads(path.read_text())["status"] == "failed"
    assert "sensitive text" not in path.read_text()
    jobs.receipt(path, {"status": "success"})
    assert json.loads(path.read_text()) == {"status": "success"}
