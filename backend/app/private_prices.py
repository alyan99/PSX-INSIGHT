"""Operator-only single-symbol daily imports after provider and retention approval."""

import argparse
import json
import os
import re
import subprocess
import sys
from contextlib import redirect_stdout
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from importlib.metadata import version
from pathlib import Path

import pandas as pd
from dotenv import dotenv_values
from sqlalchemy import text

from app.database import make_engine
from app.ingest import ingest
from app.inventory import require_mode

SOURCE = f"pypsx-{version('pypsx')}:1d:unadjusted"


def decimal_value(value):
    try:
        return Decimal(str(value))
    except InvalidOperation:
        return None


def normalize(record):
    stamp = pd.to_datetime(record.get("datetime"), errors="coerce")
    # A non-midnight or timezone-shifted value needs a verified timestamp policy.
    day = None if pd.isna(stamp) or stamp.tzinfo or stamp != stamp.normalize() else stamp.date()
    volume = decimal_value(record.get("volume"))
    whole = (
        volume is not None
        and volume.is_finite()
        and 0 <= volume <= 2**63 - 1
        and volume == volume.to_integral_value()
    )
    return dict(
        symbol=record.get("symbol"),
        day=day,
        volume=int(volume) if whole else None,
        source=SOURCE,
        currency=record.get("currency", "PKR"),
        frequency=record.get("frequency", "1d"),
        **{
            k: decimal_value(record.get(col))
            for k, col in zip("ohlc", ("open", "high", "low", "close"))
        },
    )


def download(symbol, start, end):
    values = {
        **dotenv_values(Path(__file__).resolve().parents[1] / ".env.private"),
        **os.environ,
    }
    keys = ("PYPSX_API_KEY_ID", "PYPSX_API_SECRET_KEY")
    if not all(values.get(k) for k in keys):
        raise ValueError("Private pyPSX credentials are missing")
    try:
        r = subprocess.run(
            [
                sys.executable,
                "-c",
                "from app.private_prices import emit_prices; import sys; emit_prices(*sys.argv[1:])",
                symbol,
                str(start),
                str(end),
            ],
            capture_output=True,
            timeout=45,
            env={**os.environ, **{k: values[k] for k in keys}},
        )
        if r.returncode:
            raise ValueError("pyPSX sample unavailable")
        records = json.loads(r.stdout)
    except (subprocess.TimeoutExpired, UnicodeError, json.JSONDecodeError):
        raise ValueError("pyPSX response unavailable") from None
    return [normalize(record) for record in records]


def import_daily(engine, symbol, start, end, *, storage_approved):
    if (
        not storage_approved
        or not re.fullmatch(r"[A-Z][A-Z0-9]{0,11}", symbol)
        or symbol.startswith("DEMO")
    ):
        raise ValueError(
            "Confirmed private retention rights and an authentic symbol are required"
        )
    with engine.connect() as conn:
        if require_mode(conn) != "private":
            raise ValueError("Requires private database")
        if not conn.scalar(text("SELECT pg_try_advisory_lock(7052202)")):
            raise ValueError("Import already running")
        try:
            last = conn.scalar(
                text("SELECT max(day) FROM daily_bar WHERE symbol=:s AND source=:src"),
                {"s": symbol, "src": SOURCE},
            )
            start = start or (last - timedelta(days=4) if last else end - timedelta(days=4))
            if not start <= end <= date.today() or (end - start).days > 30:
                raise ValueError(
                    "Specify an inclusive window of at most 31 days ending today or earlier"
                )
            run = conn.scalar(
                text(
                    "INSERT INTO import_run(source,outcome) VALUES (:src,'running') RETURNING id"
                ),
                {"src": SOURCE},
            )
            conn.commit()
            try:
                rows = download(symbol, start, end)
                if not rows:
                    raise ValueError("No observations returned")
                days = [row["day"] for row in rows if row["day"] is not None]
                if days != sorted(days):
                    raise ValueError("Daily observations are out of order")
                conn.execute(
                    text("INSERT INTO company VALUES (:s,:s,NULL,:src) ON CONFLICT DO NOTHING"),
                    {"s": symbol, "src": SOURCE},
                )
                counts = ingest(conn, run, rows, start, end, symbols=(symbol,), source=SOURCE)
                conn.execute(
                    text("""UPDATE import_run SET finished_at=clock_timestamp(),outcome=:state,
                   inserted=:inserted,duplicates=:duplicates,rejected=:rejected WHERE id=:run"""),
                    dict(counts, run=run, state="partial" if counts["rejected"] else "success"),
                )
                conn.commit()
                return counts
            except Exception:
                conn.rollback()
                conn.execute(
                    text(
                        "UPDATE import_run SET outcome='failed', finished_at=clock_timestamp() WHERE id=:id"
                    ),
                    {"id": run},
                )
                conn.commit()
                raise
        finally:
            conn.rollback()
            conn.execute(text("SELECT pg_advisory_unlock(7052202)"))
            conn.commit()


def emit_prices(symbol, start, end):
    with open(os.devnull, "w") as quiet, redirect_stdout(quiet):
        import pypsx

        frame = pypsx.download(
            symbol,
            start=start,
            end=end,
            interval="1d",
            adjust_splits=False,
        )
        if len(frame) > 62 or not {
            "symbol",
            "datetime",
            "open",
            "high",
            "low",
            "close",
            "volume",
        } <= set(frame.columns):
            sys.exit(2)
        records = frame.to_dict("records")
    print(json.dumps(records, default=str))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("symbol")
    parser.add_argument("--start", type=date.fromisoformat)
    parser.add_argument("--end", type=date.fromisoformat, required=True)
    parser.add_argument("--private-storage-approved", action="store_true")
    args = parser.parse_args()
    try:
        print(
            import_daily(
                make_engine(),
                args.symbol,
                args.start,
                args.end,
                storage_approved=args.private_storage_approved,
            )
        )
    except ValueError as exc:
        parser.exit(2, f"{exc}\n")
