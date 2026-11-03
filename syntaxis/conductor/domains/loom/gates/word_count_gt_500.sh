#!/bin/bash
# Gate: word_count_gt_500
# Checks that the most recently created scene file has a word count > 500
# in its frontmatter (or by counting words in the body if frontmatter
# word_count is missing).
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
  echo "FAIL: no project param" >&2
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

latest=$(ls -t "$scenes_dir"/*.md 2>/dev/null | head -1)
if [ -z "$latest" ]; then
  echo "FAIL: no scene files found in $scenes_dir" >&2
  exit 1
fi

$PYTHON -c "
import re, sys
from pathlib import Path

path = Path('$latest')
text = path.read_text(encoding='utf-8', errors='replace')

# Try frontmatter word_count first
wc = None
if text.startswith('---'):
    end = text.find('---', 3)
    if end > 0:
        m = re.search(r'word_count:\s*(\d+)', text[3:end])
        if m:
            wc = int(m.group(1))

# Fallback: count words in body (after frontmatter)
if wc is None:
    body = text
    if text.startswith('---'):
        end = text.find('---', 3)
        if end > 0:
            body = text[end+3:]
    wc = len(re.findall(r'\b\w+\b', body))

if wc > 500:
    print(f'PASS: word count = {wc}')
    sys.exit(0)
else:
    print(f'FAIL: word count = {wc} (need > 500)', file=sys.stderr)
    sys.exit(1)
" || exit 1