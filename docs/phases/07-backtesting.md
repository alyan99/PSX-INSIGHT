# Phase 7 backtesting

Phase 7 is in progress. From the backend directory, use the seeded demo database and run:

```powershell
$env:DATA_MODE='demo'
.\.venv\Scripts\python.exe -m app.backtest
```

The weekly baseline starts with PKR 10,000. After each decision session it selects the eligible member with the highest trailing five-session return, breaking ties by symbol. It simulates buying whole shares at the next opening price and selling at the fifth session close. The position is capped at 1% of the prior session volume and charged the screening defaults on both orders. Daily volume cannot confirm a fill at a particular instant. The simulation assumes no slippage or dividends.

The report includes each trade, a zero-interest cash benchmark, fee-adjusted return, period-end drawdown and a reproducibility fingerprint. Period-end drawdown can understate intraperiod losses. Missing exit execution leaves final equity unknown. Forecast maturation, model-version dashboards, ranking metrics and authentic index benchmarking remain open. Private simulation requires point-in-time evidence across the test period.
