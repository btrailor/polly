#!/bin/zsh
# Launch train_conductor_router.py in a detached screen session so the long
# CPU training job survives the invoking shell.
set -euo pipefail

PROJECT="$HOME/.openclaw/workspace/projects/syntaxis/finetuning"
VENV="$HOME/.unsloth/studio/unsloth_studio"
TIMESTAMP=$(date +%Y%m%d-%H%M%S)
LOGFILE="$PROJECT/logs/train-conductor-router-${TIMESTAMP}.log"
SESSION="conductor-router-train-${TIMESTAMP}"

mkdir -p "$PROJECT/logs" "$PROJECT/models/conductor-router-v1"

# Stop the Unsloth server before training to free unified memory.
echo "Stopping ai.unsloth.studio launchd service..." | tee -a "$LOGFILE"
launchctl bootout gui/501/ai.unsloth.studio 2>/dev/null || true
sleep 2

# Ensure any previous screen session with this name is not running.
screen -S "$SESSION" -X quit 2>/dev/null || true

echo "Starting training session: $SESSION" | tee -a "$LOGFILE"
echo "Log file: $LOGFILE" | tee -a "$LOGFILE"

screen -dmS "$SESSION" /bin/zsh -c "
  export UNSLOTH_FORCE_GPU_PATH=1
  export UNSLOTH_FORCE_CPU=1
  export PYTHONUNBUFFERED=1
  export PYTORCH_ENABLE_MPS_FALLBACK=1
  cd \"$PROJECT\"
  \"$VENV/bin/python\" \"$PROJECT/train_conductor_router.py\" 2>&1 | tee -a \"$LOGFILE\"
"

echo "Training launched. Monitor with: screen -r $SESSION"
echo "Tail log with: tail -f $LOGFILE"
