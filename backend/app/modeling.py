"""Deterministic walk-forward experiment on the frozen weekday fixture."""

import hashlib
import json
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

import numpy as np
import sklearn
from scipy.stats import spearmanr
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sqlalchemy import text

from app.indicators import WINDOW
from app.ingest import END, START
from app.inventory import SOURCE, members, require_mode
from app.news import APPROVED_PUBLISHERS, news_at

FEATURES = ("return_1", "return_5", "volatility_5", "volume_change_5")
METHOD = "ridge-demo-v1"
KARACHI = ZoneInfo("Asia/Karachi")


def digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, default=str, allow_nan=False).encode()
    ).hexdigest()


def session_after(day, steps):
    direction = 1 if steps >= 0 else -1
    for _ in range(abs(steps)):
        day += timedelta(days=direction)
        while day.weekday() >= 5:
            day += timedelta(days=direction)
    return day


def cutoff(day):
    return datetime.combine(day, time(23, 59), KARACHI)


def dataset(conn, horizon):
    if require_mode(conn) != "demo":
        raise ValueError("Authentic training requires verified historical data")
    bars = {
        (r.symbol, r.day): (float(r.c), r.volume)
        for r in conn.execute(
            text("""
      SELECT b.symbol,b.day,b.c,b.volume FROM daily_bar b JOIN company c USING(symbol)
      WHERE b.source=:src AND c.source=:src AND b.currency='PKR' AND day BETWEEN :start AND :end
      AND b.c BETWEEN .01 AND 10000000 AND b.volume>0 AND b.l>0 AND b.l<=least(b.o,b.c)
      AND b.h>=greatest(b.o,b.c)"""),
            dict(src=SOURCE, start=START, end=END),
        )
    }
    conflicts = {
        (r.symbol, r.day): r.known
        for r in conn.execute(
            text("""SELECT r.symbol,r.day,
      min(coalesce(i.finished_at,i.started_at)) known FROM rejected_bar r JOIN import_run i ON r.run_id=i.id
      WHERE reason='conflicting_observation' GROUP BY r.symbol,r.day""")
        )
    }
    rows = []
    day = session_after(START, 5)
    while day <= END:
        at = cutoff(day)
        target = session_after(day, horizon)
        days = [session_after(day, k) for k in range(-5, 1)]
        articles = news_at(conn, at) if APPROVED_PUBLISHERS else None
        for sym in sorted(members(conn, at)["symbols"]):
            keys = [(sym, d) for d in days]
            if any(k not in bars or (k in conflicts and conflicts[k] <= at) for k in keys):
                continue
            close, vol = zip(*(bars[k] for k in keys))
            returns = np.diff(close) / close[:-1]
            x = [
                float(returns[-1]),
                close[-1] / close[0] - 1,
                float(np.std(returns, ddof=1)),
                vol[-1] / np.mean(vol[:-1]) - 1,
            ]
            key = (sym, target)
            target_conflict = conflicts.get(key)
            y = None
            if key in bars and (target_conflict is None or target_conflict > cutoff(target)):
                y = bars[key][0] / close[-1] - 1
            row = dict(symbol=sym, day=day, end=target, x=x, y=y)
            if articles is not None:
                row["news_count"] = len(articles[sym])
            rows.append(row)
        day = session_after(day, 1)
    return rows


def splits(rows, h):
    dates = sorted({r["day"] for r in rows if r["y"] is not None})
    # One cross-section per fold. Space decisions by a complete label horizon.
    selected = dates[::-h][:4][::-1]
    for day in selected:
        train = [r for r in rows if r["y"] is not None and r["end"] < day]
        if len({r["day"] for r in train}) < 5:
            continue
        yield train, [r for r in rows if r["day"] == day and r["y"] is not None]


def fit(rows):
    model = make_pipeline(StandardScaler(), Ridge(alpha=1.0, solver="svd"))
    return model.fit([r["x"] for r in rows], [r["y"] for r in rows])


def metrics(pred, actual):
    pred = np.asarray(pred)
    actual = np.asarray(actual)
    return dict(
        mae=float(np.mean(abs(pred - actual))),
        direction=float(np.mean(np.sign(pred) == np.sign(actual))),
        rank_correlation=float(spearmanr(pred, actual).statistic)
        if len(set(pred)) > 1 and len(set(actual)) > 1
        else None,
        losses=int(sum(actual < 0)),
        observations=len(actual),
    )


