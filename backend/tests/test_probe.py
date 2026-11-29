import pandas as pd
import pypsx
import pytest

from app.provider_probe import sample


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        ({}, 0),
        ({"datetime": "2026-11-09"}, 2),
        ({"symbol": "OTHER"}, 2),
        ({"volume": 1.5}, 2),
        ({"high": 1}, 2),
        ({"low": float("nan")}, 2),
    ],
)
def test_sample_contract(monkeypatch, change, expected):
    row = dict(symbol="OGDC", datetime="2026-11-03", open=3, high=4, low=2, close=3, volume=10)
    monkeypatch.setattr(pypsx, "download", lambda *a, **kw: pd.DataFrame([{**row, **change}]))
    assert sample() == expected
