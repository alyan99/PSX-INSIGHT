# Phase 9 operations

The local services bind to loopback. API responses use no-store, screening accepts bounded requests (16 KiB), and the API enforces a shared per-process limit of six quote requests and 120 other API requests per minute. Health checks have a separate path. Restarting a worker resets its counters. External deployment needs independent access controls and HTTPS in Phase 10.

The GitHub workflow runs only with synthetic data and an ephemeral PostgreSQL instance. It checks tracked files and compiled browser JavaScript, audits pinned Python and npm dependencies, migrates and seeds the database, runs backend and frontend checks, and exercises Playwright in Edge. npm audit fails the workflow on high or critical findings. The backend audit checks the full pinned requirements list.

## Local jobs

Run commands in the backend directory with the environment indicated below. Each command uses the project virtual environment.

| Mode | Command | Schedule in the local Codex app |
|---|---|---|
| private | python -m app.jobs refresh | Weekdays at 19:00 Pakistan time |
| private and demo separately | python -m app.jobs mature | After the weekday refresh |
| demo | python -m app.jobs retrain | First day of each month at 20:00 Pakistan time |

Retraining preserves immutable versions and reuses identical results. Private training has no approved model. Maturation checks immutable forecasts and summarizes outcomes by version without changing issuance records. News ingestion awaits approval of a news source.

Each job writes its latest receipt atomically under .local/jobs. Inspect status, start and finish times and the result counts. A nonzero exit indicates failure or an overlapping invocation. If a process is interrupted, a running receipt can outlive the process; PostgreSQL releases its process lock when the connection closes. Restore the database or provider connection, check free disk space and retry the same command. Replayed imports deduplicate matching observations. Quarantined rows stay available for investigation. A successful receipt after retry confirms recovery. The machine must be awake and the local scheduler active for unattended dispatch.

Run python scripts/check_secrets.py from the repository root after a frontend build. The check reports paths only. Keep private environment files, provider records and job receipts outside Git.
