# Phase 6 · Ranked alternatives

Open the [local screen](http://127.0.0.1:3000/screen). Each displayed company is a separate use of the full budget. Expand a card for its acquisition costs and historical evidence. Open company detail to focus on one result, then return to all alternatives. Detail navigation keeps form results in memory; a fresh navigation requires a fresh screen.

## Selection and evidence

POST /api/recommendations evaluates Phase 4 eligibility and affordability in one repeatable-read transaction. It reports the eligible count and returns at most five, preserving descending trailing return and the symbol tie-break. POST /api/candidates retains its full result contract. Shared-sector warnings group only the displayed alternatives using classification evidence available on the screen date. Unknown sectors are explicitly identified. Warnings have no effect on selection or order. Each result carries the evidence behind its qualification, minimum and maximum fee breakdowns, risk category, known filing revisions, available news and source/date. The price chart uses the same consecutive valid observations used for analysis. Its date slider supports keyboard inspection.

The ranking remains demo-momentum-v1. There is no approved predictive model, calibrated probability, authentic dividend feed or announcement feed. The separate Phase 5 shadow estimates are experimental. News coverage remains unavailable until a source is approved. Private eligibility remains subject to the Phase 2 evidence gates.

## Scenario method: historical-deciles-v1

For each selected company, use all complete overlapping windows of the selected horizon in its eligible price history. For window length H sessions, compute close[t]/close[t-H] minus one. With at least five windows, select nearest-rank 10th, 50th and 90th percentiles. Otherwise return no scenario estimates and explain the missing coverage. For the demo month there are 60 closes and 39 overlapping 21-session returns. These are dependent historical examples and do not establish probability coverage.

Apply each return to the latest close and round the hypothetical exit price to paisa, half up. Sell the maximum affordable whole-share quantity as one order. Apply the selected brokerage percentage/floor, fixed charge and other gross-value charge once on each side. Net proceeds equal gross sale value less exit fees. Profit/loss equals net proceeds less fee-inclusive purchase cost. Net return divides profit/loss by acquisition cost. Unspent cash is untouched. No taxes, dividends, slippage or extra broker rules are inferred.

## Verified example

PKR 1,000, minimum six shares, one month, Any risk, default fees: 100 eligible companies and five displayed. DEMO001 and DEMO004 share Utilities. DEMO005 has an unknown sector. DEMO001 buys 43 shares at PKR 22.81, costing PKR 985.83 including brokerage and leaving PKR 14.17. Its base exit at PKR 23.11 yields PKR 2.90 after sale fees. Even the lower historical percentile is positive in this rising fictional series. A separate flat-price test produced a loss equal to both orders' charges. No interval bounds future losses.

## Windows startup and checks

No migration or dependency change. Both services use the existing Phase 5 schema and the [native demo database](03-affordability.md). If that database is stopped, from the repository root run:

```powershell
Set-Location D:\PSX_insight
.\.local\pgsql\bin\pg_ctl.exe -D .local\phase1-check-db -l .local\postgres.log -o "-h 127.0.0.1 -p 55432" -w start
```

Start each server in its own terminal if stopped:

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

Verify with both services running:

```powershell
Set-Location D:\PSX_insight\backend
$env:PSX_TEST_POSTGRES='1'
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\ruff check .
Set-Location ..\frontend
npm.cmd test
npm.cmd run lint
npm.cmd run typecheck
npm.cmd run e2e
$body=@{budget='1000'; minimum_shares=6; timeframe='1 month'} | ConvertTo-Json
$r=Invoke-RestMethod http://127.0.0.1:3000/api/recommendations -Method Post -ContentType application/json -Body $body
$r.candidates | Select-Object rank,symbol,sector,max_shares,remaining
```

Observed on 29 November 2026: 61 backend tests passed with the existing Starlette warning after starting PostgreSQL. Two Vitest tests and three Edge workflows passed. Ruff, ESLint, TypeScript and npm.cmd run build passed. The Edge workflow exercised sector warnings, focused detail navigation, chart keyboard controls and agreement between displayed and API scenario amounts. Zero- and one-result fee boundaries passed. Phase 7 requires explicit approval.

