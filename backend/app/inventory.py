from datetime import date, datetime
from zoneinfo import ZoneInfo

from sqlalchemy import text

from app.database import Settings

SOURCE = "fictional-v1"
INDEX = "DEMO-100"


def require_mode(conn):
    expected = Settings().data_mode
    if conn.scalar(text("SELECT mode FROM database_identity WHERE singleton")) != expected:
        raise ValueError("Database mode mismatch")
    return expected


def members(conn, as_of: datetime, *, session_day=None):
    mode = require_mode(conn)
    if as_of.tzinfo is None:
        raise ValueError("Explicit timezone required")
    day = session_day or as_of.astimezone(ZoneInfo("Asia/Karachi")).date()
    index = INDEX if mode == "demo" else "KSE-100"
    snapshots = conn.execute(
        text("""SELECT id, decision.verified FROM membership_snapshot JOIN LATERAL
          (SELECT verified FROM membership_decision WHERE snapshot=id AND known_at<=:at
           ORDER BY known_at DESC LIMIT 1) decision ON true
        WHERE index_code=:idx AND published_at<=:at AND :day BETWEEN valid_from AND valid_through"""),
        {"idx": index, "at": as_of, "day": day},
    ).all()
    if len(snapshots) != 1 or not snapshots[0].verified:
        return {
            "index": index,
            "symbols": [],
            "reason": "No single verified snapshot valid at the requested time",
        }
    symbols = conn.scalars(
        text("SELECT symbol FROM membership WHERE snapshot=:id ORDER BY symbol"),
        {"id": snapshots[0].id},
    ).all()
    return {
        "index": index,
        "symbols": symbols,
        "reason": None if symbols else "Verified snapshot has no members",
    }


def status(conn):
    mode = require_mode(conn)
    counts = (
        conn.execute(
            text("""SELECT (SELECT count(*) FROM company) companies,
        count(*) bars, min(day) first_day, max(day) last_day FROM daily_bar""")
        )
        .mappings()
        .one()
    )
    latest = (
        conn.execute(
            text(
                "SELECT outcome,started_at,finished_at,inserted,duplicates,rejected FROM import_run ORDER BY id DESC LIMIT 1"
            )
        )
        .mappings()
        .first()
    )
    success = conn.scalar(
        text("SELECT max(finished_at) FROM import_run WHERE outcome='success'")
    )
    return dict(
        mode=mode,
        **counts,
        last_attempt=latest,
        last_success=success,
        news="No provider approved",
        as_of=date.today(),
        provider=(
            "Synthetic fixture"
            if mode == "demo"
            else ", ".join(
                conn.scalars(text("SELECT DISTINCT source FROM daily_bar ORDER BY source"))
            )
            or "No prices imported"
        ),
    )
