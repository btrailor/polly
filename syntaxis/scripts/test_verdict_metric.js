#!/usr/bin/env node
'use strict';

/**
 * The verdict's logic lives ONCE, and both the runner and the tests use it.
 *
 * MEASURED 2026-11-04. Two generations of this file, and the second one
 * was also not good enough:
 *
 * 1. The FIRST version asserted the runner's SOURCE CONTAINED the
 *    string "Math.abs(lengthSkew - 1) > 0.15". It passed while the
 *    behaviour was WRONG, and it had to be edited when the behaviour was
 *    corrected. A test that pins the implementation rather than the
 *    decision fails on the fix and passes on the bug.
 *
 * 2. The SECOND version RECONSTRUCTED the verdict logic inside the test
 *    file. That was no better: with the original bug deliberately
 *    reintroduced, every BEHAVIOURAL assertion still passed, because
 *    the test was exercising its own copy of the logic. A mirror of the
 *    logic is not the logic.
 *
 * NOW: the logic lives in scripts/verdict_metric.js. The runner imports
 * it and this test imports it, so breaking it breaks both. That is the
 * property the source-text assertion was standing in for.
 *
 * The behavioural coverage lives in scripts/test_ab_length.js, which
 * asserts on the real module's output across several cases including the
 * exact numbers from the 13-prompt creative-prose run.
 *
 * Run: node scripts/test_verdict_metric.js
 */

const fs = require('fs');
const path = require('path');
const { computeVerdict } = require('./verdict_metric');

let PASS = 0;
let FAIL = 0;
function check(name, condition, detail = '') {
  if (condition) { PASS++; console.log(`  [PASS] ${name}`); }
  else { FAIL++; console.log(`  [FAIL] ${name}${detail ? ' — ' + detail : ''}`); }
}

const RUNNER = path.join(__dirname, 'run-ab-validation.js');
const SRC = fs.readFileSync(RUNNER, 'utf8');

console.log('=== the runner USES the shared verdict module (wiring) ===');
// This is a legitimate wiring assertion: the whole point is that the
// runner must not have its own copy of the logic, and the source text
// is the only observable that tells us that. It is NOT standing in for
// a behavioural guarantee -- the behaviour is asserted below and in
// test_ab_length.js, against the shared module itself.
check('the runner imports the shared verdict module',
  /require\(['"]\.\/verdict_metric['"]\)/.test(SRC),
  'the runner does not import verdict_metric.js');
check('the runner has no local copy of the metric choice',
  !/const aMetric = per100SentA/.test(SRC) && !/const useRate/.test(SRC),
  'the runner still computes the metric itself');

console.log('\n=== the shared module decides correctly ===');
const real = computeVerdict({ vA: 7, vB: 7, sA: 424, sB: 372, wA: 5236, wB: 5244 });
check('the real 13-prompt run reads PASS',
  real.label === 'PASS', `got ${real.label}`);
check('the real run shows the pack ahead',
  real.aMetric < real.bMetric,
  `A=${real.aMetric.toFixed(2)} B=${real.bMetric.toFixed(2)}`);
check('the real run reports the 12% reduction',
  real.pct === 12, `got ${real.pct}%`);

const tied = computeVerdict({ vA: 4, vB: 4, sA: 400, sB: 400, wA: 5000, wB: 5000 });
check('an exactly equal rate is INCONCLUSIVE', tied.label === 'INCONCLUSIVE', `got ${tied.label}`);

const worse = computeVerdict({ vA: 9, vB: 9, sA: 400, sB: 500, wA: 5000, wB: 5000 });
check('a worse rate is FAIL even when the raw count ties',
  worse.label === 'FAIL', `got ${worse.label}`);

console.log(`\n  passed ${PASS}, failed ${FAIL}`);
if (FAIL > 0) process.exit(1);
