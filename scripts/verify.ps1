param([ValidateSet('demo','private')][string]$Mode = 'demo')
$ErrorActionPreference = 'Stop'
$api = if ($Mode -eq 'private') { 'http://127.0.0.1:8001' } else { 'http://127.0.0.1:8000' }
if ((Invoke-RestMethod "$api/health/live").status -ne 'live') { throw 'Liveness failed' }
if ((Invoke-RestMethod "$api/health/ready").status -ne 'ready') { throw 'Database readiness failed' }
if ((Invoke-RestMethod "$api/api/data/status").mode -ne $Mode) { throw 'Unexpected database mode' }
$page = (Invoke-WebRequest 'http://127.0.0.1:3000' -UseBasicParsing).Content
$label = if ($Mode -eq 'private') { 'Private research database' } else { 'Demo Data' }
foreach ($expected in @($label, '<dd>Online</dd>', '<dd>Ready</dd>')) {
    if (!$page.Contains($expected)) { throw "Dashboard missing $expected" }
}
Write-Output "Verified $Mode API, database, and dashboard health."
