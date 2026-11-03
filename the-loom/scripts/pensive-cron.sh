#!/bin/bash
set -e
PROJECT_DIR="/Users/brettgershon/.openclaw/workspace/projects/the-loom"
PYTHON="/Library/Frameworks/Python.framework/Versions/3.11/bin/python3"
LOG="$PROJECT_DIR/index/cron-log.md"

mkdir -p "$PROJECT_DIR/pensive"
echo "--- $(date -u +%Y-%m-%dT%H:%M:%SZ) Pensive ---" >> "$LOG"
cd "$PROJECT_DIR"
$PYTHON scripts/pensive.py --jumps 20 --seed previous --log >> "$LOG" 2>&1
echo "Pensive done. $(date -u +%Y-%m-%dT%H:%M:%SZ)" >> "$LOG"

# 2026-07-19: self-deliver via message CLI (cron announce drops threadId — 2026.7.1 regression)
PENSIVE_FILE=$(ls -t "$PROJECT_DIR/pensive/"*.md 2>/dev/null | head -1)
MSG="🌙 Loom Pensive Session complete
Time: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
if [ -n "$PENSIVE_FILE" ]; then
  MSG="$MSG
Report: $PENSIVE_FILE
---
$(head -30 "$PENSIVE_FILE")"
fi
echo "$MSG"
