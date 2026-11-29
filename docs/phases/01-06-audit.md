# Phases 1–6 acceptance audit · 29 November 2026

| Phase | Rechecked result | Open dependency |
|---|---|---|
| 1 Foundation | All migrations applied from an empty PostgreSQL schema in a rolled-back transaction. Both existing databases reached 0006_classifications. Production web and API health passed. Compose configuration validated. | Docker Desktop's Linux engine pipe is absent. Its saved disk path is missing. Native PostgreSQL runtime verified. |
| 2 Ingestion | Added a private pyPSX daily-bar import command. PostgreSQL tests used isolated temporary tables and controlled SDK-shaped records to check first write, overlap replay, conflicts, invalid volume, failed attempts and database isolation. Demo replay gave 6,000 duplicates, zero inserts. | 30 November follow-up verified authentic OGDC daily prices and 100 unique KSE-100 members for 6 November. Operator confirmed private storage permission. The one-year import and dated-session private screen were verified. Original membership publication time remains unavailable. |
| 3 Screening | Exact-budget and fee boundaries passed; added dated Shariah evidence lookup. Both publication and verification must precede the cutoff. Missing, expired or conflicting evidence excludes the symbol. | No authoritative real classifications supplied; no data source added. |
| 4 Analysis | Indicator, missing-history, sector, filing revision and news timing tests passed. | Risk thresholds remain synthetic. Authentic fundamentals and news coverage are unavailable. |
| 5 ML | Training reproduced the previously recorded weekly version and its 100 synthetic shadow estimates. Immutability and leakage tests passed. Longer horizons still lack enough folds. | No authentic validation, probability calibration or measured news benefit. |
| 6 Recommendations | Edge verified fee boundaries, filters, five-result cap, chart inspection, detail navigation, sector warning and API/display agreement. | Public results are fictional. Private screening now uses stored closes and the corresponding dated roster. It ranks historical observations. |

## Operating the private daily importer

Keep keys in the ignored backend/.env.private or private process environment. After starting the private database, run the following in PowerShell:

```powershell
Set-Location D:\PSX_insight\backend
$env:DATA_MODE='private'
.\.venv\Scripts\python -m alembic upgrade head
.\.venv\Scripts\python -m app.provider_probe
```

Confirm the probe succeeds, confirm the account's permitted collection and retention for the intended use, and verify currency, adjustment and date semantics for the response. Only then run:

```powershell
.\.venv\Scripts\python -m app.private_prices OGDC --start 2026-11-02 --end 2026-11-06 --private-storage-approved
```

The flag records the operator's acknowledgement for this invocation; it does not confer a license. This local command consumes daily unadjusted PKR bars from the pinned core SDK. It requests one symbol in an inclusive window up to 31 days, enforces a 45-second SDK deadline, records attempts and serializes writes. Omitting start uses a four-calendar-day lookback from the last stored date, or five days ending on the requested end for a new symbol. If a long gap exceeds the limit, advance in explicit windows. Empty or unordered batches fail. Malformed rows and conflicting revisions are quarantined. Source identity includes provider, SDK version, frequency and adjustment policy. The date label must be a timezone-naive daily date. A stored symbol does not establish membership or eligibility. The original 29 November audit preceded the authenticated import. [SDK data contract](https://docs.pypsx.com/pypsx-data-quotes/) · [Terms](https://pypsx.com/terms)

## Verification

70 backend tests passed with PSX_TEST_POSTGRES=1 (one existing Starlette test-client deprecation warning); Ruff and pip check passed. Two Vitest tests, ESLint, TypeScript, the production build and three Edge workflows passed. scripts/verify.ps1 confirmed UI-to-API communication. At the 29 November baseline the private database was ready and empty. Database mode checks and application gates remain enabled. See each phase runbook for startup and reproduction commands.


## 30 November follow-up

The dashboard and private API agreed on the 27 November research session. The PKR 10,000 one-month example returned five of 98 eligible companies. The one-year screen still lacks the required 253 consecutive closes. Private coverage includes the imported session roster and does not establish earlier index membership for backtests. The local weekday refresh is configured; its manual replay succeeded. There is no automatic age-based deletion of older prices.

Fresh checks passed for 70 PostgreSQL-enabled backend tests, Python lint and dependency consistency, two frontend tests, frontend lint, TypeScript compilation and the production build. Phase 7 backtesting, Phase 8 interface polish, Phase 9 hardening and Phase 10 deployment remain roadmap work.
