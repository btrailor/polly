#!/bin/zsh
# Retrain the Syntaxis Conductor Router model for a new version.
#
# Usage:
#   # Plan only (recommended first step)
#   ./retrain_router.sh --version v2 --dataset datasets/conductor-router-v2.jsonl --dry-run
#
#   # Actually run training (requires --yes)
#   ./retrain_router.sh --version v2 --dataset datasets/conductor-router-v2.jsonl --yes
#
# The script never starts a long training run without --yes or --dry-run.
#
# Artifacts are written to the canonical NAS location:
#   ${NAS_ROOT}/models/syntaxis/conductor-router-<version>/
# The active GGUF copy is also mirrored to the internal SSD cache for serving
# resilience.
set -euo pipefail

# ---------------------------------------------------------------------------
# Defaults
# ---------------------------------------------------------------------------
FINETUNING_DIR="${FINETUNING_DIR:-/Users/brettgershon/.openclaw/workspace/main/syntaxis/finetuning}"
PYTHON="${PYTHON:-/Users/brettgershon/.unsloth/studio/unsloth_studio/bin/python}"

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

V1_BASE="${NAS_ROOT}/models/syntaxis/conductor-router-v1/base"
V1_CONFIG="${NAS_ROOT}/models/syntaxis/conductor-router-v1/config/mlx_lora_config.yaml"
V1_MODELFILE="${NAS_ROOT}/models/syntaxis/conductor-router-v1/ollama/Modelfile"
CONVERT_SCRIPT="${FINETUNING_DIR}/tools/convert_hf_to_gguf.py"
SPLIT_SCRIPT="${FINETUNING_DIR}/split_router_dataset.py"
WRITE_CONFIG_SCRIPT="${FINETUNING_DIR}/write_mlx_config.py"
WRITE_MODELFILE_SCRIPT="${FINETUNING_DIR}/write_modelfile.py"
WRITE_PROMOTION_SCRIPT="${FINETUNING_DIR}/write_promotion_marker.py"
EVAL_SCRIPT="${FINETUNING_DIR}/eval_conductor_router.py"
LOCAL_GGUF_CACHE="${FINETUNING_DIR}/models/conductor-router-latest-q8_0.gguf"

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
  --version    New model version, e.g. v2 (produces conductor-router-v2)
  --dataset    Path to the JSONL dataset to train on
  --dry-run    Print the command plan and verify paths; do not run training
  --yes        Confirm that you want to start the long training run
  -h, --help   Show this help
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

# Parse the "acceptable" score from eval_conductor_router.py stdout.
parse_acceptable_score() {
    local eval_output="$1"
    # NOTE: the pattern must use [[:space:]] and NOT \s.
    #
    # macOS ships BSD grep, where \s is not a valid ERE escape -- it
    # silently matches nothing. The eval output has always been
    # "acceptable:     54 /   55  (98.2%)", so this pattern worked in
    # every manual test but returned nothing inside the script.
    #
    # Combined with `set -euo pipefail`, a grep that matches nothing
    # fails the whole command substitution, and the function returned a
    # non-zero status. That is the SECOND way the pipeline could die
    # silently at the promotion gate.
    #
    # Verified on this machine:
    #   grep -E "acceptable\s+[:=]"          -> NO MATCH
    #   grep -E "acceptable[[:space:]]*[:=]" -> MATCH
    echo "$eval_output" \
        | grep -E "acceptable[[:space:]]*[:=]" \
        | head -1 \
        | sed -E 's/.*acceptable[^0-9]*([0-9]+(\.[0-9]+)?).*/\1/' \
        || true
}

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
parse_args "$@"

OUTPUT_BASE="${NAS_ROOT}/models/syntaxis/conductor-router-${VERSION}"
LOG_DIR="${FINETUNING_DIR}/logs"
mkdir -p "$LOG_DIR"
TIMESTAMP=$(date +%Y%m%d-%H%M%S)
LOG_FILE="${LOG_DIR}/retrain-router-${VERSION}-${TIMESTAMP}.log"

