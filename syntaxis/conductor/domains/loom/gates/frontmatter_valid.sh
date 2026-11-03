#!/bin/bash
# Gate: frontmatter_valid
# Checks that the most recently created scene file has valid YAML frontmatter
# with required fields (scene, title, status, pov, word_count) and that
# pov, setting, and arc_beat have non-empty values.
#
# Context is passed via CONDUCTOR_GATE_CONTEXT_FILE (path to JSON file).
# Scalar params are also available as GATE_PARAM_<KEY> env vars.
#
# Exit 0 = pass, Exit 1 = fail

set -euo pipefail

PYTHON="/Library/Frameworks/Python.framework/Versions/3.11/bin/python3"
LOOM_SCRIPTS="$HOME/.openclaw/workspace/projects/the-loom/scripts"
GATE_DIR="$(cd "$(dirname "$0")" && pwd)"

project="${GATE_PARAM_PROJECT:-}"

if [ -z "$project" ] && [ -n "${CONDUCTOR_GATE_CONTEXT_FILE:-}" ]; then
  project=$($PYTHON -c "
import json
with open('$CONDUCTOR_GATE_CONTEXT_FILE') as f:
    d = json.load(f)
print(d.get('params', {}).get('project', ''))
" 2>/dev/null || echo "")
fi

if [ -z "$project" ]; then
  echo "FAIL: no project param" >&2
  exit 1
fi

# Find the scenes directory using loom_config's find_project for nested support
scenes_dir=$(cd "$LOOM_SCRIPTS" && $PYTHON -c "
from loom_config import find_project
try:
    p = find_project('$project')
    s = p / 'scenes'
    if s.is_dir():
        print(str(s))
except Exception:
    pass
" 2>/dev/null)

if [ -z "$scenes_dir" ]; then
  echo "FAIL: no scenes directory found for project '$project'" >&2
  exit 1
fi

# Find the most recently modified .md file
latest=$(ls -t "$scenes_dir"/*.md 2>/dev/null | head -1)
if [ -z "$latest" ]; then
  echo "FAIL: no .md files in $scenes_dir" >&2
  exit 1
fi

# Run the Python validation helper
$PYTHON "$GATE_DIR/frontmatter_valid.py" "$latest" || exit 1
