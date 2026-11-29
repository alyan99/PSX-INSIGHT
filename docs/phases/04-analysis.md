# Phase 4 · Historical analysis

Open [the local screen](http://127.0.0.1:3000/screen), enter PKR 10,000, choose one month and expand a result. The fictional market uses the 27 March 2026 end-of-day cutoff. All eligible, individually affordable alternatives appear in descending trailing-return order. Symbols break ties. Risk selection is an exact category filter. Fees, fictional filings, sectors and news apply no ranking weights. The demo closes are unadjusted. Rankings describe historical price movement and have no validated forecast performance.

## Signals and coverage

| Selected timeframe | Return intervals | Minimum consecutive closes |
|---|---:|---:|
| 1 week | 5 | 34 |
| 1 month | 21 | 34 |
| 3 months | 63 | 64 |
| 6 months | 126 | 127 |
| 1 year | 252 | 253 |

These are research windows in sessions. Only the fictional Monday–Friday calendar is implemented. The query reads bars through the decision date. It checks currency, source, OHLC bounds and rejection diagnostics, then walks backward from the latest day. A missing or quarantined weekday ends the usable history. The screen requires a positive-volume observation on the decision date. Long horizons honestly return empty on this 60-day fixture.

* SMA uses the latest N closes. EMA is seeded with the first N-close mean and uses smoothing 2/(N+1) across the available consecutive series.
* RSI uses Wilder's 14-change smoothing. A flat series returns 50. A rise-only series returns 100. MACD subtracts the 26-session EMA from the aligned 12-session EMA. Its signal is a 9-period EMA of MACD and its histogram is the difference. This requires at least 34 closes. [RSI reference](https://www.fidelity.com/learning-center/trading-investing/technical-analysis/technical-indicator-guide/RSI)
* Momentum is the latest close minus the close N sessions earlier. Historical return is their price ratio minus one. Rate of change expresses it in percentage points. Screen ordering uses the unrounded historical return.
* Annual volatility is the sample standard deviation of N simple daily returns times √252. Downside deviation is the root mean square of negative returns, with positive observations contributing zero, times √252. Maximum drawdown is the greatest peak-to-subsequent-close loss within N+1 closes.
* Liquidity uses average daily close times share volume over N sessions as a turnover proxy in PKR. Volume change compares the latest volume with the preceding N-session mean. A zero denominator yields unavailable.
* Floating point is used for descriptive indicators. All acquisition costs retain Phase 3 Decimal arithmetic.

## Demo risk thresholds (v1)

| Measure | High trigger | Medium trigger |
|---|---:|---:|
| Annual volatility | ≥40% | ≥20% |
| Maximum drawdown | ≥25% | ≥10% |
| Mean daily turnover | <PKR 250,000 | <PKR 1,000,000 |

Use High if any high trigger applies, otherwise Medium if any medium trigger applies, otherwise Low. These provisional thresholds describe observed market risk. Company financial risk, execution impact and authentic calibration remain unavailable. No category guarantees safety.

A replay with PKR 10,000, one share, the one-month window and Any risk yielded the following results:

| Synthetic cutoff | Low | Medium | High |
|---|---:|---:|---:|
| 6 Feb 2026 (insufficient history) | 0 | 0 | 0 |
| 27 Feb 2026 | 41 | 56 | 3 |
| 27 Mar 2026 | 48 | 50 | 2 |

The fixture systematically rises. Turnover explains its category differences. For example DEMO001 ranked first on 27 March with a 1.288% trailing return, yet its turnover of approximately PKR 228,314 triggered High risk. Tests additionally exercise flat and declining prices. This evidence checks calculation and rule behavior only.

## Evidence availability

Revision 0003_evidence introduces dated sector classifications and versioned financial observations. The demo seed provides fictional revenue in millions of PKR for the period ending 31 December 2025. The original fictional publication is 2 February 2026 and the revision is 16 March. Eighty fictional companies have sector and revenue evidence. Every fifth has neither. Eligible filings must end and be published by the cutoff. Ambiguous sector evidence resolves to unknown. No earnings, valuation, Shariah or authentic classification is inferred. The fixture uses its documented simulated publication clock.

Revision 0004_news stores headline metadata, publisher, HTTPS reference, story identity, publication/update/ingestion timestamps, revisions, verification state and linking evidence. The preparation function strips tracking parameters, accepts exact unambiguous supplied issuer identifiers for company stories, and leaves sector/macro or ambiguous links unassigned. It accepts publisher-supplied common origin IDs for syndication. Revisions are selected as known at cutoff before filtering verification and deduplicating. Tests use controlled metadata inside rolled-back transactions. Article text is never collected. The allowlist is empty, and no article enters ranking. Real delivery fields, licensing, provenance and historical coverage require vendor approval and a permitted sample. See the [Phase 2 news proposal](02-data.md).

The private database has the same schema and remains empty of market and filing evidence. Private eligibility remains gated on the outstanding Phase 2 checks. No credentials or additional paid sources are required for the demo.

## Windows startup and verification

For an existing checkout with local PostgreSQL running, open two PowerShell terminals. For a stopped native database see the [database startup command](03-affordability.md). For dependency installation see the [README](../../README.md).

```powershell
Set-Location D:\PSX_insight\backend
$env:DATA_MODE='demo'
.\.venv\Scripts\python -m alembic upgrade head
.\.venv\Scripts\python -m app.ingest --start 2026-01-05
.\.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

```powershell
Set-Location D:\PSX_insight\frontend
$env:DATA_MODE='demo'
npm.cmd run dev
```

Verification on 19 November 2026:

```powershell
Set-Location D:\PSX_insight\backend
$env:DATA_MODE='demo'
$env:PSX_TEST_POSTGRES='1'
.\.venv\Scripts\ruff check .
.\.venv\Scripts\python -m pytest -q
Set-Location ..\frontend
npm.cmd run lint
npm.cmd run typecheck
npm.cmd test
npm.cmd run build
npm.cmd run e2e
```

The production servers were started before the Edge checks. Ruff, ESLint, TypeScript and the production build passed. Pytest reported 54 passed with one existing Starlette warning. Vitest reported 2 passed. Both Playwright workflows passed. Coverage includes fee boundaries, analytical reference vectors, threshold inclusivity, missing sessions, future-bar exclusion, publication revisions, news timing and syndication, and real browser filtering. Both local PostgreSQL clusters migrated to 0004_news.

Phase 5 requires explicit approval. Authentic risk validation, fundamentals and news remain open external dependencies. Phase 1 Docker runtime verification remains open.

