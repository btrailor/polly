#!/bin/zsh
# Wrapper to start the MLX Conductor Router server.
# Running mlx_lm.server directly under launchd causes the model loader to hang,
# so this script starts it as a detached background user process and exits.

set -euo pipefail

# Resolve the NAS root.
#
# /Volumes is root-owned on this machine, so a non-root process cannot create
# the mount point there. The share lives at $HOME/mnt/polly-workspace, which
# is the convention the rest of the toolchain uses. NAS_ROOT overrides both.
if [[ -n "${NAS_ROOT:-}" ]]; then
    :
elif [[ -d /Volumes/polly-workspace ]]; then
    NAS_ROOT="/Volumes/polly-workspace"
else
    NAS_ROOT="$HOME/mnt/polly-workspace"
fi

PORT=8889
HOST=127.0.0.1
MODEL=${NAS_ROOT}/models/syntaxis/conductor-router-v1/fused
PYTHON=/Users/brettgershon/.unsloth/studio/unsloth_studio/bin/python
LOG_DIR=/Users/brettgershon/.openclaw/workspace/main/syntaxis/finetuning/logs
STDOUT_LOG="${LOG_DIR}/conductor-router-server-${PORT}-stdout.log"
STDERR_LOG="${LOG_DIR}/conductor-router-server-${PORT}-stderr.log"

mkdir -p "${LOG_DIR}"

PID=$(lsof -t -Pi "${PORT}" -sTCP:LISTEN 2>/dev/null || true)
if [[ -n "${PID}" ]]; then
  echo "MLX Conductor Router server already running on port ${PORT} (pid ${PID})"
  exit 0
fi

export HOME=/Users/brettgershon
export USER=brettgershon
export PYTHONUNBUFFERED=1
export TOKENIZERS_PARALLELISM=false
export PATH=/Users/brettgershon/.unsloth/studio/unsloth_studio/bin:/opt/homebrew/bin:/opt/homebrew/sbin:/usr/bin:/bin:/usr/sbin:/sbin

nohup "${PYTHON}" -m mlx_lm server \
  --model "${MODEL}" \
  --host "${HOST}" \
  --port "${PORT}" \
  --log-level INFO \
  > "${STDOUT_LOG}" \
  2> "${STDERR_LOG}" &

SERVER_PID=$!
disown %1 2>/dev/null || true

# Wait briefly and confirm the port is listening
for i in {1..30}; do
  if lsof -t -Pi "${PORT}" -sTCP:LISTEN >/dev/null 2>&1; then
    echo "Started MLX Conductor Router server on http://${HOST}:${PORT}/v1 (pid ${SERVER_PID})"
    exit 0
  fi
  sleep 1
done

echo "ERROR: server did not bind to port ${PORT} within 30 seconds" >&2
exit 1
