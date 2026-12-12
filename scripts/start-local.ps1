param([int]$Port = 8000, [ValidateSet('cpu','cuda')][string]$Device = 'cpu')
$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $repoRoot
$projectPython = Join-Path $repoRoot '.venv\Scripts\python.exe'
$env:SATQUERY_DEVICE = $Device
$env:SATQUERY_CD_TILING = '1'
if ($Device -eq 'cuda') {
    $projectPython = Join-Path $repoRoot '.cache/gpu-env/Scripts/python.exe'
    & $projectPython -c "import torch,sys; sys.exit(0 if torch.cuda.is_available() and torch.__version__=='2.9.1+cu126' else 1)"
    if ($LASTEXITCODE -ne 0) { throw 'CUDA unavailable. Relaunch with -Device cpu.' }
}
if (-not (Test-Path -LiteralPath (Join-Path $repoRoot 'secrets\local.json'))) {
    & $projectPython -m backend.app.local init
    if ($LASTEXITCODE -ne 0) { throw 'Local configuration failed.' }
}
& $projectPython -m backend.app.local serve --port $Port --open-browser
