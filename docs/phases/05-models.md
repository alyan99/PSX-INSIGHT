# Phase 5 · Chronological model research

The local read-only [model registry](http://127.0.0.1:8000/api/research/models) contains synthetic research results. The Phase 4 screen continues to rank by historical return. The separate private registry is empty. System runs have no personal budget, profile or request history.

## Dataset and decisions

Model dates use the fictional Monday–Friday calendar. A decision is made at 23:59 Asia/Karachi after the fictional daily close. The target is the fractional gross change in closing price from that date to the close 5, 21, 63, 126 or 252 fictional sessions later. It ignores fees and cash dividends. It is a price research target, not an execution simulation. Missing target observations stay unlabeled. Forecasts store a synthetic decision timestamp and a distinct actual database issuance timestamp. No authentic forecasts or live forward performance have been established.

Features use six consecutive positive-volume, valid fictional bars: one-day return, five-day return, sample volatility of five daily returns and latest volume relative to the preceding five-day mean. Price-only features avoid introducing missing filings. Membership must be published, effective and verified as known on the decision date. Conflicts are excluded from inputs if known at decision time and from target closes if known at the target close. This assumes the frozen generator's prices are available on their trading dates. Authentic market data requires independent availability, calendar, adjustment and permission evidence.

Migration 0005_models adds append-only membership decisions. The original fictional snapshot uses simulated publication time for the initial verification; authentic historical backfill uses the available import/verification timestamp. A verification flag change records a new event on the database clock. Historical membership uses the latest decision known at the cutoff. Rejection diagnostics are joined to their import completion time (or attempt time if completion is missing). Regression tests replay a screen and its feature dataset before and after a later conflict.

## Training, comparison and artifacts

Use up to four evaluation dates from the end of the labeled series, spaced by a full horizon. Keep each date's entire cross-section together. Fit on an expanding window with at least five distinct training decision dates. Every training label must end strictly before the evaluation decision. Earlier qualifying folds are validation; the final fold is held out. Fit a new StandardScaler and ridge regression on each training fold. Ridge uses fixed alpha 1 and deterministic SVD; there is no randomized search. Baselines predict zero return or linearly extrapolate the last five-session return. Every eligible fold records sample counts, cutoff, MAE, direction agreement, rank correlation where defined and observed downside count.

The candidate needs at least three folds and strictly lower MAE than both baselines on every fold, including holdout, to issue simulated shadow estimates. Insufficient folds and failed comparisons are recorded. Production promotion is disabled for the fixture. The candidate uses no probability head; calibration metrics are unavailable. Where approved time-stamped linked news exists in train and evaluation, the ablation path fits the same ridge with an added visible-story count on identical rows. Controlled tests exercise the paired path. No approved news observations exist here, so incremental news performance cannot be measured. No news metric affects promotion or rankings. Real news evaluation will also require vendor coverage, revision and cross-split syndication checks.

The database stores model coefficients, intercept, scaler mean/scale, method, feature order, dependency version, training cutoff, a hash of ordered observations/features/labels and all fold reports. The run ID hashes the method, horizon, dataset and evaluation artifact. An accepted shadow candidate refits on labels ending before the final fixture decision. Each original record links the model version, symbol, input vector, decision time, target day, actual issuance time and predicted fractional return. Version joins supply horizon, features, data version and method. Database triggers reject update/delete/truncate. Uniqueness and one transaction make repeated runs idempotent.

## Observed on 29 November 2026

| Horizon | Walk-forward dates | Simulated estimates |
|---|---:|---:|
| 1 week | 4 (3 validation, 1 holdout) | 100 |
| 1 month | 1 | 0 |
| 3 months, 6 months, 1 year | 0 | 0 |

The weekly holdout was the 20 March decision with 100 symbols. Training had 4,400 rows with labels through 19 March. Mean absolute error in fractional return units was 0.0000007625 for ridge, 0.0000018054 for momentum and 0.00119281 for zero. There were zero negative holdout returns. Companies share deterministic price paths and the same dates. These observations provide no authentic downside, bear-regime, calibration or profitability evidence. The 100 estimates simulate the 27 March decision targeting 3 April, beyond the fixture's last available outcome. Maturation and a forward-performance dashboard belong to Phase 7.

## Monthly retraining design

Run a candidate approximately monthly only when a new permitted, versioned snapshot has matured labels. Freeze the input evidence and cutoff, run purged fold comparisons, retain all reports and preserve the previous artifact for rollback. Repeating the same snapshot leaves the original issuance intact. Authentic promotion requires a separately validated calendar, membership history, outcome data and a predefined evaluation across multiple market regimes. A synthetic pass cannot authorize it. Scheduler deployment is a later phase.

## Windows instructions

Use the [foundation setup](../../README.md) and the [native PostgreSQL startup instructions](03-affordability.md). Stop any previous API process in its own terminal before starting a new one. From a PowerShell terminal:

```powershell
Set-Location D:\PSX_insight\backend
$env:DATA_MODE='demo'
.\.venv\Scripts\python -m pip install -r requirements.txt --cache-dir ..\.local\pip-cache
.\.venv\Scripts\python -m alembic upgrade head
.\.venv\Scripts\python -m app.ingest --start 2026-01-05
.\.venv\Scripts\python -m app.modeling
$env:PSX_TEST_POSTGRES='1'
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\ruff check .
.\.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In another PowerShell terminal:

```powershell
$registry=Invoke-RestMethod http://127.0.0.1:8000/api/research/models
$weekly=$registry.models | Where-Object horizon -eq '1 week' | Select-Object -First 1
$weekly.report.folds | Select-Object day,split,train_samples,train_last_label
$url='http://127.0.0.1:8000/api/research/predictions?version=' + $weekly.version
(Invoke-RestMethod $url).predictions.Count
(Invoke-RestMethod ($url + '&symbol=DEMO001')).predictions
```

Both native PostgreSQL clusters migrated to 0005_models. The backend suite reported 58 passed with one pre-existing Starlette warning. Ruff and pip check passed. Private readiness and the empty private registry were verified. Outstanding external dependencies include authentic data/rights, dated membership, an approved news source and Docker engine verification.

