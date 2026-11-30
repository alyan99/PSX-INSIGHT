"""Read-only evaluation of immutable predictions. All dates use Karachi sessions."""

import json
from collections import Counter
from datetime import datetime

from sqlalchemy import text

from app.archive_backtest import REPORT
from app.backtest import simulate
from app.inventory import SOURCE, require_mode
from app.modeling import KARACHI


def outcome(row, today):
    if row.issued_at > row.decision_at:
        return "Unevaluable: issued after decision", None
    if today <= row.target_day:
        return "Pending", None
    if row.conflict or row.start_close is None or row.end_close is None:
        return "Unevaluable: missing or disputed close", None
    return "Matured", float(row.end_close / row.start_close - 1)


def performance(conn):
    mode = require_mode(conn)
    if mode == "demo":
        simulation = simulate(conn)
    else:
        simulation = json.loads(REPORT.read_text(encoding="utf-8")) if REPORT.exists() else None
        if simulation and simulation.get("mode") != mode:
            raise ValueError("Report mode mismatch")
    versions = []
    today = datetime.now(KARACHI).date()
    for run in conn.execute(
        text("""SELECT version,horizon,report FROM model_run
            WHERE mode=:mode ORDER BY horizon, version"""),
        dict(mode=mode),
    ):
        counts = Counter()
        errors, directions, baseline, forecasts = [], [], [], []
        for row in conn.execute(
            text("""SELECT p.*, a.c start_close,b.c end_close,
                EXISTS(SELECT 1 FROM rejected_bar r WHERE r.symbol=p.symbol AND
                 r.day IN ((p.decision_at AT TIME ZONE 'Asia/Karachi')::date,p.target_day)
                 AND r.reason='conflicting_observation') conflict
                FROM prediction p LEFT JOIN daily_bar a ON a.symbol=p.symbol AND
                a.day=(p.decision_at AT TIME ZONE 'Asia/Karachi')::date AND a.source=:src
                LEFT JOIN daily_bar b ON b.symbol=p.symbol AND b.day=p.target_day AND b.source=:src
                WHERE p.version=:v ORDER BY p.decision_at,p.symbol"""),
            dict(src=SOURCE, v=run.version),
        ):
            status, actual = outcome(row, today)
            counts[status] += 1
            forecasts.append(
                dict(
                    symbol=row.symbol,
                    target=row.target_day,
                    status=status,
                    estimate=row.estimated_return,
                    actual=actual,
                )
            )
            if actual is not None:
                estimate = row.estimated_return
                errors.append(abs(estimate - actual))
                baseline.append(abs(actual))
                directions.append(
                    (estimate > 0) - (estimate < 0) == (actual > 0) - (actual < 0)
                )
        versions.append(
            dict(
                version=run.version,
                horizon=run.horizon,
                decision=run.report["decision"],
                counts=counts,
                sample=len(errors),
                mae=sum(errors) / len(errors) if errors else None,
                baseline_mae=sum(baseline) / len(errors) if errors else None,
                direction=sum(directions) / len(errors) if errors else None,
                news=run.report["news_ablation"],
                forecasts=forecasts,
            )
        )
    return dict(mode=mode, simulation=simulation, versions=versions)
