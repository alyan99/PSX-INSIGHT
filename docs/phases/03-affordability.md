# Phase 3 · Investment inputs and affordability

Open /screen from the research workspace. Every candidate receives the entire budget independently. Candidates are alphabetical. Each result expands to show the requested and maximum purchase, fees, and cash remaining after the maximum purchase. The timeframe is carried through to the results for later analysis. No recommendation rank, forecast or user history is created.

## Eligibility

Demo uses the fixture's last trading date, 27 March 2026. The decision timestamp of 23:59 Karachi time is a synthetic end-of-day cutoff. Within one repeatable-read transaction the API requires the persisted demo identity, one verified published DEMO-100 snapshot effective on the date, a matching member company, and a fictional PKR bar for the exact day. The closing price must be between PKR 0.01 and 10 million, respect OHLC bounds, and have positive volume. Known conflicts for the day exclude the observation. Positive volume is an initial availability gate. Liquidity evaluation, risk classification and horizon-specific analysis belong to subsequent phases.

Private mode evaluates dated KSE-100 evidence at request time. Missing verified membership returns zero candidates. Authentic price screening remains disabled pending Phase 2 provenance and freshness verification. Risk preferences other than Any strictly require verified matching classifications. Shariah-only requires verified compliance. Both return zero with a reason while evidence is unavailable.

## Inputs and acquisition charges

| Input | Accepted values |
|---|---|
| PKR budget | 0.01 through 1,000,000,000, up to two decimal places |
| Minimum shares | JSON integer, 1 through 10,000,000 |
| Timeframe | 1 week, 1 month, 3 months, 6 months or 1 year |
| Risk | Any (default), Low, Medium or High |
| Shariah-only | Boolean, default false |
| Percentage charges | 0 through 10 percentage points each, up to four decimal places |
| Minimum brokerage and fixed charge | PKR 0 through 1,000,000 each, up to two decimal places |

Limits are application input bounds. Fee defaults are illustrative engineering assumptions: brokerage 0.15% of gross with a PKR 5 floor per order, zero fixed charge and zero other percentage charge. Use a broker's actual schedule for custom inputs. The other percentage applies once to gross share value. The minimum replaces brokerage below the floor. Fixed charges apply once. Tax schedules, exit charges and forecasts are outside this acquisition estimate.

All cost arithmetic uses Decimal and PostgreSQL NUMERIC prices. Gross, brokerage and other percentage charges are each rounded to paisa using ROUND_HALF_UP. The total sums the rounded components. The minimum qualifies when its total is less than or equal to the budget. A binary search finds the highest affordable whole quantity using the same cost function. API money values are decimal strings. Budgets go in the POST body. The route returns no-store responses and performs no database writes.

## Local startup on the existing Windows checkout

The demo database must be running on port 55432. For the existing native cluster, if stopped, run the following from D:\PSX_insight:

```powershell
.\.local\pgsql\bin\pg_ctl.exe -D .local\phase1-check-db -l .local\postgres.log -o "-h 127.0.0.1 -p 55432" -w start
```

Use two terminals when the servers are stopped. Fresh checkout dependency and Compose setup are in the [README](../../README.md).

```powershell
Set-Location D:\PSX_insight\backend
$env:DATA_MODE = 'demo'
.\.venv\Scripts\python -m alembic upgrade head
.\.venv\Scripts\python -m app.ingest --start 2026-01-05
.\.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

```powershell
Set-Location D:\PSX_insight\frontend
$env:DATA_MODE = 'demo'
npm.cmd ci --cache ..\.local\npm-cache
npm.cmd run dev
```

Open http://127.0.0.1:3000/screen. With both services running, submit a boundary case through the same route used by the browser:

```powershell
$body = @{budget='141.86'; minimum_shares=6; timeframe='1 month'} | ConvertTo-Json
$result = Invoke-RestMethod http://127.0.0.1:3000/api/candidates -Method Post -ContentType application/json -Body $body
$result.candidates | Select-Object symbol,minimum_cost,max_shares,remaining
```

Expected: DEMO001, PKR 141.86, six shares, zero remaining. Reduce the budget by one paisa to see the empty state. With a large budget each qualifying company appears once.

## Verification on 19 November 2026

| Command | Result |
|---|---|
| Backend: PSX_TEST_POSTGRES=1, python -m pytest -q | 42 passed, including exact-budget and fractional rounding, fee components, exhaustive maximum-share comparisons, invalid inputs and PostgreSQL eligibility. One existing Starlette deprecation warning |
| Backend: ruff check . | Passed |
| Frontend: npm.cmd test | Two Vitest tests passed |
| Frontend: npm.cmd run lint, npm.cmd run typecheck, npm.cmd run build | Passed |
| Frontend: npm.cmd run e2e | One Playwright workflow in Microsoft Edge using live app, API and seeded demo database |
| Private API against separate private PostgreSQL cluster | HTTP 200, zero candidates, missing verified snapshot explanation |

Database revision remains 0002_inventory. Phase 2's credential, dated authentic membership, rights and Docker runtime checks remain open. Next phase requires approval.

