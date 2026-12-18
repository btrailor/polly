#!/bin/zsh
# Regression tests for the retrain pipeline's step 9 (eval + promotion gate).
#
# WHY THESE EXIST
# ---------------
# The v2 retrain completed steps 1-8 and then STOPPED at step 9 with no
# error message anywhere. Two separate defects combined to make the
# failure invisible:
#
#   1. `EVAL_OUTPUT=$("${EVAL_CMD[@]}" 2>&1)` under `set -euo pipefail`
#      aborts the script the moment the command exits non-zero, and the
#      output went into the variable instead of the log. A failed eval
#      took the whole pipeline down silently.
#
#   2. `parse_acceptable_score` used `grep -E "acceptable\s+[:=]"`.
#      macOS ships BSD grep, where \s is not a valid ERE escape -- it
#      matches nothing. So the score was never parsed, and under
#      pipefail the empty grep failed the command substitution.
#
# These tests run the REAL functions from retrain_router.sh, not a copy,
# so they cannot drift from what the pipeline actually does.

set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
SCRIPT="${SCRIPT_DIR}/retrain_router.sh"

PASS=0
FAIL=0

ok() { PASS=$((PASS + 1)); print "  ok   - $1"; }
no() { FAIL=$((FAIL + 1)); print "  FAIL - $1"; }

# Extract a single function from the script and eval it, so the test
# exercises the shipped code rather than a duplicate of it.
load_function() {
    local fname="$1"
    local body
    body=$(awk -v fn="$fname" '
        $0 ~ "^" fn "\\(\\)" { infn = 1 }
        infn { print }
        infn && /^}/ { exit }
    ' "$SCRIPT")
    if [[ -z "$body" ]]; then
        print "  FAIL - could not extract function $fname from $SCRIPT"
        FAIL=$((FAIL + 1))
        return 1
    fi
    eval "$body"
}

print "retrain step 9 regression tests"
print ""

# --- parse_acceptable_score ------------------------------------------------
load_function parse_acceptable_score || exit 1

REAL_OUTPUT='  action_exact:     54 /   55  (98.2%)
  params_exact:     32 /   55  (58.2%)
  acceptable:       54 /   55  (98.2%)'

SCORE=$(parse_acceptable_score "$REAL_OUTPUT")
if [[ "$SCORE" == "54" ]]; then
    ok "parses the acceptable count from real eval output"
else
    no "parses the acceptable count from real eval output (got '$SCORE', want '54')"
fi

# The pattern must work in BSD grep. \s does not.
#
# This test checks the PATTERN IN THE SCRIPT, not a pattern written here
# -- otherwise it passes even when the script still has the broken \s.
# Extract the pattern with plain string operations, not grep -o: the
# pattern contains `[[:space:]]`, which grep -o treats as a character
# class and mangles.
# Skip COMMENTS: the file documents the broken `\s` pattern in a comment,
# and grep would match that first.
SCRIPT_PATTERN=$(grep -v '^[[:space:]]*#' "$SCRIPT" | grep 'grep -E "acceptable' | head -1)
SCRIPT_REGEX="${SCRIPT_PATTERN#*grep -E \"}"
SCRIPT_REGEX="${SCRIPT_REGEX%%\"*}"
if [[ -n "$SCRIPT_REGEX" ]] \
   && echo "$REAL_OUTPUT" | grep -qE "$SCRIPT_REGEX"; then
    ok "the score pattern in the script matches under BSD grep"
else
    no "the score pattern in the script matches under BSD grep (found: $SCRIPT_REGEX)"
fi

# A no-match must NOT kill the caller under set -euo pipefail.
(
    set -euo pipefail
    SCORE=$(parse_acceptable_score "nothing relevant here")
    exit 0
)
if [[ $? -eq 0 ]]; then
    ok "a missing score does not abort a set -e caller"
else
    no "a missing score does not abort a set -e caller"
fi

# --- the step 9 invocation pattern ----------------------------------------
# The real script must capture the exit status instead of letting a
# non-zero status abort the run.
if grep -qE 'EVAL_OUTPUT=.*\|\| *EVAL_STATUS=\$\?' "$SCRIPT"; then
    ok "step 9 captures the eval exit status instead of dying on it"
else
    no "step 9 captures the eval exit status instead of dying on it"
fi

# The script must not use a bare command substitution in CODE. The old
# pattern is still present in a COMMENT (it documents what went wrong),
# so strip comments before matching.
CODE_ONLY=$(grep -v '^[[:space:]]*#' "$SCRIPT")
if echo "$CODE_ONLY" | grep -qE 'EVAL_OUTPUT=\$\("\$\{EVAL_CMD\[@\]\}" 2>&1\)$'; then
    no "step 9 still uses a bare command substitution under set -e"
else
    ok "step 9 no longer uses a bare command substitution under set -e"
fi

# The script must set -e, because that is what made the failure lethal.
if grep -qE "^set -euo pipefail" "$SCRIPT"; then
    ok "the script still runs under set -euo pipefail (the hazard is real)"
else
    no "the script still runs under set -euo pipefail"
fi

# --- the promotion gate ----------------------------------------------------
# A missing score must not promote, and must not crash the comparison.
if grep -qE '\[\[ -n "\$ACCEPTABLE" \]\]' "$SCRIPT"; then
    ok "the promotion gate requires a non-empty score"
else
    no "the promotion gate requires a non-empty score"
fi

print ""
print "passed: $PASS   failed: $FAIL"
[[ "$FAIL" -eq 0 ]]
