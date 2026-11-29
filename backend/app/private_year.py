"""Import a year of daily bars for the latest dated KSE-100 roster into private storage."""

import argparse
import os
import time
from datetime import date, timedelta

import pypsx
from sqlalchemy import text

from app.database import Settings, make_engine
from app.ingest import ingest
from app.inventory import require_mode
from app.private_prices import SOURCE, normalize


def run(*, incremental=False):
    settings = Settings()
    engine = make_engine()
    with engine.begin() as conn:
        if require_mode(conn) != "private":
            raise ValueError("Requires private database")
    for key in ("pypsx_api_key_id", "pypsx_api_secret_key"):
        os.environ[key.upper()] = getattr(settings, key).get_secret_value()
    roster = pypsx.get_index_members("KSE100")
    day = date.fromisoformat(str(roster.attrs["meta"]["as_of"]))
    symbols = roster["symbol"].tolist()
    if (
        day > date.today()
        or len(symbols) != 100
        or len(set(symbols)) != 100
        or not roster["symbol"].str.fullmatch(r"[A-Z][A-Z0-9]{0,11}", na=False).all()
        or not roster["date"].astype(str).eq(str(day)).all()
    ):
        raise ValueError("Unexpected membership snapshot")
    snapshot = f"pypsx-KSE100-{day}"
    start = day - timedelta(days=364)
    with engine.begin() as conn:
        conn.execute(text("SELECT pg_advisory_xact_lock(7052202)"))
        conn.execute(
            text(
                "INSERT INTO company VALUES (:symbol,:company,NULL,:source) ON CONFLICT DO NOTHING"
            ),
            [
                dict(symbol=r.symbol, company=r.company, source=SOURCE)
                for r in roster.itertuples()
            ],
        )
        created = conn.scalar(
            text("""INSERT INTO membership_snapshot
            VALUES (:id,'KSE-100',now(),:day,:day,:src,:ref,true,now(),now())
            ON CONFLICT DO NOTHING RETURNING id"""),
            dict(id=snapshot, day=day, src=SOURCE, ref="pypsx.get_index_members(KSE100)"),
        )
        if created:
            conn.execute(
                text("INSERT INTO membership VALUES (:id,:s)"),
                [dict(id=snapshot, s=s) for s in symbols],
            )
        elif set(
            conn.scalars(
                text("SELECT symbol FROM membership WHERE snapshot=:id"), dict(id=snapshot)
            )
        ) != set(symbols):
            raise ValueError("Membership revision needs review")
    print(f"Verified {len(symbols)} companies for {day}", flush=True)
    latest = {}
    if incremental:
        with engine.connect() as conn:
            latest = dict(
                conn.execute(
                    text(
                        "SELECT symbol,max(day) FROM daily_bar WHERE source=:src AND day<=:day GROUP BY symbol"
                    ),
                    dict(src=SOURCE, day=day),
                ).all()
            )
        symbols.sort(key=lambda symbol: latest.get(symbol, start))
    for offset in range(0, len(symbols), 10):
        time.sleep(1.1)
        batch = symbols[offset : offset + 10]
        window_start = max(start, min(latest.get(s, start) for s in batch) - timedelta(days=4))
        frame = pypsx.download(
            batch, start=str(window_start), end=str(day), interval="1d", adjust_splits=False
        )
        if frame.empty:
            raise ValueError("Empty price response")
        rows = [normalize(record) for record in frame.to_dict("records")]
        with engine.begin() as conn:
            conn.execute(text("SELECT pg_advisory_xact_lock(7052202)"))
            rid = conn.scalar(
                text(
                    "INSERT INTO import_run(source,outcome) VALUES (:s,'running') RETURNING id"
                ),
                dict(s=SOURCE),
            )
            counts = ingest(conn, rid, rows, window_start, day, symbols=batch, source=SOURCE)
            conn.execute(
                text("""UPDATE import_run SET finished_at=clock_timestamp(), outcome=:state,
                 inserted=:inserted, duplicates=:duplicates, rejected=:rejected WHERE id=:rid"""),
                dict(**counts, rid=rid, state="partial" if counts["rejected"] else "success"),
            )
        print(offset + 10, counts, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--private-storage-approved", required=True, action="store_true")
    parser.add_argument("--incremental", action="store_true")
    run(incremental=parser.parse_args().incremental)
