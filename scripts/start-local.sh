#!/bin/sh
# Local Linux workstation only. Never listen on a public interface.
set -eu
umask 077
cd "$(dirname "$0")/.."
device=${1:-cpu}
port=${2:-8000}
case "$device" in
  cpu) python=.venv/bin/python ;;
  cuda) python=.cache/gpu-env/bin/python ;;
  *) echo 'Usage: sh scripts/start-local.sh [cpu|cuda] [port]' >&2; exit 2 ;;
esac
[ -x "$python" ] || { echo "Missing $python. Provision a separate Linux environment first." >&2; exit 1; }
[ -f secrets/local.json ] || { echo 'Initialize a private Linux configuration with python -m backend.app.local init before starting.' >&2; exit 1; }
[ -f apps/web/out/index.html ] || { echo 'Build the frontend first.' >&2; exit 1; }
if [ "$device" = cuda ]; then
  "$python" -c 'import torch,sys; sys.exit(0 if torch.cuda.is_available() and torch.__version__=="2.9.1+cu126" else 1)' || {
    echo 'CUDA unavailable or incompatible. Select cpu explicitly.' >&2; exit 1;
  }
fi
export SATQUERY_DEVICE="$device" SATQUERY_CD_TILING=1 HF_HUB_OFFLINE=1
# On headless machines a URL handler can echo a launch ticket to stderr.
# In bearer-only mode no browser ticket is generated.
case "${SATQUERY_OPEN_BROWSER:-auto}" in
  1) set -- --open-browser ;;
  0) set -- ;;
  auto)
    set --
    if [ -z "${WSL_DISTRO_NAME:-}" ] && [ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]; then
      set -- --open-browser
    fi ;;
  *) echo 'SATQUERY_OPEN_BROWSER must be auto, 0 or 1.' >&2; exit 2 ;;
esac
exec "$python" -m backend.app.local serve --port "$port" "$@"
