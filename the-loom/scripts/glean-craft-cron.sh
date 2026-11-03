#!/bin/bash
#
# The Loom — Weekly Craft-Reference Gleaner
#
# Runs glean.py in craft mode against the 32 craft-reference books,
# then syncs to vault and promotes approvals.
#
# Schedule: weekly on Sundays at 05:30 EDT (after the daily fiction glean at 05:00)
#
# Logs to index/cron-log.md

set -euo pipefail

PYTHON="/Library/Frameworks/Python.framework/Versions/3.11/bin/python3"
LOOM_DIR="$HOME/.openclaw/workspace/projects/the-loom"
SCRIPTS="$LOOM_DIR/scripts"
LOG="$LOOM_DIR/index/cron-log.md"
TIMESTAMP=$(date "+%Y-%m-%d %H:%M %Z")

echo "" >> "$LOG"
echo "## $TIMESTAMP — Weekly craft glean started" >> "$LOG"

# 1. Run gleaner (craft mode)
echo "[glean-craft] Running glean.py --mode craft..." >&2
if $PYTHON "$SCRIPTS/glean.py" --mode craft --queries 4 --per-query 5 --max-candidates 6 >> "$LOG" 2>&1; then
    echo "[glean-craft] Gleaner completed." >&2
else
    echo "[glean-craft] Gleaner failed (exit $?), continuing to sync." >&2
    echo "- Craft gleaner failed (exit $?)" >> "$LOG"
fi

# 2. Sync to vault
echo "[glean-craft] Syncing to vault..." >&2
$PYTHON "$SCRIPTS/craft-lessons-vault-sync.py" >> "$LOG" 2>&1 || true

# 3. Promote approved lessons from vault
echo "[glean-craft] Checking for approvals..." >&2
$PYTHON "$SCRIPTS/craft-lessons-promote.py" >> "$LOG" 2>&1 || true

# 4. Re-sync vault after promotion
$PYTHON "$SCRIPTS/craft-lessons-vault-sync.py" >> "$LOG" 2>&1 || true

echo "## $TIMESTAMP — Weekly craft glean complete" >> "$LOG"
echo "[glean-craft] Done." >&2