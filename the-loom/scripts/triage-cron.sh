#!/bin/bash
#
# The Loom — Weekly Triage of Pending Candidates
#
# Runs triage-pending.py to auto-reject duplicates and generate a review report.
# Keeps the pending backlog from growing unbounded.
#
# Schedule: weekly on Sundays at 06:00 EDT (after the craft glean at 05:30)
#
# Logs to index/cron-log.md

set -euo pipefail

PYTHON="/Library/Frameworks/Python.framework/Versions/3.11/bin/python3"
LOOM_DIR="$HOME/.openclaw/workspace/projects/the-loom"
SCRIPTS="$LOOM_DIR/scripts"
LOG="$LOOM_DIR/index/cron-log.md"
TIMESTAMP=$(date "+%Y-%m-%d %H:%M %Z")

echo "" >> "$LOG"
echo "## $TIMESTAMP — Weekly triage started" >> "$LOG"

echo "[triage-cron] Running triage-pending.py..." >&2
if $PYTHON "$SCRIPTS/triage-pending.py" >> "$LOG" 2>&1; then
    echo "[triage-cron] Triage completed." >&2
else
    echo "[triage-cron] Triage failed (exit $?)." >&2
    echo "- Triage failed (exit $?)" >> "$LOG"
fi

echo "## $TIMESTAMP — Weekly triage complete" >> "$LOG"
echo "[triage-cron] Done." >&2