def experiment(rows, h):
    folds = []
    for train, test in splits(rows, h):
        model = fit(train)
        actual = [r["y"] for r in test]
        guesses = {
            "ridge": model.predict([r["x"] for r in test]),
            "zero": np.zeros(len(test)),
            "momentum": [r["x"][1] * h / 5 for r in test],
        }
        if any(r.get("news_count", 0) > 0 for r in train) and any(
            r.get("news_count", 0) > 0 for r in test
        ):
            train_news = [dict(r, x=[*r["x"], r["news_count"]]) for r in train]
            guesses["ridge_with_news"] = fit(train_news).predict(
                [[*r["x"], r["news_count"]] for r in test]
            )
        folds.append(
            dict(
                day=str(test[0]["day"]),
                train_last_label=str(max(r["end"] for r in train)),
                train_samples=len(train),
                scores={k: metrics(v, actual) for k, v in guesses.items()},
            )
        )
    if folds:
        for fold in folds[:-1]:
            fold["split"] = "validation"
        folds[-1]["split"] = "holdout"
    supported = len(folds) >= 3
    beats = supported and all(
        f["scores"]["ridge"]["mae"] < min(f["scores"][b]["mae"] for b in ("zero", "momentum"))
        for f in folds
    )
    report = dict(
        folds=folds,
        decision="shadow_only"
        if beats
        else "rejected"
        if supported
        else "insufficient_history",
        news_ablation="Paired fold metrics available"
        if any("ridge_with_news" in f["scores"] for f in folds)
        else "Unavailable: no approved news observations",
        probability=None,
        promotion="Disabled for synthetic evidence",
    )
    artifact = dict(method=METHOD, features=FEATURES, sklearn=sklearn.__version__, alpha=1.0)
    predictions = []
    if supported:
        train = [r for r in rows if r["y"] is not None and r["end"] < END]
        pipeline = fit(train)
        scaler, ridge = pipeline.steps[0][1], pipeline.steps[1][1]
        artifact.update(
            mean=scaler.mean_.tolist(),
            scale=scaler.scale_.tolist(),
            coef=ridge.coef_.tolist(),
            intercept=float(ridge.intercept_),
            training_last_label=str(max(r["end"] for r in train)),
        )
        if beats:
            latest = [r for r in rows if r["day"] == END]
            if latest:
                predictions = list(zip(latest, pipeline.predict([r["x"] for r in latest])))
    return artifact, report, predictions


def train_all(conn):
    if require_mode(conn) != "demo":
        raise ValueError("Only synthetic research runs are enabled")
    conn.execute(text("SELECT pg_advisory_xact_lock(7052205)"))
    summary = []
    for horizon, h in WINDOW.items():
        rows = dataset(conn, h)
        fingerprint = digest(rows)
        artifact, report, predictions = experiment(rows, h)
        version = digest([METHOD, horizon, fingerprint, artifact, report])
        conn.execute(
            text("""INSERT INTO model_run VALUES
          (:version,'demo',:horizon,:day,:dataset,:features,CAST(:artifact AS jsonb),CAST(:report AS jsonb),DEFAULT)
          ON CONFLICT DO NOTHING"""),
            dict(
                version=version,
                horizon=horizon,
                day=END,
                dataset=fingerprint,
                features="technicals-5-v1",
                artifact=json.dumps(artifact),
                report=json.dumps(report),
            ),
        )
        if predictions:
            conn.execute(
                text("""INSERT INTO prediction VALUES
              (:v,:symbol,:day,:end,DEFAULT,:estimate,CAST(:features AS jsonb)) ON CONFLICT DO NOTHING"""),
                [
                    dict(
                        v=version,
                        symbol=r["symbol"],
                        day=cutoff(r["day"]),
                        end=r["end"],
                        estimate=float(p),
                        features=json.dumps(r["x"]),
                    )
                    for r, p in predictions
                ],
            )
        summary.append(
            (
                horizon,
                report["decision"],
                len(report["folds"]),
                len(predictions),
                version[:12],
            )
        )
    return summary


if __name__ == "__main__":
    from app.database import make_engine

    with (
        make_engine().connect().execution_options(isolation_level="REPEATABLE READ") as conn,
        conn.begin(),
    ):
        print(train_all(conn))
