"""Metadata preparation for a future approved feed. No online adapter or public writer."""

from collections import defaultdict
from datetime import datetime
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from sqlalchemy import text

APPROVED_PUBLISHERS: tuple[str, ...] = ()


def canonical_url(url):
    parts = urlsplit(url)
    if parts.scheme != "https" or not parts.hostname or parts.username or parts.password:
        raise ValueError("Expected a public HTTPS article reference")
    query = sorted(
        (k, v)
        for k, v in parse_qsl(parts.query, keep_blank_values=True)
        if not k.lower().startswith("utm_")
    )
    return urlunsplit(("https", parts.netloc.lower(), parts.path, urlencode(query), ""))


def normalize(item, known_symbols):
    """Adapter contract: story_id is a verified common origin, never a fuzzy title match."""
    url = canonical_url(item["url"])
    for field in ("published_at", "updated_at", "ingested_at"):
        if not isinstance(item[field], datetime) or item[field].utcoffset() is None:
            raise ValueError("Timezone required")
    if not item["published_at"] <= item["updated_at"] <= item["ingested_at"]:
        raise ValueError("Invalid publication sequence")
    if (
        item["scope"] not in ("company", "sector", "macro")
        or type(item["verified"]) is not bool
    ):
        raise ValueError("Invalid evidence classification")
    symbols = set(item.get("issuer_symbols", []))
    symbol = (
        next(iter(symbols))
        if item["scope"] == "company" and len(symbols) == 1 and symbols <= known_symbols
        else None
    )
    record = {
        k: item[k]
        for k in (
            "publisher",
            "item_id",
            "revision",
            "title",
            "scope",
            "verified",
            "published_at",
            "updated_at",
            "ingested_at",
        )
    }
    return dict(
        record,
        url=url,
        story_id=item.get("story_id") or url,
        symbol=symbol,
        link_evidence="Publisher issuer identifier" if symbol else None,
    )


def news_at(conn, at, publishers=APPROVED_PUBLISHERS):
    grouped = defaultdict(list)
    if not publishers:
        return grouped
    rows = conn.execute(
        text("""WITH latest AS (
      SELECT DISTINCT ON(publisher,item_id) * FROM news_revision
      WHERE publisher=ANY(:publishers) AND published_at<=:at AND updated_at<=:at AND ingested_at<=:at
      ORDER BY publisher,item_id,revision DESC)
      SELECT DISTINCT ON(symbol,story_id) symbol,publisher,title,url,published_at,updated_at,
      ingested_at,revision,link_evidence FROM latest WHERE verified AND symbol IS NOT NULL
      AND scope='company' ORDER BY symbol,story_id,updated_at DESC,publisher,item_id"""),
        dict(publishers=list(publishers), at=at),
    ).mappings()
    for row in rows:
        grouped[row["symbol"]].append(dict(row))
    return grouped
