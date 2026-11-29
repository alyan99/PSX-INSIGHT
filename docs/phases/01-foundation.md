# Phase 1 verification, 19 November 2026

The workspace was empty. Git initialized locally with no remote. The local stack uses Python 3.12.10, Node 24.19.0, Next.js 16.4.6, React 19.3.1 and PostgreSQL 17. The Windows dependency locks are backend/requirements.txt and frontend/package-lock.json. Next supports this Node runtime and PostgreSQL 17 is supported through 2029. [Next installation](https://nextjs.org/docs/app/getting-started/installation) · [PostgreSQL version policy](https://www.postgresql.org/support/versioning/)

| Check | Observed result |
| --- | --- |
| FastAPI process and dashboard production server | Both started on loopback |
| API GET /health/live | HTTP 200, live |
| API GET /health/ready with PostgreSQL offline | HTTP 503, unavailable |
| Dashboard with PostgreSQL offline | Served Online for the API and Unavailable for the database |
| Python unit tests | Both passed. Starlette emitted a deprecation warning for the HTTPX test transport |
| Ruff, ESLint 10 and TypeScript | Passed |
| Vitest and Next production build | Two tests passed and build succeeded |
| Dependency review | npm reported zero known vulnerabilities. PyPI returned no active advisories for 33 locked releases |
| Compose config --quiet with environment template | Passed |
| Docker engine | Linux engine unavailable. Saved data folder points to the absent D:\PSX-INSIGHT\.local\docker directory |

The initial Alembic revision establishes the version table. Readiness requires revision 0001_foundation. No market data or credentials from market providers are needed. The dashboard obtains both health results on the server, with a bounded timeout for each call. Refresh status requests a fresh page.

Run the PowerShell commands in the [project README](../../README.md). Once both services and the migrated database are up, run `powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\verify.ps1` from the project root to verify their communication. To include the database integration test, set `$env:PSX_TEST_POSTGRES='1'` before running pytest.

Phase 2 requires explicit approval after Phase 1 acceptance.


## Database and end-to-end result

The independent PostgreSQL 17.12 instance in .local/phase1-check-db passed the migration and live HTTP checks. Alembic reported 0001_foundation (head). With PSX_TEST_POSTGRES=1, pytest reported 3 passed with the test transport warning above. scripts/verify.ps1 verified both API endpoints and the production dashboard displaying Online and Ready.

Docker Desktop reported that it was already running but its Linux engine pipe was absent. The configured D: storage folder was missing. A separate 2,332,033,024-byte disk exists at C:\Users\CG\AppData\Local\Docker\wsl\disk\docker_data.vhdx. Its contents and relationship to the previous project are unknown. Compose startup remains an open Phase 1 check.

## Restart the verified native database on this machine

From D:\PSX_insight, use the following command when the verification database is stopped. Then follow the API and dashboard instructions in the README, skipping the Compose command. The current instance already has the migration.

```powershell
Set-Location D:\PSX_insight
.\.local\pgsql\bin\pg_ctl.exe -D .local\phase1-check-db -l .local\postgres.log -o "-h 127.0.0.1 -p 55432" -w start
```

Before verifying Compose, free port 55432 by stopping only the verification instance. This retains its data directory.

```powershell
Set-Location D:\PSX_insight
.\.local\pgsql\bin\pg_ctl.exe -D .local\phase1-check-db -m fast -w stop
```
