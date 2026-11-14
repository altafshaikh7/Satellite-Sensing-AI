$ErrorActionPreference = 'Stop'
$repo = Split-Path $PSScriptRoot -Parent
$python = Join-Path $repo '.venv\Scripts\python.exe'
& $python -m pip check
if ($LASTEXITCODE -ne 0) { throw 'pip check failed.' }
& $python -m pytest -q -s (Join-Path $repo 'tests\test_environment.py')
if ($LASTEXITCODE -ne 0) { throw 'Environment smoke tests failed.' }
