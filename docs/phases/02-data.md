# Phase 2 · data infrastructure and provider verification

On 30 November 2026 the authenticated read-only probe validated OGDC daily prices for 2–6 November and 100 unique KSE-100 symbols dated 6 November 2026. The installed core SDK provides get_index_members with a date argument. The response identifies the session but supplies no original publication timestamp in its metadata. Use the observation time as the earliest independently observed availability unless publication evidence is obtained. The operator subsequently confirmed private retention permission. From backend with DATA_MODE=private, run python -m app.private_year --private-storage-approved for a bounded one-year import. It stores daily bars for members of the latest dated roster. This roster does not describe membership throughout the preceding year. The private screener uses the stored session date and current knowledge of that session. The inventory also supports a separately requested OGDC quote without storing ticks. The local Codex automation runs the importer with --incremental at 19:00 Pakistan time on weekdays. Manual runs may use the same flag. Each batch overlaps recent observations for validation and fills missing history for new members. No provider records are committed to Git.

The table below records the earlier 19 November 2026 baseline on Windows using PostgreSQL 17.12.

## Observed behavior

| Check | Result |
|---|---|
| Alembic upgrade in separate demo and private clusters | Revision 0002_inventory |
| First seed | 101 fictional companies, 100 fictional members, 6,000 daily bars |
| Full replay | 0 inserted, 6,000 identical duplicates |
| Incremental replay | 0 inserted, 500 duplicates in the five-calendar-day overlap |
| Membership at 2026-02-01T00:00:00Z | 100 fictional members. DEMOOUT excluded |
| Membership at 2026-11-19T00:00:00Z | Empty, explanatory reason |
| Private database | Zero bars, zero KSE-100 members, demo seed refused |
| Read-only provider probe | Missing local credentials, exit 3 before any network request |
| Dashboard | Actual HTTP response contains fixture dates, 101 companies, 6,000 bars, demo label and news status |

Migration 0002_inventory records the database identity once. The API and importer compare this with the requested mode. Tables store companies, membership evidence and associations, daily bars with exact numeric prices, import attempts and rejection reasons. Validity bounds are inclusive Karachi calendar dates. Publication time must be at or before the caller's timestamp. Unverified or overlapping snapshots fail closed. Sector is unknown. Structural validity and index membership alone do not establish investment eligibility.

Fixture v1 uses every Monday through Friday from 5 January to 27 March 2026, inclusive, without exchange holidays. Each row is a deterministic function of the symbol and calendar date. Daily labels represent dates only. The fixture has a deliberately fixed historical window. Import arguments select inclusive subwindows. The default resumes from the latest day minus four calendar days. Explicit windows support gap filling and full replays. A PostgreSQL advisory lock serializes imports. New bars and diagnostics commit with the run result. Conflicting revisions preserve stored values and generate rejection records. A process killed during import can leave a running attempt with no finish time. Offline seed operations need no network retries.

## Local PowerShell

Use the [foundation setup](../../README.md) for dependencies and the two app servers. On this machine the separate native databases use loopback ports 55432 (demo) and 55433 (private). Keep backend/.env for demo and backend/.env.private for private. The latter already contains the independently generated database credentials. Add provider keys locally to that file, preserving the database settings. The template is backend/private.env.example. Avoid printing the file.

```powershell
Set-Location D:\PSX_insight\backend
$env:DATA_MODE = 'demo'
.\.venv\Scripts\python -m alembic upgrade head
.\.venv\Scripts\python -m app.ingest --start 2026-01-05
.\.venv\Scripts\python -m app.ingest
$env:PSX_TEST_POSTGRES = '1'
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\ruff check .
Invoke-RestMethod 'http://127.0.0.1:8000/api/data/status'
Invoke-RestMethod 'http://127.0.0.1:8000/api/data/membership?as_of=2026-02-01T00:00:00Z'
```

Open http://127.0.0.1:3000/inventory. For frontend verification run npm.cmd test, npm.cmd run lint, npm.cmd run typecheck and npm.cmd run build in D:\PSX_insight\frontend.

For private verification, use a separate terminal:

