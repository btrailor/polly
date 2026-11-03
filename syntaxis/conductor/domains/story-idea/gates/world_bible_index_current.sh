#!/bin/bash
# Gate: world_bible_index_current
# Verifies that <project>/world-bible/world-bible.md exists and its mtime
# is >= the newest mtime of any domain .md file under world-bible/.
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

wb_dir="$project_path/world-bible"
index_path="$wb_dir/world-bible.md"

if [ ! -f "$index_path" ]; then
  echo "FAIL: $index_path does not exist" >&2
  exit 1
fi

index_mtime=$(stat -f %m "$index_path" 2>/dev/null || stat -c %Y "$index_path" 2>/dev/null)

newest_domain_mtime=0
while IFS= read -r -d '' f; do
  m=$(stat -f %m "$f" 2>/dev/null || stat -c %Y "$f" 2>/dev/null)
  if [ "$m" -gt "$newest_domain_mtime" ]; then
    newest_domain_mtime="$m"
  fi
done < <(find "$wb_dir" -maxdepth 2 -name "*.md" -type f -print0)

if [ "$index_mtime" -ge "$newest_domain_mtime" ]; then
  echo "PASS: world-bible.md is current (index mtime=$index_mtime, newest domain mtime=$newest_domain_mtime)"
  exit 0
else
  echo "FAIL: world-bible.md is stale (index mtime=$index_mtime, newest domain mtime=$newest_domain_mtime)" >&2
  exit 1
fi
