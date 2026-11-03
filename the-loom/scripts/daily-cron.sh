#!/bin/bash
set -e
PROJECT_DIR="/Users/brettgershon/.openclaw/workspace/projects/the-loom"
PYTHON="/Library/Frameworks/Python.framework/Versions/3.11/bin/python3"
LOG="$PROJECT_DIR/index/cron-log.md"

echo "--- $(date -u +%Y-%m-%dT%H:%M:%SZ) Daily Production ---" >> "$LOG"
cd "$PROJECT_DIR"
$PYTHON scripts/daily.py >> "$LOG" 2>&1
echo "Daily production done. $(date -u +%Y-%m-%dT%H:%M:%SZ)" >> "$LOG"

# 2026-07-19: cron announce drops threadId (2026.7.1 regression), so we
# deliver ourselves via the message CLI, which threads correctly. Cron
# delivery mode is now "none"; failure alerts (which DO thread) remain.
DRAFT_FILE=$(ls -t "$PROJECT_DIR/drafts/daily/"*.md 2>/dev/null | head -1)
MSG="✍️ Loom Daily Production complete
Time: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
if [ -n "$DRAFT_FILE" ]; then
  MSG="$MSG
Draft: $DRAFT_FILE
---
$(cat "$DRAFT_FILE")"
else
  MSG="$MSG
No draft file produced. Check logs."
fi
echo "$MSG"
