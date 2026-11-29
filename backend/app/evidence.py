"""Fictional evidence follows a simulated publication clock, independent of import time."""

from collections import defaultdict

from sqlalchemy import text

from app.inventory import SOURCE


def seed_evidence(conn):
    # Deliberate coverage gaps: leave every fifth company unclassified and without filings.
    conn.execute(
        text("""INSERT INTO sector_evidence
        SELECT symbol,(ARRAY['Manufacturing','Utilities','Consumer goods'])[1+(right(symbol,3)::int%3)],
        :source,'2026-01-04 00:00+00','2026-01-05','2026-03-27'
        FROM company WHERE symbol ~ '^DEMO[0-9]{3}$' AND source=:source AND
        CASE WHEN symbol ~ '^DEMO[0-9]{3}$' THEN right(symbol,3)::int%5 END <> 0
        ON CONFLICT DO NOTHING"""),
        {"source": SOURCE},
    )
    conn.execute(
        text("""INSERT INTO fundamental
        SELECT symbol,'revenue','2025-12-31',pub,revision,:source,'PKR','million',
               (100+right(symbol,3)::int)*factor FROM company CROSS JOIN
               (VALUES (1,'2026-02-02 04:00+00'::timestamptz,1.00),
                       (2,'2026-03-16 04:00+00'::timestamptz,1.01)) AS v(revision,pub,factor)
        WHERE source=:source AND CASE WHEN symbol ~ '^DEMO[0-9]{3}$'
            THEN right(symbol,3)::int%5 END <> 0 ON CONFLICT DO NOTHING"""),
        {"source": SOURCE},
    )


def company_evidence(conn, at):
    params = dict(at=at, day=at.date(), source=SOURCE)
    filings = defaultdict(list)
    for row in conn.execute(
        text("""SELECT DISTINCT ON(symbol,metric) symbol,metric,period_end,
        published_at,revision,source,currency,unit,value FROM fundamental WHERE
        published_at<=:at AND period_end<=:day AND source=:source
        ORDER BY symbol,metric,period_end DESC,revision DESC"""),
        params,
    ).mappings():
        filings[row["symbol"]].append(dict(row))
    sectors = {
        r.symbol: r.sector
        for r in conn.execute(
            text("""SELECT symbol,min(sector) sector
        FROM sector_evidence WHERE source=:source AND published_at<=:at AND :day BETWEEN
        valid_from AND valid_through GROUP BY symbol HAVING count(DISTINCT sector)=1"""),
            params,
        )
    }
    return filings, sectors
