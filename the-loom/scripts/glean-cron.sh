#!/bin/bash
set -e
PROJECT_DIR="/Users/brettgershon/.openclaw/workspace/projects/the-loom"
PYTHON="/Library/Frameworks/Python.framework/Versions/3.11/bin/python3"
LOG="$PROJECT_DIR/index/cron-log.md"

mkdir -p "$PROJECT_DIR/pending"
echo "--- $(date -u +%Y-%m-%dT%H:%M:%SZ) Glean ---" >> "$LOG"
cd "$PROJECT_DIR"
$PYTHON scripts/glean.py --queries 4 --per-query 5 --max-candidates 6 >> "$LOG" 2>&1 || echo "Glean run exited non-zero" >&2
echo "Glean done. $(date -u +%Y-%m-%dT%H:%M:%SZ)" >> "$LOG"

# Deliver a short summary to the Loom Telegram topic.
PENDING_COUNT=0
PENDING_FILE="$PROJECT_DIR/pending/craft-lessons-pending.md"
if [ -f "$PENDING_FILE" ]; then
  PENDING_COUNT=$(grep -c '^### ' "$PENDING_FILE" 2>/dev/null || echo 0)
fi

MSG="🧵 Loom Craft-Lesson Glean complete
Time: $(date -u +%Y-%m-%dT%H:%M:%SZ)
Pending candidates: $PENDING_COUNT
Approve with: openclaw exec -- python3 $PROJECT_DIR/scripts/approve-craft-lessons.py --interactive"
echo "$MSG"
