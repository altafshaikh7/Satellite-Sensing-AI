param([string]$UvExecutable = 'uv')
$ErrorActionPreference = 'Stop'
$repo = Split-Path $PSScriptRoot -Parent
$env:UV_CACHE_DIR = Join-Path $repo '.cache\uv'
$env:UV_PYTHON_INSTALL_DIR = Join-Path $repo '.python'
$base = Join-Path $repo '.python\cpython-3.12.14-windows-x86_64-none\python.exe'
if (!(Test-Path $base)) {
    & $UvExecutable python install 3.12.14 --no-bin
    if ($LASTEXITCODE -ne 0) { throw 'Python download failed.' }
}
$python = Join-Path $repo '.venv\Scripts\python.exe'
if (!(Test-Path $python)) {
    & $base -m venv (Join-Path $repo '.venv')
    if ($LASTEXITCODE -ne 0) { throw 'venv creation failed.' }
}
& $python -c 'import sys; assert sys.version_info[:3] == (3,12,14); assert sys.prefix != sys.base_prefix'
if ($LASTEXITCODE -ne 0) { throw 'Unexpected virtual environment.' }
& $python -m pip --version
if ($LASTEXITCODE -ne 0) { throw 'Virtual environment pip unavailable.' }
