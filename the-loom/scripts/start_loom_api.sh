#!/usr/bin/env bash
set -euo pipefail

# The Loom HTTP API startup script.
# Activates the local venv if one exists, otherwise uses the system python,
# then starts the FastAPI server on port 4202.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
VENV_DIR=""

# Look for a virtual environment in the project or its parent.
for candidate in "$PROJECT_DIR/.venv" "$PROJECT_DIR/venv" "$PROJECT_DIR/env" "$(dirname "$PROJECT_DIR")/.venv" "$(dirname "$PROJECT_DIR")/venv"; do
    if [ -f "$candidate/bin/activate" ]; then
        VENV_DIR="$candidate"
        break
    fi
done

if [ -n "$VENV_DIR" ]; then
    echo "Activating venv: $VENV_DIR"
    # shellcheck source=/dev/null
    source "$VENV_DIR/bin/activate"
else
    echo "No venv found; using system python."
fi

cd "$SCRIPT_DIR"
export LOOM_DB_PATH="${LOOM_DB_PATH:-$PROJECT_DIR/index/loom-rag.db}"

echo "Starting The Loom API on port 4202 (DB: $LOOM_DB_PATH)"
python3 -m uvicorn api_server:app --host 0.0.0.0 --port 4202