# Normalize dataset path.
if [[ "$DATASET" != /* ]]; then
    DATASET="${FINETUNING_DIR}/${DATASET}"
fi

# Create output tree.
mkdir -p "${OUTPUT_BASE}"/{base,adapter,fused,gguf,ollama,config,eval,datasets/mlx,logs}

# ---------------------------------------------------------------------------
# Build command plan.
# ---------------------------------------------------------------------------
BASE_MODEL="${OUTPUT_BASE}/base"
ADAPTER_DIR="${OUTPUT_BASE}/adapter"
FUSED_DIR="${OUTPUT_BASE}/fused"
GGUF_DIR="${OUTPUT_BASE}/gguf"
GGUF_FILE="${GGUF_DIR}/conductor-router-${VERSION}-q8_0.gguf"
MLX_DATA_DIR="${OUTPUT_BASE}/datasets/mlx"
CONFIG_FILE="${OUTPUT_BASE}/config/mlx_lora_config.yaml"
MODELFILE="${OUTPUT_BASE}/ollama/Modelfile"
PROMOTION_FILE="${OUTPUT_BASE}/promotion-ready.json"

SPLIT_CMD=(
    "$PYTHON" "$SPLIT_SCRIPT"
    --dataset "$DATASET"
    --out-dir "$MLX_DATA_DIR"
)

PREPARE_BASE_CMD=(
    cp -R "$V1_BASE"/ "${BASE_MODEL}/"
)

# Training iters are set to 3 epochs based on the v1 config.
TRAIN_EXAMPLES=$(wc -l < "$DATASET" | tr -d ' ')
ITERS=$(( TRAIN_EXAMPLES * 3 ))

WRITE_CONFIG_CMD=(
    "$PYTHON" "$WRITE_CONFIG_SCRIPT"
    --template "$V1_CONFIG"
    --out "$CONFIG_FILE"
    --base-model "$BASE_MODEL"
    --adapter-dir "$ADAPTER_DIR"
    --data-dir "$MLX_DATA_DIR"
    --iters "$ITERS"
    --version "$VERSION"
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
    --outtype q8_0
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
    ollama create "conductor-router-${VERSION}:latest"
    -f "$MODELFILE"
)

EVAL_CMD=(
    "$PYTHON" "$EVAL_SCRIPT"
    --dataset "$DATASET"
    --base-url http://127.0.0.1:11434/v1
    --model "conductor-router-${VERSION}:latest"
    # Evaluate on the HELD-OUT test split, not the training set.
    #
    # The promotion gate below compares this score against a threshold, so
    # the number has to measure generalization. The old command evaluated
    # the training set, which measured fit.
    #
    # Measured 2026-12-17: on the v1 model, the training-set eval reported
    # 94% acceptable with 100 of 100 examples also in the training data.
    # The same model on the held-out split reported 91% -- and the
    # contrastive rows, scored correctly, 22/22.
    #
    # The held-out split lives beside the dataset the pipeline writes:
    #   $NAS_ROOT/models/syntaxis/conductor-router-<version>/datasets/mlx/
    --held-out
    --test-split "$MLX_DATA_DIR/test.jsonl"
    --full-dataset "$DATASET"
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
    log "DRY RUN — retrain plan for conductor-router-${VERSION}"
    log "Dataset: $DATASET"
    log "Output base: $OUTPUT_BASE"
    log "Training examples: $TRAIN_EXAMPLES"
    log "Training iterations (3 epochs): $ITERS"
    log ""
    log "Command plan:"
    log "  1. Split dataset: ${SPLIT_CMD[@]}"
    log "  2. Prepare base model: ${PREPARE_BASE_CMD[@]}"
    log "  3. Write config: ${WRITE_CONFIG_CMD[@]}"
    log "  4. Train LoRA: ${TRAIN_CMD[@]}"
    log "  5. Fuse adapter: ${FUSE_CMD[@]}"
    log "  6. Convert to GGUF: ${CONVERT_CMD[@]}"
    log "  7. Write Modelfile: ${WRITE_MODELFILE_CMD[@]}"
    log "  8. Create Ollama model: ${CREATE_OLLAMA_CMD[@]}"
    log "  9. Evaluate: ${EVAL_CMD[@]}"
    log " 10. Cache GGUF locally: ${CACHE_GGUF_CMD[@]}"
    log ""
    log "Path checks:"
    for path in "$DATASET" "$V1_BASE" "$V1_CONFIG" "$V1_MODELFILE" "$CONVERT_SCRIPT" "$SPLIT_SCRIPT" "$WRITE_CONFIG_SCRIPT" "$WRITE_MODELFILE_SCRIPT" "$WRITE_PROMOTION_SCRIPT" "$EVAL_SCRIPT"; do
        if [[ -e "$path" ]]; then
            log "  OK: $path"
        else
            log "  MISSING: $path"
        fi
    done
    log ""
    log "Dry run complete. Add --yes to execute."
    echo ""
    echo "Log written to $LOG_FILE"
    exit 0
fi

# ---------------------------------------------------------------------------
# Confirm before long training run.
# ---------------------------------------------------------------------------
if [[ "$YES" -ne 1 ]]; then
    echo "This will start a long LoRA training run for conductor-router-${VERSION}." >&2
    echo "Re-run with --yes to confirm, or with --dry-run to preview the plan." >&2
    exit 1
fi

# ---------------------------------------------------------------------------
# Execute the retraining pipeline.
# ---------------------------------------------------------------------------
exec > >(tee -a "$LOG_FILE")
exec 2>&1

log "Starting retrain pipeline for conductor-router-${VERSION}"
log "Dataset: $DATASET"
log "Output base: $OUTPUT_BASE"
log "Training iterations: $ITERS"

log "Step 1/10: Split dataset into train/valid/test"
"${SPLIT_CMD[@]}"

log "Step 2/10: Prepare base model"
if [[ -d "$V1_BASE" ]]; then
    log "Reusing cached v1 base model from $V1_BASE"
    # zsh aborts the whole command line when a glob matches nothing, so
    # `rm -rf "$DIR"/*` on an EMPTY directory kills the script with
    # "no matches found" and exits before the training ever starts.
    # Measured 2026-12-17: the v2 base dir was an empty shell and the
    # run died here, silently, right after the split step.
    #
    # `find -mindepth 1 -delete` empties the directory without a glob,
    # so it is safe whether or not there is anything to remove.
    find "${BASE_MODEL:?}" -mindepth 1 -delete
    cp -R "$V1_BASE"/ "${BASE_MODEL}/"
else
    log "ERROR: cached base model not found at $V1_BASE" >&2
    log "Please prepare the unsloth/Qwen3-8B base model first." >&2
    exit 1
fi

log "Step 3/10: Write version-specific MLX config"
"${WRITE_CONFIG_CMD[@]}"

log "Step 4/10: Train LoRA adapter (this will take a while)"
"${TRAIN_CMD[@]}"

log "Step 5/10: Fuse adapter into base model"
"${FUSE_CMD[@]}"

log "Step 6/10: Convert fused model to GGUF"
"${CONVERT_CMD[@]}"

log "Step 7/10: Write Ollama Modelfile"
"${WRITE_MODELFILE_CMD[@]}"

log "Step 8/10: Create Ollama model"
"${CREATE_OLLAMA_CMD[@]}"

log "Step 9/10: Run eval harness"

# Capture the output AND the exit status, without letting a non-zero
# status kill the script.
#
# Measured 2026-12-17: the v2 run completed steps 1-8 and then STOPPED
# at step 9 with no error message at all. The cause:
#
#   EVAL_OUTPUT=$("${EVAL_CMD[@]}" 2>&1)
#
# Under `set -euo pipefail`, a command substitution that exits non-zero
# aborts the script IMMEDIATELY -- and because the output was captured
# into a variable, the error text went into the variable instead of the
# log. So the step vanished with nothing to diagnose it.
#
# The eval harness exits 1 when every example errored, which is exactly
# what happens when the model was just created and is not yet loadable
# (the first inference has to page 8 GB in from the NAS).
#
# Fix: capture the output with `|| true` so the status is recorded rather
# than fatal, log the output, and log the status explicitly. A failed
# eval is a real problem -- but it must be REPORTED, not silent.

EVAL_OUTPUT=$("${EVAL_CMD[@]}" 2>&1) && EVAL_STATUS=0 || EVAL_STATUS=$?
echo "$EVAL_OUTPUT"
log "Eval harness exit status: ${EVAL_STATUS}"
if [[ "$EVAL_STATUS" -ne 0 ]]; then
    log "WARNING: the eval harness exited ${EVAL_STATUS}. The model may not have been loadable"
    log "         when the eval ran (a freshly created Ollama model pages in from the NAS on"
    log "         first use). The score below may be absent or unreliable."
fi
ACCEPTABLE=$(parse_acceptable_score "$EVAL_OUTPUT")
log "Acceptable score: ${ACCEPTABLE:-unavailable}%"

log "Step 10/10: Cache GGUF on internal SSD"
"${CACHE_GGUF_CMD[@]}"

# ---------------------------------------------------------------------------
# Promotion gate.
# ---------------------------------------------------------------------------
THRESHOLD=90
if [[ -n "$ACCEPTABLE" ]] && (( $(echo "$ACCEPTABLE >= $THRESHOLD" | bc -l) )); then
    log "Model meets promotion threshold ($THRESHOLD%). Writing promotion marker."
    "$PYTHON" "$WRITE_PROMOTION_SCRIPT" \
        --out "$PROMOTION_FILE" \
        --version "$VERSION" \
        --score "$ACCEPTABLE" \
        --threshold "$THRESHOLD" \
        --timestamp "$TIMESTAMP" \
        --dataset "$DATASET"
    log "Promotion suggestion: Promote conductor-router-${VERSION}:latest to the live Conductor default."
else
    log "Model did not meet promotion threshold ($THRESHOLD%). No promotion marker written."
fi

log "Retrain pipeline complete. Log: $LOG_FILE"
echo ""
echo "Log written to $LOG_FILE"
