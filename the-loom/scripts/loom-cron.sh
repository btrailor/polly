#!/bin/bash
set -e

PROJECT_DIR="/Users/brettgershon/.openclaw/workspace/projects/the-loom"
PYTHON="/Library/Frameworks/Python.framework/Versions/3.11/bin/python3"
LOG="$PROJECT_DIR/index/cron-log.md"

mkdir -p "$PROJECT_DIR/index"

echo "--- $(date -u +%Y-%m-%dT%H:%M:%SZ) ---" >> "$LOG"
echo "Starting Loom index update..." >> "$LOG"

cd "$PROJECT_DIR"
$PYTHON scripts/extract.py >> "$LOG" 2>&1
$PYTHON scripts/chunk.py >> "$LOG" 2>&1
$PYTHON scripts/embed.py >> "$LOG" 2>&1

echo "Done. $(date -u +%Y-%m-%dT%H:%M:%SZ)" >> "$LOG"
echo "" >> "$LOG"

# Print summary to stdout for Telegram announce delivery
echo "📚 Loom Index Update complete"
echo "Time: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo "Index: $PROJECT_DIR/index/loom-rag.db"
