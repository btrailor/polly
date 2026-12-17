#!/bin/zsh
# Retrain the general Syntaxis Worker model for a new version.
#
# Usage:
#   # Plan only (recommended first step)
#   ./retrain_worker.sh --version v1 --dataset datasets/train/syntaxis-worker-v1.jsonl --dry-run
#
#   # Actually run training (requires --yes)
#   ./retrain_worker.sh --version v1 --dataset datasets/train/syntaxis-worker-v1.jsonl --yes
#
# The script never starts a long training run without --yes or --dry-run.
#
# Artifacts are written to the canonical NAS location:
#   /Volumes/polly-workspace/models/syntaxis/syntaxis-worker-<version>/
# The active GGUF copy is also mirrored to the internal SSD cache for serving
# resilience.
set -euo pipefail

# ---------------------------------------------------------------------------
# Defaults
# ---------------------------------------------------------------------------
WORKER_DIR="${WORKER_DIR:-/Users/brettgershon/.openclaw/workspace/main/syntaxis/worker}"
PYTHON="${PYTHON:-/Users/brettgershon/.unsloth/studio/unsloth_studio/bin/python}"

# Resolve NAS root.
#
# The canonical location is /Volumes/polly-workspace, but /Volumes is
# root-owned on this machine, so a non-root process cannot create that
# mount point. The share is mounted at $HOME/mnt/polly-workspace instead
# (the same convention scripts/vault-frontmatter.py uses).
#
# NAS_ROOT overrides both. It is resolved in this order:
#
#   1. $NAS_ROOT, if set
#   2. /Volumes/polly-workspace, if it exists
#   3. $HOME/mnt/polly-workspace
#
# If none of them is present the script fails early, so it never silently
# writes to a stale or empty path.
if [[ -n "${NAS_ROOT:-}" ]]; then
    :
elif [[ -d /Volumes/polly-workspace ]]; then
    NAS_ROOT="/Volumes/polly-workspace"
elif [[ -d "$HOME/mnt/polly-workspace" ]]; then
    NAS_ROOT="$HOME/mnt/polly-workspace"
else
    echo "ERROR: NAS polly-workspace share is not mounted." >&2
    echo "Tried: \$NAS_ROOT, /Volumes/polly-workspace, \$HOME/mnt/polly-workspace" >&2
    echo "Reconnect the SMB share (Mount Watchdog will do this) and retry." >&2
    exit 1
fi

if [[ ! -d "$NAS_ROOT/models" ]]; then
    echo "ERROR: NAS root found at $NAS_ROOT but it has no models/ directory." >&2
    echo "This is probably the wrong mount point. Set NAS_ROOT explicitly." >&2
    exit 1
fi

V1_BASE="${NAS_ROOT}/models/syntaxis/syntaxis-worker-v1/base"
V1_CONFIG="${WORKER_DIR}/config/mlx_lora_config.yaml"
V1_MODELFILE="${NAS_ROOT}/models/syntaxis/syntaxis-worker-v1/ollama/Modelfile"
# Re-use the proven llama.cpp convert script from the conductor-router project.
CONVERT_SCRIPT="${CONVERT_SCRIPT:-/Users/brettgershon/.openclaw/workspace/main/syntaxis/finetuning/tools/convert_hf_to_gguf.py}"
SPLIT_SCRIPT="${WORKER_DIR}/tools/split_worker_dataset.py"
WRITE_CONFIG_SCRIPT="${WORKER_DIR}/tools/write_mlx_worker_config.py"
WRITE_MODELFILE_SCRIPT="${WORKER_DIR}/tools/write_worker_modelfile.py"
EVAL_SCRIPT="${WORKER_DIR}/eval_worker.py"
LOCAL_GGUF_CACHE="${WORKER_DIR}/models/syntaxis-worker-latest.gguf"

# Base model: unsloth/Qwen4-35B-A3B pre-quantized to MLX 4-bit.
# For mlx_lm, this must be available as a prepared MLX-format directory under
# the output base/ tree. The script will warn during dry-run if the prepared
# base is missing.
BASE_MODEL_SOURCE="${BASE_MODEL_SOURCE:-unsloth/Qwen4-35B-A3B-MLX-4bit}"

