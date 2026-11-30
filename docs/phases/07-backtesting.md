# Phase 7 backtesting

The demo and private environments expose separate performance reports. From the backend directory, use the seeded demo database and run:

```powershell
$env:DATA_MODE='demo'
.\.venv\Scripts\python.exe -m app.backtest
```

The weekly baseline starts with PKR 10,000. After each decision session it selects the eligible member with the highest trailing five-session return, breaking ties by symbol. It simulates buying whole shares at the next opening price and selling at the fifth session close. The position is capped at 1% of the prior session volume and charged the screening defaults on both orders. Daily volume cannot confirm a fill at a particular instant. The simulation assumes no slippage or dividends.

The report includes each trade, a zero-interest cash benchmark, fee-adjusted return, period-end drawdown and a reproducibility fingerprint. Period-end drawdown can understate intraperiod losses. Missing exit execution leaves final equity unknown. The private historical replay and version tracker are described below.

## Performance tracker and private archive

Open /performance on the local dashboard. The version and horizon tracker reads immutable forecasts and keeps late-issued, pending and unscorable forecasts visible. Only timely forecasts with both undisputed closes and a completed target date enter accuracy, absolute error and zero-return baseline metrics. Forecast scoring measures gross returns. The trading simulation accounts for whole shares and order fees separately. News and probability statistics require supporting evidence.

Private mode now has a separate retrospective baseline. In the backend directory with DATA_MODE=private, run these modules in order:

```powershell
.\.venv\Scripts\python -m app.private_year --private-storage-approved --historical-rosters
.\.venv\Scripts\python -m app.archive_backtest
```

The backfill uses a dated KSE-100 archive response for each five-session decision and fetches history for roster members absent from local price storage. A missing or ambiguous roster stops the run. Each selection uses the trailing six session closes and the dated roster. The original release timestamps and historical price vintages are unknown. Treat results as retrospective research on the available archive. The strategy uses unadjusted prices, and corporate actions, taxes and slippage can change results. Benchmark performance uses the first simulated entry session index open through the final exit session close. Weekly realized rank uses only eligible stocks with both outcome prices. Drawdown uses period-end equity. The report stays under the ignored .local directory and is replaced only after a successful run. Rebuild it to include new periods.
