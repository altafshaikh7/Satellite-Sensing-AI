$ErrorActionPreference = 'Stop'
$repo = Split-Path $PSScriptRoot -Parent
$python = Join-Path $repo '.venv\Scripts\python.exe'
if (!(Test-Path $python)) { throw 'Run setup-environment.ps1 first.' }
& $python -m pip install --only-binary=:all: -r (Join-Path $repo 'requirements.lock.txt')
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }
& $python -m pip check
if ($LASTEXITCODE -ne 0) { throw 'Dependency compatibility check failed.' }
