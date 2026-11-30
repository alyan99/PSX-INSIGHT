# PSX Investment Insights

Local PSX research dashboard with a reproducible fictional market and an isolated private database. The [Phase 2 runbook](docs/phases/02-data.md) covers data seeding, dated membership, the inventory API, provider verification and the news proposal. The private dashboard uses authenticated pyPSX daily prices and dated KSE-100 membership. Its inventory page can also request a timestamped OGDC quote. The local weekday refresh runs at 19:00 Pakistan time. On this machine, run `scripts/verify.ps1 -Mode private` to check the connected dashboard. The setup commands below describe the demo environment.

## First setup in PowerShell

Use Python 3.12, Node 24, npm, Git and Docker Desktop with a working Linux engine. The repository was initialized in an empty D: workspace. Docker uses its own machine-wide storage. If Docker Desktop reports a missing data disk, resolve its storage location before starting Compose.

```powershell
Set-Location D:\PSX_insight
New-Item -ItemType Directory -Force .local\tmp | Out-Null
$env:TEMP = "$PWD\.local\tmp"
$env:TMP = $env:TEMP
$env:PIP_CACHE_DIR = "$PWD\.local\pip-cache"
$env:npm_config_cache = "$PWD\.local\npm-cache"
py -3.12 -m venv backend\.venv
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
if (!(Test-Path backend\.env)) {
  backend\.venv\Scripts\python.exe -c "from pathlib import Path; import secrets; Path('backend/.env').write_text('POSTGRES_PASSWORD='+secrets.token_hex(32))"
}
Set-Location frontend
npm.cmd ci
```

## Start the database and API in terminal one

```powershell
Set-Location D:\PSX_insight
docker compose --env-file backend/.env up -d --wait
Set-Location backend
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m app.ingest
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

## Start the dashboard in terminal two

```powershell
Set-Location D:\PSX_insight\frontend
npm.cmd run dev
```

Open http://127.0.0.1:3000 and select Refresh status after starting the database. The server uses API_ORIGIN from frontend/.env.local if configured. FastAPI reads backend/.env. The database defaults to port 55432. Keep the generated password for the lifetime of the volume.

## Verify from terminal three

```powershell
Set-Location D:\PSX_insight\backend
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\python.exe -m alembic current
Invoke-RestMethod http://127.0.0.1:8000/health/live
Invoke-RestMethod http://127.0.0.1:8000/health/ready
Set-Location ..\frontend
npm.cmd test
npm.cmd run lint
npm.cmd run typecheck
npm.cmd run build
```

A migrated database produces HTTP 200 with status ready. A connection failure or missing revision produces HTTP 503. Stop the servers with Ctrl+C. To stop the database and retain its volume, run `docker compose --env-file backend/.env stop` from the repository root.

[Phase 1 verification](docs/phases/01-foundation.md)


[Investment form, fee assumptions and verification](docs/phases/03-affordability.md) · [Local affordability screen](http://127.0.0.1:3000/screen)

[Historical indicators, risk thresholds, ranking and evidence coverage](docs/phases/04-analysis.md)

[Phase 5 model evaluation, prediction API and Windows commands](docs/phases/05-models.md)

[Phase 6 ranked alternatives, fee-adjusted scenarios and verification](docs/phases/06-recommendations.md)

[Phases 1–6 audit and private daily importer instructions](docs/phases/01-06-audit.md)

[Phase 7 performance tracker and historical replay](docs/phases/07-backtesting.md)

[Phase 8 dashboard guide and interface verification](docs/phases/08-interface.md)

[Phase 9 checks, job monitoring and recovery](docs/phases/09-security-automation.md)
