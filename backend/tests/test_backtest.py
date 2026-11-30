import os

import pytest

from app.backtest import simulate
from app.database import make_engine


@pytest.mark.skipif(
    os.getenv("PSX_TEST_POSTGRES") != "1", reason="requires seeded demo database"
)
def test_weekly_simulation_replay_and_execution_dates():
    with make_engine().connect().execution_options(isolation_level="REPEATABLE READ") as conn:
        first = simulate(conn)
        assert simulate(conn) == first
    assert first["mode"] == "demo" and first["periods"]
    previous_exit = None
    for row in first["periods"]:
        assert row["decision"] < row["entry"] <= row["exit"]
        assert previous_exit is None or previous_exit <= row["decision"]
        assert row["status"] == "Closed" and row["shares"] >= 1
        previous_exit = row["exit"]
    assert first["periods"][-1]["equity"] == first["final_cash"]
