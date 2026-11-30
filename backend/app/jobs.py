"""Operator-only maintenance jobs and atomic local status receipts."""

import argparse
import json
import os
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from tempfile import NamedTemporaryFile

from sqlalchemy import text

from app.database import Settings, make_engine
from app.inventory import require_mode
from app.performance import performance

DIRECTORY = Path(__file__).resolve().parents[2] / ".local" / "jobs"
JOBS = {"refresh": 7052291, "retrain": 7052292, "mature": 7052293}


def receipt(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", dir=path.parent, delete=False, encoding="utf-8") as f:
        json.dump(data, f, default=str)
    os.replace(f.name, path)


def work(job, mode, conn):
    if job == "mature":
        versions = performance(conn)["versions"]
        return {
            "versions": len(versions),
            "issued": sum(len(v["forecasts"]) for v in versions),
            "scored": sum(v["sample"] for v in versions),
            "by_version": [
                {
                    k: v[k]
                    for k in ("version", "horizon", "counts", "sample", "mae", "direction")
                }
                for v in versions
            ],
        }
    if job == "retrain" and mode == "demo":
        command = ["app.modeling"]
    elif job == "refresh" and mode == "private":
        command = ["app.private_year", "--private-storage-approved", "--incremental"]
    else:
        raise ValueError("Unsupported job for environment")
    subprocess.run(
        [sys.executable, "-m", *command],
        cwd=Path(__file__).resolve().parents[1],
        check=True,
        timeout=1200,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    if job == "refresh":
        row = conn.execute(
            text("""SELECT count(*) runs,coalesce(sum(rejected),0) rejected
           FROM import_run WHERE started_at>=:started"""),
            dict(started=conn.info["job_start"]),
        ).one()
        if not row.runs or row.rejected:
            raise ValueError("Incomplete market refresh; inspect import diagnostics")
        return {"batches": row.runs}
    return {"models": conn.scalar(text("SELECT count(*) FROM model_run WHERE mode='demo'"))}


def run(job):
    mode = Settings().data_mode
    path = DIRECTORY / f"{mode}-{job}.json"
    data = dict(job=job, mode=mode, started=datetime.now(UTC).isoformat())
    try:
        with make_engine().connect() as conn:
            require_mode(conn)
            if not conn.scalar(text("SELECT pg_try_advisory_lock(:id)"), dict(id=JOBS[job])):
                raise BlockingIOError("Job already running")
            try:
                conn.info["job_start"] = data["started"]
                receipt(path, dict(data, status="running"))
                result = work(job, mode, conn)
                receipt(
                    path,
                    dict(data, status="success", finished=datetime.now(UTC), result=result),
                )
            finally:
                conn.rollback()
                conn.execute(text("SELECT pg_advisory_unlock(:id)"), dict(id=JOBS[job]))
    except BlockingIOError:
        return 2
    except Exception as exc:
        receipt(
            path,
            dict(data, status="failed", finished=datetime.now(UTC), error=type(exc).__name__),
        )
        return 1
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("job", choices=JOBS)
    sys.exit(run(parser.parse_args().job))