VERSION=""
DATASET=""
DRY_RUN=0
YES=0

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
usage() {
    cat <<EOF
Usage: $0 --version <version> --dataset <path/to/dataset.jsonl> [--dry-run] [--yes]

Options:
  --version    New model version, e.g. v1 (produces syntaxis-worker-v1)
  --dataset    Path to the JSONL dataset to train on
  --dry-run    Print the command plan and verify paths; do not run training
  --yes        Confirm that you want to start the long training run
  -h, --help   Show this help

Environment variables:
  WORKER_DIR        Project directory (default: $WORKER_DIR)
  BASE_MODEL_SOURCE HuggingFace id or local path for the base model
  BASE_QUANT        Base GGUF quantization (UD-Q4_K_XL or UD-Q4_K_M)
  PYTHON            Python interpreter to use
EOF
}

parse_args() {
    while [[ $# -gt 0 ]]; do
        case "$1" in
            --version)
                VERSION="${2:-}"
                shift 2
                ;;
            --dataset)
                DATASET="${2:-}"
                shift 2
                ;;
            --dry-run)
                DRY_RUN=1
                shift
                ;;
            --yes)
                YES=1
                shift
                ;;
            -h|--help)
                usage
                exit 0
                ;;
            *)
                echo "Unknown option: $1" >&2
                usage
                exit 1
                ;;
        esac
    done

    if [[ -z "$VERSION" ]]; then
        echo "ERROR: --version is required" >&2
        usage
        exit 1
    fi
    if [[ -z "$DATASET" ]]; then
        echo "ERROR: --dataset is required" >&2
        usage
        exit 1
    fi
    if [[ ! -f "$DATASET" ]]; then
        echo "ERROR: dataset not found: $DATASET" >&2
        exit 1
    fi
}

log() {
    echo "[$(/bin/date '+%Y-%m-%d %H:%M:%S')] $*"
}

# Parse a simple numeric score from eval_worker.py stdout.
parse_score() {
    local eval_output="$1"
    echo "$eval_output" | grep -E "score\s+[:=]" | head -1 | sed -E 's/.*score[^0-9]*([0-9]+(\.[0-9]+)?).*/\1/'
}

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
parse_args "$@"

OUTPUT_BASE="${NAS_ROOT}/models/syntaxis/syntaxis-worker-${VERSION}"
LOG_DIR="${WORKER_DIR}/logs"
mkdir -p "$LOG_DIR"
TIMESTAMP=$(date +%Y%m%d-%H%M%S)
LOG_FILE="${LOG_DIR}/retrain-worker-${VERSION}-${TIMESTAMP}.log"

