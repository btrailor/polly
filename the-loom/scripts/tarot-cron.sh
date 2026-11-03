#!/bin/bash
#
# The Loom — Tarot Draw Cron Wrapper
#
# Runs the tarot daily draw and prints the reading to stdout.
# The OpenClaw cron system handles delivery to the session.
#
# Schedule: daily at 07:00 EDT (before the writing session)
# Weekly draw: Mondays at 07:00 EDT (replaces daily on Monday)
# Monthly draw: 1st of month at 07:00 EDT (replaces daily/weekly)
#
# Logs to index/cron-log.md
#
# Usage:
#   tarot-cron.sh              # auto-detects daily/weekly/monthly from date
#   tarot-cron.sh --spread daily   # force daily
#
# Environment:
#   TAROT_PROJECT   — story project slug (default: quarry)
#   TAROT_NO_STORY  — if set to "1", skip story-tracker
#   TAROT_NO_CORPUS — if set to "1", skip Incisive corpus query

set -euo pipefail

PYTHON="/Library/Frameworks/Python.framework/Versions/3.11/bin/python3"
LOOM_DIR="$HOME/.openclaw/workspace/projects/the-loom"
SCRIPTS="$LOOM_DIR/scripts"
LOG="$LOOM_DIR/index/cron-log.md"
TAROT_DRAW="$SCRIPTS/tarot-draw.py"

TIMESTAMP=$(date "+%Y-%m-%d %H:%M %Z")
DAY_OF_MONTH=$(date "+%-d")
DAY_OF_WEEK=$(date "+%u")  # 1=Monday

# Default project
PROJECT="${TAROT_PROJECT:-quarry}"

# Determine spread type unless overridden
SPREAD=""
if [ $# -gt 1 ] && [ "$1" = "--spread" ]; then
    SPREAD="$2"
elif [ "$DAY_OF_MONTH" -eq 1 ]; then
    SPREAD="monthly"
elif [ "$DAY_OF_WEEK" -eq 1 ]; then
    SPREAD="weekly"
else
    SPREAD="daily"
fi

echo "" >> "$LOG"
echo "## $TIMESTAMP — Tarot draw cron started (spread: $SPREAD)" >> "$LOG"

# Build args
ARGS="--spread $SPREAD"

if [ "${TAROT_NO_STORY:-0}" = "1" ]; then
    ARGS="$ARGS --no-story"
else
    ARGS="$ARGS --project $PROJECT"
fi

if [ "${TAROT_NO_CORPUS:-0}" = "1" ]; then
    ARGS="$ARGS --no-corpus"
fi

echo "[tarot-cron] Running tarot-draw.py $ARGS..." >&2
if $PYTHON "$TAROT_DRAW" $ARGS 2>>"$LOG"; then
    echo "[tarot-cron] Tarot draw completed." >&2
    echo "## $TIMESTAMP — Tarot draw cron complete (spread: $SPREAD)" >> "$LOG"
else
    EXIT_CODE=$?
    echo "[tarot-cron] Tarot draw failed (exit $EXIT_CODE)" >&2
    echo "## $TIMESTAMP — Tarot draw cron FAILED (exit $EXIT_CODE)" >> "$LOG"
fi