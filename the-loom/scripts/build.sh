#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON="/Library/Frameworks/Python.framework/Versions/3.11/bin/python3"

run() {
    echo "[build] $1"
    if "$PYTHON" "$SCRIPT_DIR/$2"; then
        echo "[build] $1 completed"
    else
        echo "[build] $1 failed; continuing..."
    fi
}

echo "=== The Loom Phase 1 build started at $(date -Iseconds) ==="

run "Text extraction" extract.py
run "Chunking" chunk.py
run "Embedding + index build" embed.py

echo "=== The Loom Phase 1 build finished at $(date -Iseconds) ==="
