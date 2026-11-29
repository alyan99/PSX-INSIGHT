$ErrorActionPreference = 'Stop'
$api = 'http://127.0.0.1:8000'
if ((Invoke-RestMethod "$api/health/live").status -ne 'live') { throw 'Liveness failed' }
if ((Invoke-RestMethod "$api/health/ready").status -ne 'ready') { throw 'Database readiness failed' }
$page = (Invoke-WebRequest 'http://127.0.0.1:3000' -UseBasicParsing).Content
foreach ($expected in @('Demo Data', '<dd>Online</dd>', '<dd>Ready</dd>')) {
    if (!$page.Contains($expected)) { throw "Dashboard missing $expected" }
}
Write-Output 'Verified live API, migrated PostgreSQL database, and dashboard health display.'

