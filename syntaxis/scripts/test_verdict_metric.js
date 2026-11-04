#!/usr/bin/env node
'use strict';

/**
 * DEPRECATED: behavioural verdict tests have moved to test_ab_length.js.
 *
 * This file is kept as a compatibility shim so existing references and
 * the original commit history remain meaningful. It runs a minimal
 * sanity check that the runner's verdict block still names the right
 * metric and no longer gates on length skew.
 *
 * The real behavioural coverage (raw-count tie but rate-separated,
 * worse rate fails, heavy skew still uses rate, etc.) is now in
 * scripts/test_ab_length.js alongside the wiring assertions, because the
 * contract is the runner's behaviour, not a separate source-text test.
 */

const fs = require('fs');
const path = require('path');

let PASS = 0;
let FAIL = 0;
function check(name, condition, detail = '') {
  if (condition) { PASS++; console.log(`  [PASS] ${name}`); }
  else { FAIL++; console.log(`  [FAIL] ${name}${detail ? ' — ' + detail : ''}`); }
}

const SRC = fs.readFileSync(path.join(__dirname, 'run-ab-validation.js'), 'utf8');

console.log('=== the verdict block still uses the per-100-sentences measure ===');
check('the verdict does not gate its metric on the length skew',
  !/const useRate/.test(SRC) && !/useRate \?/.test(SRC),
  'the runner still switches metric on length skew');
check('the verdict names the per-100-sentences measure',
  SRC.includes("const metricName = 'violations per 100 sentences'"));

console.log(`\n  passed ${PASS}, failed ${FAIL}`);
if (FAIL > 0) process.exit(1);
