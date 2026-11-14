param([int]$Port = 8000)
$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $repoRoot
$projectPython = Join-Path $repoRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath (Join-Path $repoRoot 'secrets\local.json'))) {
    & $projectPython -m backend.app.local init
    if ($LASTEXITCODE -ne 0) { throw 'Local configuration failed.' }
}
& $projectPython -m backend.app.local serve --port $Port --open-browser
