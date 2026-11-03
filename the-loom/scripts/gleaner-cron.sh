#!/bin/bash
#
# The Loom — Gleaner Cron Wrapper
#
# Runs the daily craft-lesson gleaner, syncs results to the vault, and
# promotes any approved lessons from the vault review file.
#
# Schedule: daily at 06:00 EDT (after index update at 04:00 and Pensive at 05:00)
#
# Steps:
#   1. Run glean.py --mode fiction (4 queries per run, fiction/poetry corpus only)
#   2. Run craft-lessons-vault-sync.py (sync pending + active to vault)
#   3. Run craft-lessons-promote.py (check vault for approved/rejected statuses)
#   4. Run craft-lessons-vault-sync.py again (update vault after promotion)
#
# Logs to index/cron-log.md

set -euo pipefail

PYTHON="/Library/Frameworks/Python.framework/Versions/3.11/bin/python3"
LOOM_DIR="$HOME/.openclaw/workspace/projects/the-loom"
SCRIPTS="$LOOM_DIR/scripts"
LOG="$LOOM_DIR/index/cron-log.md"
TIMESTAMP=$(date "+%Y-%m-%d %H:%M %Z")

echo "" >> "$LOG"
echo "## $TIMESTAMP — Gleaner cron started" >> "$LOG"

# 1. Run gleaner (fiction mode)
echo "[gleaner-cron] Running glean.py --mode fiction..." >&2
if $PYTHON "$SCRIPTS/glean.py" --mode fiction --queries 4 --per-query 5 --max-candidates 6 >> "$LOG" 2>&1; then
    echo "[gleaner-cron] Gleaner completed." >&2
else
    echo "[gleaner-cron] Gleaner failed (exit $?), continuing to sync." >&2
    echo "- Gleaner failed (exit $?)" >> "$LOG"
fi

# 2. Sync to vault
echo "[gleaner-cron] Syncing to vault..." >&2
if $PYTHON "$SCRIPTS/craft-lessons-vault-sync.py" >> "$LOG" 2>&1; then
    echo "[gleaner-cron] Vault sync completed." >&2
else
    echo "[gleaner-cron] Vault sync failed (exit $?)." >&2
    echo "- Vault sync failed (exit $?)" >> "$LOG"
fi

# 3. Promote approved lessons from vault
echo "[gleaner-cron] Checking for approvals..." >&2
if $PYTHON "$SCRIPTS/craft-lessons-promote.py" >> "$LOG" 2>&1; then
    echo "[gleaner-cron] Promotion check completed." >&2
else
    echo "[gleaner-cron] Promotion check failed (exit $?)." >&2
    echo "- Promotion check failed (exit $?)" >> "$LOG"
fi

# 4. Re-sync vault after promotion
$PYTHON "$SCRIPTS/craft-lessons-vault-sync.py" >> "$LOG" 2>&1 || true

echo "## $TIMESTAMP — Gleaner cron complete" >> "$LOG"
echo "[gleaner-cron] Done." >&2