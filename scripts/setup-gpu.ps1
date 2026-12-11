param()
$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
$productionPython = Join-Path $repoRoot '.venv\Scripts\python.exe'
$gpuDirectory = Join-Path $repoRoot '.cache\gpu-env'
$gpuPython = Join-Path $gpuDirectory 'Scripts\python.exe'
if (-not (Test-Path -LiteralPath $productionPython)) { throw 'Working project Python is required.' }
if (-not (Test-Path -LiteralPath $gpuDirectory)) {
    & $productionPython -m venv $gpuDirectory
    if ($LASTEXITCODE -ne 0) { throw 'GPU environment creation failed.' }
}
# Never clear or repair an existing environment by deleting it.
& $gpuPython -c "import sys; assert sys.version_info[:2] == (3,12)"
if ($LASTEXITCODE -ne 0) { throw 'Existing GPU interpreter is unusable; preserve it and choose a new isolated path.' }
$lock = Join-Path $repoRoot 'requirements-inference-gpu.lock.txt'
& $gpuPython -m pip install --only-binary=:all: --index-url https://download.pytorch.org/whl/cu126 'torch==2.9.1+cu126'
if ($LASTEXITCODE -ne 0) { throw 'Official CUDA PyTorch installation failed.' }
# The installed CUDA version satisfies the exact lock; remaining packages use PyPI.
& $gpuPython -m pip install --only-binary=:all: -r $lock
if ($LASTEXITCODE -ne 0) { throw 'GPU dependency installation failed.' }
& $gpuPython -m pip check
if ($LASTEXITCODE -ne 0) { throw 'GPU dependency check failed.' }
& $gpuPython -c "import torch; assert torch.cuda.is_available(), 'CUDA unavailable'; x=torch.ones(16,device='cuda'); assert float((x*x).sum())==16; print(torch.__version__,torch.cuda.get_device_name(0))"
if ($LASTEXITCODE -ne 0) { throw 'CUDA execution verification failed; no CPU fallback claimed.' }
Write-Output 'Isolated GPU smoke passed. Production launcher/registry still use the original CPU environment.'
