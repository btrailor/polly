#!/bin/zsh
# run_all_tests.sh — every test suite in the Syntaxis repo.
#
# Lives in the repo rather than /tmp, because a suite that only exists
# in a scratch directory is a suite that will be forgotten. The plugin's
# two test files were written and never wired in, so a regression in the
# self-check would not have been caught by "run all the tests".
#
# Usage: scripts/run_all_tests.sh

set -uo pipefail

cd "$(dirname "$0")/.." || exit 1
ROOT="$(pwd)"

FAILED=0

echo "=== python suites ==="
for t in conductor/test_d10_injection.py conductor/test_d11_state_map.py \
         conductor/test_flow_params.py conductor/test_conductor_termination.py \
         conductor/test_flow_gate.py conductor/flow_runner_test.py \
         conductor/test_flow_epitome.py conductor/test_flow_fallback.py \
         conductor/test_flow_step_refs.py; do
  printf "  %-42s " "$t"
  if /usr/bin/python3 "$t" >/dev/null 2>&1; then echo "PASS"; else echo "FAIL"; FAILED=1; fi
done

echo
echo "=== js suites ==="
for t in runtime/js/contextBudget.test.js runtime/js/scaffolds.test.js \
         runtime/js/test_select.js runtime/js/test_density_pool.js \
         scripts/test_ab_checks.js scripts/test_pack_guidance.js \
         scripts/test_ab_length.js scripts/test_pack_self_consistency.js \
         scripts/test_opportunity_adjusted.js scripts/test_rule_id_stability.js \
         scripts/test_rule_id_references.js \
         scripts/test_prose_self_check_parity.js \
         scripts/test_pack_resolution.js \
         scripts/test_fold_back_triage.js \
         scripts/test_ground_truth_harness.js \
         scripts/test_adverbs_check.js \
         scripts/test_scaffold_pack.js \
         scripts/test_verdict_metric.js \
         scripts/test_regex_flags_guard.js \
         scripts/test_thought_tag_rule.js \
         scripts/test_check_false_positives.js \
         scripts/test_delivery_wire.js \
         scripts/test_norns_wire.js; do
  printf "  %-42s " "$t"
  if node "$t" >/dev/null 2>&1; then echo "PASS"; else echo "FAIL"; FAILED=1; fi
done

# The plugin's handler test needs TypeScript stripping, because the
# plugin itself is TypeScript.
echo
echo "=== plugin suites (typescript) ==="
for t in scripts/test_plugin_handler.js; do
  printf "  %-42s " "$t"
  if node --experimental-strip-types "$t" >/dev/null 2>&1; then echo "PASS"; else echo "FAIL"; FAILED=1; fi
done

# The delivery wire, driven against the LIVE plugin module -- the same
# file the gateway loads, through the same TypeScript-stripping loader.
printf "  %-42s " "scripts/verify_live_delivery.js"
if node --experimental-strip-types scripts/verify_live_delivery.js >/dev/null 2>&1; then
  echo "PASS"
else
  echo "FAIL"; FAILED=1
fi

echo
if [ "$FAILED" -eq 0 ]; then
  echo "ALL SUITES PASS"
else
  echo "SOME SUITES FAILED"
fi
exit "$FAILED"
