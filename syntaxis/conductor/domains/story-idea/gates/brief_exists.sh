#!/bin/bash
# Gate: brief_exists
# Checks that <project>/idea/brief.md exists, has required frontmatter keys,
# and has a non-empty ## Premise section.
#
# Context: GATE_PARAM_SLUG or CONDUCTOR_GATE_CONTEXT_FILE.
# Exit 0 = pass, Exit 1 = fail.

set -euo pipefail

PYTHON="/Library/Frameworks/Python.framework/Versions/3.11/bin/python3"
LOOM_SCRIPTS="$HOME/.openclaw/workspace/projects/the-loom/scripts"
GATE_DIR="$(cd "$(dirname "$0")" && pwd)"

slug=$($PYTHON "$GATE_DIR/_resolve_slug.py" 2>/dev/null || echo "")

if [ -z "$slug" ]; then
  echo "FAIL: no slug param or derived slug in action stdout" >&2
  exit 1
fi

project_path=$(cd "$LOOM_SCRIPTS" && $PYTHON -c "
from loom_config import find_project
try:
    print(str(find_project('$slug')))
except Exception:
    print('')
" 2>/dev/null)

if [ -z "$project_path" ]; then
  echo "FAIL: project '$slug' not found" >&2
  exit 1
fi

brief_path="$project_path/idea/brief.md"
if [ ! -f "$brief_path" ]; then
  echo "FAIL: brief.md not found at $brief_path" >&2
  exit 1
fi

# Run Python helper for frontmatter and premise validation
$PYTHON "$GATE_DIR/brief_exists.py" "$brief_path" || exit 1