```powershell
Set-Location D:\PSX_insight\backend
$env:DATA_MODE = 'private'
.\.venv\Scripts\python -m alembic upgrade head
.\.venv\Scripts\python -m app.provider_probe
.\.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

Restart the native private cluster, if stopped, from D:\PSX_insight with `.\.local\pgsql\bin\pg_ctl.exe -D .local\phase2-private-db -l .local\postgres-private.log -o "-h 127.0.0.1 -p 55433" -w start`. For a fresh Docker-based private installation use a separate Compose project and volume: `docker compose -p psx-insights-private --env-file backend/.env.private up -d --wait`. The configured port must be available. Docker runtime verification is still outstanding from Phase 1. Keep private services on loopback. For a separate private frontend, set DATA_MODE=private and API_ORIGIN=http://127.0.0.1:8001 in its server environment.

## pyPSX capability review

Installed and inspected pypsx==2.8.3, the proprietary core SDK for CPython 3.12 Windows. get_index_symbols(name) returned 100 unique strings for KSE-100 offline. This provides candidate identifiers only. The initial review missed the separate get_index_members archive method verified above. Private eligibility remains empty until such evidence is available. A second source or manual process requires separate approval. Toolkit fundamentals, dividends and sector documentation refer to a separate package. [PyPI](https://pypi.org/project/pypsx/2.8.3/) · [SDK and toolkit documentation](https://docs.pypsx.com/)

The installed download method accepts symbols, start, end, period, interval (default 1d) and adjust_splits (default false). get_quote accepts one symbol. get_intraday supports symbol lists, a date window and session_date. The provider documents daily history from June 1998 for covered listings and intraday from October 2025. Actual availability, timestamp meaning, revisions and adjustment quality still need authentic evidence. The probe runs an OGDC daily request and a dated membership request for 2–6 November with a 45-second deadline, checks the documented OHLCV columns, dates and values, suppresses SDK output and stores no prices. [Data and quotes](https://docs.pypsx.com/pypsx-data-quotes/)

The SDK reads a key ID and secret. The authentication guide describes market data as exempt from a per-key cap but also advises polling below one request per second and documents 429 responses. The probe makes no application-level retries. The terms describe free public-library and paper access. Specific authenticated entitlements, historical retention, and recurring private ingestion rights need confirmation. Bulk redistribution requires permission and upstream rights remain relevant. No real data is displayed publicly. [Authentication and limits](https://docs.pypsx.com/authentication/) · [Provider terms](https://pypsx.com/terms)

## News proposal awaiting approval

Start with a rights and sample review of licensed PSX corporate announcements. They have the clearest issuer association and complement editorial news. PSX describes an end-of-day announcements offering through Deutsche Börse. Its portal shows dated disclosures and symbol search. Request delivery specifications, first-publication time and timezone, revision history, archive start, symbol coverage, quotas, pricing, and permission for private storage, feature extraction and public metadata display. No quote or rights grant has been obtained. [PSX announcement search](https://dps.psx.com.pk/announcements?type=psx) · [PSX product disclosure](https://dps.psx.com.pk/download/document/276093.pdf)

Reuters Connect is an alternative for editorial Pakistan, sector and macro coverage. It advertises an API, global archive and negotiated licensing. PSX issuer-level depth, accessible archive by plan, time fields, quotas, attribution rules and cost require a licensed sample and quote. A pilot should measure issuer-link precision and publication lag before considering display. Ranking influence requires later chronological validation and a news/no-news comparison. [Reuters Connect](https://reutersagency.com/content-delivery-platforms/reuters-connect/)

Decision requested for a future news pilot: pursue the PSX announcements specification first, reserve Reuters for editorial coverage, or defer both. No vendor is integrated or contacted. Phase 3 requires separate approval.


## Final checks

With PSX_TEST_POSTGRES=1, python -m pytest -q reported 20 passed and one Starlette test-client deprecation warning. This includes mocked SDK responses and real PostgreSQL quarantine, membership and isolation checks. Ruff, pip check, npm lint, TypeScript and the Next production build passed. Vitest reported two passing tests. The running /inventory page, membership endpoints and scripts/verify.ps1 passed HTTP checks.
