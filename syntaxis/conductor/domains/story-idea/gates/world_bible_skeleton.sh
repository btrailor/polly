#!/bin/bash
# Gate: world_bible_skeleton
# Verifies that <project>/world-bible/ exists, contains world-bible.md,
# has all 11 domain subdirs, has a characters/ subdir, and that
# <project>/project.json exists.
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

required_domains=(genre geography societies culture history myth religion magic technology collapse tropes)
missing=()

for dom in "${required_domains[@]}"; do
  if [ ! -d "$project_path/world-bible/$dom" ]; then
    missing+=("$dom")
  fi
done

if [ ! -f "$project_path/world-bible/world-bible.md" ]; then
  echo "FAIL: world-bible.md index missing" >&2
  exit 1
fi

if [ ! -d "$project_path/world-bible/characters" ]; then
  echo "FAIL: world-bible/characters/ subdir missing" >&2
  exit 1
fi

if [ ${#missing[@]} -gt 0 ]; then
  echo "FAIL: missing world-bible domain subdirs: ${missing[*]}" >&2
  exit 1
fi

if [ ! -f "$project_path/project.json" ]; then
  echo "FAIL: project.json missing" >&2
  exit 1
fi

echo "PASS: world-bible skeleton complete at $project_path/world-bible/"
exit 0
