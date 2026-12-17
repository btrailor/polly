#!/bin/bash
# Conductor Router v2 training monitor.
#
# Reports the state of the long-running v2 retrain:
#   - which pipeline step it is on
#   - the current iteration and loss
#   - whether the training process is still alive
#
# Exits 0 always: this is a monitor, not a gate. The alert sink only
# fires on failure, so a clean run stays quiet.
#
# Cron: every 15 minutes, delivery none (read on demand).

set -uo pipefail

FINETUNING="/Users/brettgershon/.openclaw/workspace/main/syntaxis/finetuning"
NAS_ROOT="$HOME/mnt/polly-workspace"
OUT="$NAS_ROOT/models/syntaxis/conductor-router-v2"
RUN_LOG="$(ls -t "$FINETUNING"/logs/retrain-v2-run-*.log 2>/dev/null | head -1)"
TRAIN_LOG="$(ls -t "$FINETUNING"/logs/retrain-router-v2-*.log 2>/dev/null | head -1)"

if [ -z "$RUN_LOG" ]; then
  echo "conductor-router-v2: no run log found -- the pipeline was never started."
  exit 1
fi

STEP="$(grep -oE 'Step [0-9]+/10: .*' "$RUN_LOG" | tail -1)"
# The MLX progress bar writes carriage returns AND ANSI colour escape
# codes, so the iteration rows look like:
#   "  \e[38;5;244m  20 \e[0m  \e[1;32m0.436 ▼\e[0m  10  1.3k"
# Strip both before parsing, or the line never matches a plain pattern.
ITER_LINE="$(tr '\r' '\n' < "$TRAIN_LOG" 2>/dev/null \
  | sed 's/\x1b\[[0-9;]*m//g' \
  | grep -E '^[[:space:]]+[0-9]+[[:space:]]+[0-9]' \
  | tail -1)"
ITER="$(echo "$ITER_LINE" | awk '{print $1}')"
LOSS="$(echo "$ITER_LINE" | awk '{print $2}')"

ALIVE="no"
pgrep -f "mlx_lm.lora" >/dev/null 2>&1 && ALIVE="yes"
PIPE_ALIVE="no"
pgrep -f "retrain_router.sh" >/dev/null 2>&1 && PIPE_ALIVE="yes"

ADAPTER="no"
[ -f "$OUT/adapter/adapters.safetensors" ] && ADAPTER="yes"
FUSED="no"
[ -d "$OUT/fused" ] && [ -n "$(ls -A "$OUT/fused" 2>/dev/null)" ] && FUSED="yes"
GGUF="no"
[ -n "$(ls "$OUT"/gguf/*.gguf 2>/dev/null)" ] && GGUF="yes"

# The pipeline finished if the fused model exists and the process is gone.
DONE="no"
if [ "$FUSED" = "yes" ] && [ "$PIPE_ALIVE" = "no" ]; then
  DONE="yes"
fi

echo "conductor-router-v2"
echo "  step        : ${STEP:-unknown}"
echo "  iteration   : ${ITER:-n/a}   loss ${LOSS:-n/a}"
echo "  training    : ${ALIVE}   pipeline: ${PIPE_ALIVE}"
echo "  artifacts   : adapter=${ADAPTER} fused=${FUSED} gguf=${GGUF}"
echo "  done        : ${DONE}"

# Fail loudly if the pipeline died before producing anything.
if [ "$PIPE_ALIVE" = "no" ] && [ "$DONE" = "no" ] && [ "$FUSED" = "no" ]; then
  echo "  ERROR: the pipeline is not running and produced no fused model."
  exit 1
fi

exit 0
