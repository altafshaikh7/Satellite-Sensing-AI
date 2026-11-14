param()
$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $repoRoot
$projectPython = Join-Path $repoRoot '.venv\Scripts\python.exe'
$toolsPython = Join-Path $repoRoot '.cache\kaggle-tools\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $toolsPython)) {
    & $projectPython -m venv (Join-Path $repoRoot '.cache\kaggle-tools')
    if ($LASTEXITCODE -ne 0) { throw 'Isolated Kaggle environment creation failed.' }
}
& $toolsPython -m pip install -r (Join-Path $repoRoot 'training\kaggle-tools.lock.txt')
if ($LASTEXITCODE -ne 0) { throw 'Kaggle dependency installation failed.' }
& $toolsPython -m pip check
if ($LASTEXITCODE -ne 0) { throw 'Kaggle dependency verification failed.' }
Write-Output 'Kaggle tools are isolated. Configure credentials privately; see docs/TRAINING_WORKFLOWS.md. No training has been submitted.'
