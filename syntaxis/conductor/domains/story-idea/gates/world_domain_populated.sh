#!/bin/bash
# Gate: world_domain_populated
# For GATE_PARAM_DOMAIN=<domain>, checks that at least one .md file in
# <project>/world-bible/<domain>/ has word count >= 200 and valid frontmatter.
#
# Context: GATE_PARAM_SLUG + GATE_PARAM_DOMAIN, or CONDUCTOR_GATE_CONTEXT_FILE.
# Exit 0 = pass, Exit 1 = fail.

set -euo pipefail

PYTHON="/Library/Frameworks/Python.framework/Versions/3.11/bin/python3"
LOOM_SCRIPTS="$HOME/.openclaw/workspace/projects/the-loom/scripts"
GATE_DIR="$(cd "$(dirname "$0")" && pwd)"

slug=$($PYTHON "$GATE_DIR/_resolve_slug.py" 2>/dev/null || echo "")

domain="${GATE_PARAM_DOMAIN:-}"
if [ -z "$domain" ] && [ -n "${CONDUCTOR_GATE_CONTEXT_FILE:-}" ]; then
  domain=$($PYTHON -c "
import json
with open('${CONDUCTOR_GATE_CONTEXT_FILE}') as f:
    d = json.load(f)
print(d.get('params', {}).get('domain', ''))
" 2>/dev/null || echo "")
fi

if [ -z "$slug" ] || [ -z "$domain" ]; then
  echo "FAIL: missing slug or domain param" >&2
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

$PYTHON "$GATE_DIR/world_domain_populated.py" "$project_path/world-bible" "$domain" || exit 1