# Normalize dataset path.
if [[ "$DATASET" != /* ]]; then
    DATASET="${WORKER_DIR}/${DATASET}"
fi

# Create output tree.
mkdir -p "${OUTPUT_BASE}"/{base,adapter,fused,gguf,ollama,config,working,logs,datasets/mlx,eval}

# ---------------------------------------------------------------------------
# Build command plan.
# ---------------------------------------------------------------------------
BASE_MODEL="${OUTPUT_BASE}/base"
ADAPTER_DIR="${OUTPUT_BASE}/adapter"
FUSED_DIR="${OUTPUT_BASE}/fused"
GGUF_DIR="${OUTPUT_BASE}/gguf"
GGUF_FILE="${GGUF_DIR}/syntaxis-worker-${VERSION}-q4_k_m.gguf"
MLX_DATA_DIR="${OUTPUT_BASE}/datasets/mlx"
CONFIG_FILE="${OUTPUT_BASE}/config/mlx_lora_config.yaml"
MODELFILE="${OUTPUT_BASE}/ollama/Modelfile"

TRAIN_EXAMPLES=$(wc -l < "$DATASET" | tr -d ' ')
# Default 1 epoch; override with EPOCHS env var.
EPOCHS="${EPOCHS:-1}"
ITERS=$(( TRAIN_EXAMPLES * EPOCHS ))
MAX_SEQ_LENGTH="${MAX_SEQ_LENGTH:-4096}"
LORA_RANK="${LORA_RANK:-16}"
LEARNING_RATE="${LEARNING_RATE:-2.0e-4}"

SPLIT_CMD=(
    "$PYTHON" "$SPLIT_SCRIPT"
    --dataset "$DATASET"
    --out-dir "$MLX_DATA_DIR"
)

WRITE_CONFIG_CMD=(
    "$PYTHON" "$WRITE_CONFIG_SCRIPT"
    --template "$V1_CONFIG"
    --out "$CONFIG_FILE"
    --base-model "$BASE_MODEL"
    --adapter-dir "$ADAPTER_DIR"
    --data-dir "$MLX_DATA_DIR"
    --iters "$ITERS"
    --version "$VERSION"
    --max-seq-length "$MAX_SEQ_LENGTH"
    --rank "$LORA_RANK"
    --learning-rate "$LEARNING_RATE"
    --epochs "$EPOCHS"
)

TRAIN_CMD=(
    "$PYTHON" -m mlx_lm.lora --config "$CONFIG_FILE"
)

FUSE_CMD=(
    "$PYTHON" -m mlx_lm fuse
    --model "$BASE_MODEL"
    --adapter-path "$ADAPTER_DIR"
    --save-path "$FUSED_DIR"
)

CONVERT_CMD=(
    "$PYTHON" "$CONVERT_SCRIPT"
    --outfile "$GGUF_FILE"
    --outtype q4_k_m
    "$FUSED_DIR"
)

WRITE_MODELFILE_CMD=(
    "$PYTHON" "$WRITE_MODELFILE_SCRIPT"
    --template "$V1_MODELFILE"
    --out "$MODELFILE"
    --gguf "$GGUF_FILE"
    --version "$VERSION"
)

CREATE_OLLAMA_CMD=(
    ollama create "syntaxis-worker-${VERSION}:latest"
    -f "$MODELFILE"
)

EVAL_CMD=(
    "$PYTHON" "$EVAL_SCRIPT"
    --dataset "$DATASET"
    --base-url http://127.0.0.1:11434/v1
    --model "syntaxis-worker-${VERSION}:latest"
    --sample 20
)

CACHE_GGUF_CMD=(
    cp "$GGUF_FILE" "$LOCAL_GGUF_CACHE"
)

# ---------------------------------------------------------------------------
# Dry-run / plan output.
# ---------------------------------------------------------------------------
if [[ "$DRY_RUN" -eq 1 ]]; then
    exec > >(tee -a "$LOG_FILE")
    exec 2>&1
    log "DRY RUN — retrain plan for syntaxis-worker-${VERSION}"
    log "Dataset: $DATASET"
    log "Output base: $OUTPUT_BASE"
    log "NAS root resolved to: $NAS_ROOT"
    log "Base model source: $BASE_MODEL_SOURCE (MLX 4-bit pre-quantized)"
    log "Training examples: $TRAIN_EXAMPLES"
    log "Epochs: $EPOCHS"
    log "Training iterations: $ITERS"
    log "Max seq length: $MAX_SEQ_LENGTH"
    log "LoRA rank: $LORA_RANK"
    log "Learning rate: $LEARNING_RATE"
    log ""
    log "Command plan:"
    log "  1. Split dataset: ${SPLIT_CMD[@]}"
    log "  2. Write config: ${WRITE_CONFIG_CMD[@]}"
    log "  3. Train LoRA: ${TRAIN_CMD[@]}"
    log "  4. Fuse adapter: ${FUSE_CMD[@]}"
    log "  5. Convert to GGUF: ${CONVERT_CMD[@]}"
    log "  6. Write Modelfile: ${WRITE_MODELFILE_CMD[@]}"
    log "  7. Create Ollama model: ${CREATE_OLLAMA_CMD[@]}"
    log "  8. Evaluate: ${EVAL_CMD[@]}"
    log "  9. Cache GGUF locally: ${CACHE_GGUF_CMD[@]}"
    log ""
    log "Path checks:"
    for path in "$DATASET" "$WORKER_DIR" "$V1_CONFIG" "$V1_MODELFILE" "$CONVERT_SCRIPT" "$SPLIT_SCRIPT" "$WRITE_CONFIG_SCRIPT" "$WRITE_MODELFILE_SCRIPT" "$EVAL_SCRIPT"; do
        if [[ -e "$path" ]]; then
            log "  OK: $path"
        else
            log "  MISSING: $path"
        fi
    done
    log ""
    if [[ -d "$BASE_MODEL" ]] && [[ -f "$BASE_MODEL/config.json" || -f "$BASE_MODEL/tokenizer.json" || -f "$BASE_MODEL/model.safetensors" ]]; then
        log "  OK: prepared base model dir $BASE_MODEL (contents found)"
    else
        log "  MISSING: prepared base model dir $BASE_MODEL"
        log "  ACTION REQUIRED: prepare the base model before training."
        log "    Download unsloth/Qwen4-35B-A3B-MLX-4bit into $BASE_MODEL"
        log "    hf download unsloth/Qwen4-35B-A3B-MLX-4bit --include 'config.json' --include 'generation_config.json' --include 'tokenizer*.json' --include '*.safetensors' --include '*.model' --include '*.index.json' --local-dir $BASE_MODEL"
    fi
    log ""
    log "Dry run complete. Add --yes to execute (after preparing the base model)."
    echo ""
    echo "Log written to $LOG_FILE"
    exit 0
fi

# ---------------------------------------------------------------------------
# Confirm before long training run.
# ---------------------------------------------------------------------------
if [[ "$YES" -ne 1 ]]; then
    echo "This will start a long LoRA training run for syntaxis-worker-${VERSION}." >&2
    echo "Re-run with --yes to confirm, or with --dry-run to preview the plan." >&2
    exit 1
fi

# ---------------------------------------------------------------------------
# Execute the retraining pipeline.
# ---------------------------------------------------------------------------
exec > >(tee -a "$LOG_FILE")
exec 2>&1

log "Starting retrain pipeline for syntaxis-worker-${VERSION}"
log "Dataset: $DATASET"
log "Output base: $OUTPUT_BASE"
log "Training iterations: $ITERS"

if [[ ! -d "$BASE_MODEL" ]] || [[ -z "$(ls -A "$BASE_MODEL" 2>/dev/null)" ]]; then
    log "ERROR: prepared base model not found at $BASE_MODEL" >&2
    log "Please prepare the Qwen4-35B-A3B base model first." >&2
    log "See dry-run output for options." >&2
    exit 1
fi

log "Step 1/9: Split dataset into train/valid/test"
"${SPLIT_CMD[@]}"

log "Step 2/9: Write version-specific MLX config"
"${WRITE_CONFIG_CMD[@]}"

log "Step 3/9: Train LoRA adapter (this will take a while)"
"${TRAIN_CMD[@]}"

log "Step 4/9: Fuse adapter into base model"
"${FUSE_CMD[@]}"

log "Step 5/9: Convert fused model to GGUF"
"${CONVERT_CMD[@]}"

log "Step 6/9: Write Ollama Modelfile"
"${WRITE_MODELFILE_CMD[@]}"

log "Step 7/9: Create Ollama model"
"${CREATE_OLLAMA_CMD[@]}"

log "Step 8/9: Run eval harness"
EVAL_OUTPUT=$("${EVAL_CMD[@]}" 2>&1)
echo "$EVAL_OUTPUT"
SCORE=$(parse_score "$EVAL_OUTPUT")
log "Eval score: ${SCORE}%"

log "Step 9/9: Cache GGUF on internal SSD"
"${CACHE_GGUF_CMD[@]}"

log "Retrain pipeline complete. Log: $LOG_FILE"
echo ""
echo "Log written to $LOG_FILE"
