#!/bin/bash
# state-gen.sh — State-map generator template
#
# Scans the domain workspace and emits compact JSON to stdout.
# The conductor (and Polly-Router probe) uses this to give the model
# current state before deciding what action to take.
#
# Environment:
#   CONDUCTOR_WORKSPACE — working directory
#   CONDUCTOR_DOMAIN    — domain id
#
# Output: compact JSON on stdout. Keep it under 4000 chars — the
# conductor truncates to fit the model's context window.
#
# This template shows the pattern. Replace the scanning logic with
# whatever makes sense for your domain.

set -euo pipefail

# ─── Example: scan for project files ────────────────────────────────────────
# A typical state-gen scans for:
#   - What projects/files exist in the workspace
#   - Status of each (in progress, complete, pending)
#   - Service health (is the build tool running? is the API up?)
#   - Any pending or failed items from previous runs
#
# Replace this section with your own scanning logic.

PROJECT_DIR="${CONDUCTOR_WORKSPACE:-.}"

# Example: count files by status
# files_total=$(find "$PROJECT_DIR" -type f -name "*.md" 2>/dev/null | wc -l | tr -d ' ')
# files_draft=$(grep -rl 'status: draft' "$PROJECT_DIR" 2>/dev/null | wc -l | tr -d ' ')

# ─── Output JSON ───────────────────────────────────────────────────────────
# Emit a compact JSON object. The conductor parses this and injects
# it into the model's system prompt as "CURRENT STATE".

cat <<EOF
{
  "domain": "${CONDUCTOR_DOMAIN:-my-domain}",
  "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "workspace": "${CONDUCTOR_WORKSPACE:-.}",
  "items": [],
  "pending": [],
  "services": {}
}
EOF