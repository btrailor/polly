#!/bin/zsh
echo "=== python suites ==="
cd /Users/brettgershon/.openclaw/workspace/projects/syntaxis || exit 1
for t in conductor/test_d10_injection.py conductor/test_d11_state_map.py \
         conductor/test_flow_params.py conductor/test_conductor_termination.py \
         conductor/test_flow_gate.py conductor/flow_runner_test.py \
         conductor/test_flow_epitome.py conductor/test_flow_fallback.py \
         conductor/test_flow_step_refs.py; do
  printf "  %-42s " "$t"
  if /usr/bin/python3 "$t" >/dev/null 2>&1; then echo "PASS"; else echo "FAIL"; fi
done
echo
echo "=== js suites ==="
cd /Users/brettgershon/.openclaw/workspace/projects/syntaxis || exit 1
for t in runtime/js/contextBudget.test.js runtime/js/scaffolds.test.js \
         runtime/js/test_select.js runtime/js/test_density_pool.js \
         scripts/test_ab_checks.js scripts/test_pack_guidance.js; do
  printf "  %-42s " "$t"
  if node "$t" >/dev/null 2>&1; then echo "PASS"; else echo "FAIL"; fi
done
