#!/bin/zsh
# Watcher that finishes the conductor-router training workflow:
# 1. Wait for mlx_lm.lora to finish
# 2. Export adapter -> GGUF
# 3. Bootstrap the conductor-router server
# 4. Test the endpoint
# 5. Write results note
set -euo pipefail

# Deprecated: the mlx_lm GGUF export path for qwen3 is broken, so this
# watcher has been replaced by a native MLX serving LaunchAgent on
# http://127.0.0.1:8889/v1. See ai.unsloth.studio.conductor-router.plist.
echo "[$(date)] complete_and_serve.sh is deprecated. Use the LaunchAgent instead." >&2
exit 0

PYTHON="/Users/brettgershon/.unsloth/studio/unsloth_studio/bin/python"
LOG_DIR="/Users/brettgershon/.openclaw/workspace/projects/syntaxis/finetuning/logs"
NOTE="/Users/brettgershon/.openclaw/workspace/projects/syntaxis/finetuning/notes/train-conductor-router-v1-results.md"
MODEL_DIR="/Users/brettgershon/.openclaw/workspace/projects/syntaxis/finetuning/models/conductor-router-v1"
ADAPTER="/Volumes/polly-workspace/models/syntaxis/conductor-router-v1/adapter"
GGUF="/Volumes/polly-workspace/models/syntaxis/conductor-router-v1/gguf/conductor-router-v1-q8_0.gguf"
PLIST="/Users/brettgershon/Library/LaunchAgents/ai.unsloth.studio.conductor-router.plist"
TRAIN_LOG="$(ls -t ${LOG_DIR}/mlx-lora-*.log | head -1)"

mkdir -p "$(dirname "$NOTE")" "$MODEL_DIR"

WATCH_LOG="${LOG_DIR}/complete-and-serve-$(date +%Y%m%d-%H%M%S).log"
exec > >(tee -a "$WATCH_LOG") 2>&1

echo "[$(date)] Starting completion watcher."
echo "Training log: $TRAIN_LOG"

# Wait for training process to finish
echo "[$(date)] Waiting for mlx_lm.lora to finish..."
while pgrep -f "mlx_lm lora" > /dev/null; do
    sleep 60
done
echo "[$(date)] Training process exited."

# Capture final training metrics
echo "[$(date)] Final log tail:" | tee -a "$WATCH_LOG"
tail -30 "$TRAIN_LOG" | tee -a "$WATCH_LOG"

FINAL_ITER=$(grep -oE '^[[:space:]]*[0-9]+[[:space:]]+val [0-9.]+' "$TRAIN_LOG" | tail -1 | awk '{print $1}' || echo "unknown")
FINAL_VAL=$(grep -oE '^[[:space:]]*[0-9]+[[:space:]]+val [0-9.]+' "$TRAIN_LOG" | tail -1 | awk '{print $3}' || echo "unknown")
LAST_TRAIN=$(grep -E '^[[:space:]]*[0-9]+[[:space:]]+[0-9.]+' "$TRAIN_LOG" | tail -1 | awk '{print $2}' || echo "unknown")

# Export adapter -> GGUF
echo "[$(date)] Fusing adapter and exporting GGUF..."
"$PYTHON" "/Users/brettgershon/.openclaw/workspace/projects/syntaxis/finetuning/export_adapter_to_gguf.py"

if [[ ! -f "$GGUF" ]]; then
    echo "[$(date)] ERROR: GGUF export failed; $GGUF not found." | tee -a "$WATCH_LOG"
    exit 1
fi

# Copy adapter/weights to local model dir for record-keeping
echo "[$(date)] Copying adapter artifacts to local model dir..."
rsync -a "$ADAPTER/" "$MODEL_DIR/adapter/" || cp -R "$ADAPTER/" "$MODEL_DIR/adapter/"
ln -sf "$GGUF" "$MODEL_DIR/conductor-router-v1.gguf" || true

# Bootstrap server
echo "[$(date)] Bootstrapping conductor-router server..."
launchctl bootout gui/501 ai.unsloth.studio.conductor-router 2>/dev/null || true
sleep 2
launchctl bootstrap gui/501 "$PLIST"
sleep 5

# Wait for server to become healthy and model to load (up to 10 minutes)
echo "[$(date)] Waiting for server health..."
for i in {1..60}; do
    if curl -s http://127.0.0.1:8888/api/health | grep -q '"status":"healthy"'; then
        echo "[$(date)] Server healthy." | tee -a "$WATCH_LOG"
        break
    fi
    sleep 10
done

# Wait extra for model load
echo "[$(date)] Waiting for model load..."
sleep 60

# Test endpoint
echo "[$(date)] Testing /v1/chat/completions..."
TEST_RESPONSE=$(curl -s --max-time 180 http://127.0.0.1:8888/v1/chat/completions \
    -H "Content-Type: application/json" \
    -d '{"model":"conductor-router-v1","messages":[{"role":"system","content":"You are the Syntaxis Conductor Router. Choose the next action for the incoming user request."},{"role":"user","content":"Review my Python code for style issues."}],"temperature":0.0,"max_tokens":256}' \
    2>&1) || true

# Write results note
cat > "$NOTE" <<EOF
# Conductor Router v1 — Training Results

## Status
- Training completed: $(date)
- Framework: mlx_lm.lora (Mac-native Apple Silicon path)
- Base model: /Volumes/polly-workspace/models/syntaxis/conductor-router-v1/base (Unsloth/Qwen3-8B bfloat16)
- Adapter path: /Volumes/polly-workspace/models/syntaxis/conductor-router-v1/adapter
- Exported GGUF: /Volumes/polly-workspace/models/syntaxis/conductor-router-v1/gguf/conductor-router-v1-q8_0.gguf

## Dataset
- File: /Volumes/polly-workspace/models/syntaxis/conductor-router-v1/datasets/conductor-router-v1.jsonl
- Train/valid/test split: 465 / 26 / 26
- Epochs: 3
- Max sequence length: 4096

## Hyperparameters
- LoRA r: 16
- LoRA alpha: 16
- LoRA scale: 1.0
- Target layers: all linear projection layers (num_layers: -1)
- Masked prompt: true

## Metrics
- Final validation iter: ${FINAL_ITER:-unknown}
- Final validation loss: ${FINAL_VAL:-unknown}
- Final training loss: ${LAST_TRAIN:-unknown}

## Artifacts
- Local model dir: $MODEL_DIR
- Training log: $TRAIN_LOG
- Completion watcher log: $WATCH_LOG

## Serving
- LaunchAgent label: ai.unsloth.studio.conductor-router
- Plist: $PLIST
- Endpoint: http://127.0.0.1:8888/v1
- Model name: conductor-router-v1

## Verification
Test response at $(date):
\`\`\`json
$TEST_RESPONSE
\`\`\`
EOF

echo "[$(date)] Results note written to $NOTE"
echo "[$(date)] Workflow complete."
