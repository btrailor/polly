#!/bin/bash
# gate example: file_exists
#
# A decision gate checks whether an action produced the expected output.
# Gates receive context via environment variables:
#   CONDUCTOR_GATE_CONTEXT_FILE — path to a JSON file with full context
#   GATE_PARAM_<KEY>            — individual params (e.g. GATE_PARAM_PROJECT)
#   GATE_ACTION_ID              — the action that was executed
#   GATE_EXIT_CODE              — exit code from the action
#   GATE_STDOUT                 — stdout from the action (first 4000 chars)
#   CONDUCTOR_WORKSPACE         — workspace path
#
# Exit 0 = pass, Exit 1 = fail. Print a message to stdout (pass) or stderr (fail).
#
# This template checks that a file exists at a path derived from params.
# Replace the path logic with whatever makes sense for your domain.

set -euo pipefail

# Read params from env vars (set by the conductor or agent)
project="${GATE_PARAM_PROJECT:-}"
output_dir="${GATE_PARAM_OUTPUT_DIR:-${CONDUCTOR_WORKSPACE:-.}/output}"

if [ -z "$project" ]; then
  # Fall back to reading from the context file
  if [ -n "${CONDUCTOR_GATE_CONTEXT_FILE:-}" ]; then
    project=$(python3 -c "
import json
with open('$CONDUCTOR_GATE_CONTEXT_FILE') as f:
    d = json.load(f)
print(d.get('params', {}).get('project', ''))
" 2>/dev/null || echo "")
  fi
fi

if [ -z "$project" ]; then
  echo "FAIL: no project param in context" >&2
  exit 1
fi

# Check that the expected output file exists
output_file="${output_dir}/${project}.md"
if [ -f "$output_file" ]; then
  echo "PASS: output file exists at $output_file"
  exit 0
else
  echo "FAIL: expected output file not found at $output_file" >&2
  exit 1
fi