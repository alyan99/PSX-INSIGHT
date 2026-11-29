import os
from datetime import date

import numpy as np
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from app.affordability import Screen
from app.database import make_engine
from app.main import app
from app.modeling import dataset, digest, experiment, fit, session_after, splits, train_all
from app.screening import candidates

db = pytest.mark.skipif(
    os.getenv("PSX_TEST_POSTGRES") != "1", reason="requires seeded PostgreSQL"
)


def test_purge_and_rejection_with_paired_news():
    rows = []
    for n in range(50):
        day = session_after(date(2026, 1, 5), n)
        for sym in (1, 2):
            rows.append(
                dict(
                    day=day,
                    end=session_after(day, 5),
                    symbol=sym,
                    x=[n * sym, 0, 1, 2],
                    y=0.0,
                    news_count=sym,
                )
            )
    for train, test in splits(rows, 5):
        assert max(r["end"] for r in train) < min(r["day"] for r in test)
        np.testing.assert_allclose(
            fit(train).steps[0][1].mean_, np.mean([r["x"] for r in train], axis=0)
        )
    _, report, issued = experiment(rows, 5)
    assert report["decision"] == "rejected" and not issued
    assert all(f["scores"]["ridge_with_news"]["mae"] == 0 for f in report["folds"])
    assert report["folds"][-1]["split"] == "holdout"


@db
def test_later_conflict_preserves_prior_features_and_screen():
    with make_engine().connect() as c:
        params = Screen(budget=1000, minimum_shares=1, timeframe="1 week")
        before = candidates(c, params)
        fingerprint = digest(dataset(c, 5))
        run = c.scalar(
            text(
                "INSERT INTO import_run(source,outcome,started_at) VALUES ('test','partial','2026-04-01') RETURNING id"
            )
        )
        c.execute(
            text(
                "INSERT INTO rejected_bar VALUES (:r,'DEMO001','2026-03-27','conflicting_observation')"
            ),
            {"r": run},
        )
        assert candidates(c, params) == before
        assert digest(dataset(c, 5)) == fingerprint
        c.execute(
            text("UPDATE import_run SET started_at='2026-03-27 00:00+00' WHERE id=:r"),
            {"r": run},
        )
        assert len(candidates(c, params)["candidates"]) == len(before["candidates"]) - 1
        assert digest(dataset(c, 5)) != fingerprint


@db
def test_repeatability_and_immutable_issuance():
    with make_engine().connect() as c:
        first = train_all(c)
        rows = c.execute(
            text(
                "SELECT version,symbol,issued_at,estimated_return FROM prediction ORDER BY version,symbol"
            )
        ).all()
        assert first == train_all(c)
        assert (
            rows
            and rows
            == c.execute(
                text(
                    "SELECT version,symbol,issued_at,estimated_return FROM prediction ORDER BY version,symbol"
                )
            ).all()
        )
        assert first[0][1:4] == ("shadow_only", 4, 100)
        for statement in (
            "UPDATE prediction SET estimated_return=0",
            "DELETE FROM prediction",
            "TRUNCATE prediction",
            "UPDATE model_run SET horizon='1 day'",
        ):
            with pytest.raises(DBAPIError), c.begin_nested():
                c.execute(text(statement))


@db
def test_prediction_reads_are_scoped_to_version_and_symbol():
    with TestClient(app) as client:
        response = client.get("/api/research/models").json()
        assert response["mode"] == "demo"
        # CLI-issued research records are optional in a newly seeded test DB.
        versions = [r["version"] for r in response["models"] if r["horizon"] == "1 week"]
        if versions:
            result = client.get(
                "/api/research/predictions",
                params={"version": versions[0], "symbol": "DEMO001"},
            ).json()
            assert result["calibrated_probability"] is None and len(result["predictions"]) == 1
        assert (
            client.get("/api/research/predictions", params={"version": "0" * 64}).status_code
            == 404
        )
