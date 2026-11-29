"""Transactional daily imports. Demo fixture and shared validation/storage routines."""

from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import text

from app.evidence import seed_evidence
from app.inventory import INDEX, SOURCE, require_mode

START = date(2026, 1, 5)
END = date(2026, 3, 27)
SYMBOLS = tuple(f"DEMO{i:03}" for i in range(1, 101))


def fixture(start, end):
    for offset in range((end - start).days + 1):
        day = start + timedelta(days=offset)
        if day.weekday() >= 5:
            continue
        for i, symbol in enumerate(SYMBOLS, 1):
            price = Decimal(100 * i + (day - START).days) / 100 + 20
            yield dict(
                symbol=symbol,
                day=day,
                o=price,
                h=price + 2,
                l=price - 1,
                c=price + 1,
                volume=10000 + i * (day - START).days,
                currency="PKR",
                source=SOURCE,
                frequency="1d",
            )


def reason(row, today, symbols=SYMBOLS, source=SOURCE):
    if row.get("symbol") not in symbols or row.get("source") != source:
        return "unknown_symbol_or_source"
    if type(row.get("day")) is not date or row["day"] > today:
        return "invalid_trading_date"
    if row.get("frequency") != "1d" or row.get("currency") != "PKR":
        return "unit_mismatch"
    prices = [row.get(key) for key in ("o", "h", "l", "c")]
    if any(
        not isinstance(p, Decimal) or not p.is_finite() or not 0 < p <= 10000000 for p in prices
    ):
        return "invalid_price"
    opening, high, low, close = prices
    if low > min(opening, close) or high < max(opening, close):
        return "inconsistent_ohlc"
    if type(row.get("volume")) is not int or not 0 <= row["volume"] <= 2**63 - 1:
        return "invalid_volume"
    return None


def bootstrap(conn):
    conn.execute(
        text("""INSERT INTO company VALUES (:symbol,:name,NULL,:source)
        ON CONFLICT DO NOTHING"""),
        [
            dict(symbol=s, name=f"Fictional company {s}", source=SOURCE)
            for s in (*SYMBOLS, "DEMOOUT")
        ],
    )
    conn.execute(
        text("""INSERT INTO membership_snapshot
        (id,index_code,published_at,valid_from,valid_through,source,reference,verified,verified_at)
        VALUES ('v1',:idx,'2026-01-04 00:00:00+00',:start,:end,:source,'fixture:v1',true,now())
        ON CONFLICT DO NOTHING"""),
        dict(idx=INDEX, start=START, end=END, source=SOURCE),
    )
    conn.execute(
        text("""INSERT INTO membership VALUES ('v1',:symbol) ON CONFLICT DO NOTHING"""),
        [dict(symbol=s) for s in SYMBOLS],
    )


def ingest(conn, run_id, rows, start, end, *, symbols=SYMBOLS, source=SOURCE):
    existing = {
        (r.symbol, r.day): tuple(r[2:])
        for r in conn.execute(
            text(
                "SELECT symbol,day,o,h,l,c,volume,source,currency FROM daily_bar WHERE day BETWEEN :start AND :end"
            ),
            dict(start=start, end=end),
        )
    }
    groups = defaultdict(list)
    rejects = []
    inserts = []
    duplicates = 0

    def reject(row, why):
        rejects.append(
            dict(
                run=run_id,
                symbol=row.get("symbol") if row.get("symbol") in symbols else None,
                day=row.get("day") if type(row.get("day")) is date else None,
                reason=why,
            )
        )

    for row in rows:
        why = reason(row, date.today(), symbols, source)
        if why or not start <= row["day"] <= end:
            reject(row, why or "outside_window")
            continue
        groups[row["symbol"], row["day"]].append(row)
    for key, items in groups.items():
        values = {
            tuple(r[k] for k in ("o", "h", "l", "c", "volume", "source", "currency"))
            for r in items
        }
        if len(values) > 1 or (key in existing and existing[key] not in values):
            for r in items:
                reject(r, "conflicting_observation")
        elif key in existing:
            duplicates += len(items)
        else:
            duplicates += len(items) - 1
            inserts.append(dict(items[0], run=run_id))
    if inserts:
        conn.execute(
            text("""INSERT INTO daily_bar(symbol,day,o,h,l,c,volume,currency,source,run_id)
            VALUES (:symbol,:day,:o,:h,:l,:c,:volume,:currency,:source,:run)"""),
            inserts,
        )
    if rejects:
        conn.execute(
            text("INSERT INTO rejected_bar VALUES (:run,:symbol,:day,:reason)"), rejects
        )
    return dict(inserted=len(inserts), duplicates=duplicates, rejected=len(rejects))


def seed(engine, start=None, end=END):
    with engine.connect() as conn:
        if require_mode(conn) != "demo":
            raise ValueError("Synthetic seed requires demo database")
        if not conn.scalar(text("SELECT pg_try_advisory_lock(7052202)")):
            raise RuntimeError("Another import is running")
        try:
            run = conn.scalar(
                text(
                    "INSERT INTO import_run(source,outcome) VALUES (:s,'running') RETURNING id"
                ),
                {"s": SOURCE},
            )
            conn.commit()
            try:
                bootstrap(conn)
                seed_evidence(conn)
                last = conn.scalar(text("SELECT max(day) FROM daily_bar"))
                since = start or max(START, last - timedelta(days=4) if last else START)
                if not START <= since <= end <= END:
                    raise ValueError("Invalid fixture window")
                counts = ingest(conn, run, fixture(since, end), since, end)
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
                        "UPDATE import_run SET outcome='failed',finished_at=clock_timestamp() WHERE id=:run"
                    ),
                    {"run": run},
                )
                conn.commit()
                raise
        finally:
            conn.execute(text("SELECT pg_advisory_unlock(7052202)"))
            conn.commit()


if __name__ == "__main__":
    import argparse

    from app.database import make_engine

    parser = argparse.ArgumentParser()
    parser.add_argument("--start", type=date.fromisoformat)
    parser.add_argument("--end", type=date.fromisoformat, default=END)
    args = parser.parse_args()
    try:
        print(seed(make_engine(), args.start, args.end))
    except (ValueError, RuntimeError) as exc:
        parser.exit(2, f"{exc}\n")
