#!/bin/bash
# Gate: project_dir_exists
# Resolves the project path via loom_config.find_project() and checks the
# directory exists. Supports nested World/Book layouts and workspace fallback.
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
    p = find_project('$slug')
    print(str(p))
except Exception as e:
    print('')
" 2>/dev/null)

if [ -z "$project_path" ]; then
  echo "FAIL: project '$slug' not found via loom_config.find_project()" >&2
  exit 1
fi

if [ -d "$project_path" ]; then
  echo "PASS: project dir exists at $project_path"
  exit 0
else
  echo "FAIL: resolved path is not a directory: $project_path" >&2
  exit 1
fi
