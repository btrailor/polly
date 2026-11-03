#!/bin/bash
# Gate: scene_file_exists
# Checks that a scene file was created in the project's scenes/ directory.
#
# Context is passed via CONDUCTOR_GATE_CONTEXT_FILE (path to JSON file).
# Scalar params are also available as GATE_PARAM_<KEY> env vars.
#
# Exit 0 = pass, Exit 1 = fail

set -euo pipefail

PYTHON="/Library/Frameworks/Python.framework/Versions/3.11/bin/python3"
LOOM_SCRIPTS="$HOME/.openclaw/workspace/projects/the-loom/scripts"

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
  echo "FAIL: no project param in context" >&2
  exit 1
fi

# Find the scenes directory using loom_config's find_project for nested support
# (e.g. Stories/Underlight/Quarry/ — not just Stories/quarry/)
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

count=$(find "$scenes_dir" -name "*.md" -maxdepth 1 2>/dev/null | wc -l | tr -d ' ')
if [ "$count" -gt 0 ]; then
  echo "PASS: $count scene files in $scenes_dir"
  exit 0
else
  echo "FAIL: no scene files found in $scenes_dir" >&2
  exit 1
fi