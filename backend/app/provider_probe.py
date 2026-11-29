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
    from datetime import date

    from app.ingest import reason
    from app.private_prices import SOURCE, normalize

    required = {"symbol", "datetime", "open", "high", "low", "close", "volume"}
    if frame.empty or not required.issubset(frame.columns):
        return 2
    rows = [normalize(record) for record in frame.to_dict("records")]
    start, end = date(2026, 11, 2), date(2026, 11, 6)
    if any(reason(row, end, ("OGDC",), SOURCE) or row["day"] < start for row in rows):
        return 2
    dates = [row["day"] for row in rows]
    return 0 if dates == sorted(set(dates)) else 2


def membership_sample():
    import pypsx

    day = "2026-11-06"
    frame = pypsx.get_index_members("KSE100", date=day)
    if not {"symbol", "date"}.issubset(frame.columns):
        return 2
    symbols = frame["symbol"]
    valid = (
        str(frame.attrs.get("meta", {}).get("as_of")) == day
        and len(frame) == 100
        and symbols.nunique() == 100
        and symbols.str.fullmatch(r"[A-Z][A-Z0-9]{0,11}").all()
        and frame["date"].astype(str).eq(day).all()
    )
    return 0 if valid else 2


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
        "Verified OGDC daily prices and the dated KSE-100 member sample."
        if result.returncode == 0
        else "Sample unavailable or unexpected schema."
    )
    return result.returncode


if __name__ == "__main__":
    sys.exit((sample() or membership_sample()) if sys.argv[1:] == ["--sample"] else probe())
