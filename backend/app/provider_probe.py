"""Run one bounded read-only SDK probe. Never emit SDK output or prices."""

import os
import subprocess
import sys
from pathlib import Path

from dotenv import dotenv_values


def sample():
    import pypsx

    frame = pypsx.download(
        "OGDC", start="2026-11-02", end="2026-11-06", interval="1d", adjust_splits=False
    )
    required = {"symbol", "datetime", "open", "high", "low", "close", "volume"}
    if frame.empty or not required.issubset(frame.columns) or set(frame["symbol"]) != {"OGDC"}:
        return 2
    import pandas as pd

    days = pd.to_datetime(frame["datetime"], errors="coerce").dt.date
    if days.isna().any() or days.duplicated().any() or not days.is_monotonic_increasing:
        return 2
    from datetime import date

    if not days.between(date(2026, 11, 2), date(2026, 11, 6)).all():
        return 2
    import numpy as np

    values = frame[["open", "high", "low", "close", "volume"]].apply(
        pd.to_numeric, errors="coerce"
    )
    if not np.isfinite(values.to_numpy(dtype=float)).all():
        return 2
    prices = values[["open", "close"]]
    valid = (
        (values.low > 0)
        & (values.high <= 10_000_000)
        & (values.low <= prices.min(axis=1))
        & (values.high >= prices.max(axis=1))
        & (values.volume >= 0)
        & (values.volume % 1 == 0)
    )
    return 0 if valid.all() else 2


def probe():
    path = Path(__file__).resolve().parents[1] / ".env.private"
    values = {**dotenv_values(path), **os.environ}
    keys = ("PYPSX_API_KEY_ID", "PYPSX_API_SECRET_KEY")
    if not all(values.get(key) for key in keys):
        print("Missing local private credentials; no request made.")
        return 3
    try:
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "app.provider_probe",
                "--sample",
            ],
            env={**os.environ, **{key: values[key] for key in keys}},
            timeout=45,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except subprocess.TimeoutExpired:
        print("Sample timed out.")
        return 1
    print(
        "Received expected symbol and daily columns."
        if result.returncode == 0
        else "Sample unavailable or unexpected schema."
    )
    return result.returncode


if __name__ == "__main__":
    sys.exit(sample() if sys.argv[1:] == ["--sample"] else probe())
