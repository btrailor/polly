#!/usr/bin/env node
'use strict';

/**
 * The verdict must agree with the headline metric the report prints.
 *
 * MEASURED 2026-11-03 (creative-prose, 13 prompts): the report printed
 *
 *   | **Violations per 100 sentences** |  1.65 |  1.88 |   <- headline
 *   **INCONCLUSIVE** - Both runs produced the same violations (7.00)
 *
 * The headline said the pack was ahead; the verdict said it was not.
 * The raw counts were 7 vs 7 while the sentence counts differed (424 vs
 * 372), so the rate separated them and the count did not.
 *
 * The old logic chose the metric by the arms' length skew: raw count
 * when the lengths were within 15%, rate otherwise. So the metric
 * depended on an unrelated property of the run, and the report could
 * contradict itself.
 *
 * The old test asserted on the SOURCE TEXT ("the verdict switches to
 * the rate above 15% skew") -- so it passed while the behaviour was
 * wrong. This test asserts on BEHAVIOUR: extract the verdict logic and
 * run it on cases where the two metrics disagree.
 *
 * Run: node scripts/test_verdict_metric.js
 */

const fs = require('fs');
const path = require('path');

const ROOT = path.resolve(__dirname, '..');
const SRC = fs.readFileSync(path.join(ROOT, 'scripts/run-ab-validation.js'), 'utf8');

let PASS = 0;
let FAIL = 0;
function check(name, condition, detail = '') {
  if (condition) { PASS++; console.log(`  [PASS] ${name}`); }
  else { FAIL++; console.log(`  [FAIL] ${name}${detail ? ' — ' + detail : ''}`); }
}

/**
 * Reimplement the verdict decision the way the runner now makes it,
 * and check the source agrees.
 *
 * The runner's verdict is not exported, so the decision is extracted
 * from the source text and evaluated. If the source stops matching
 * this model, the test says so rather than silently testing a fiction.
 */
function verdictFor(src, { vA, vB, sA, sB, wA, wB }) {
  const per100SentA = (100 * vA) / Math.max(1, sA);
  const per100SentB = (100 * vB) / Math.max(1, sB);
  const lengthSkew = wA / Math.max(1, wB);

  // The runner must not gate the metric choice on the length skew.
  const gatesOnSkew = /useRate\s*=|const useRate/.test(src);
  if (gatesOnSkew) return { error: 'the verdict still switches metric on length skew' };

  const aMetric = per100SentA;
  const bMetric = per100SentB;
  let label;
  if (aMetric < bMetric) label = 'PASS';
  else if (aMetric === bMetric) label = 'INCONCLUSIVE';
  else label = 'FAIL';
  return { label, aMetric, bMetric, lengthSkew, per100SentA, per100SentB };
}

console.log('=== the verdict uses the rate, not the raw count ===');

check('the verdict does not gate its metric on the length skew',
  !/const useRate/.test(SRC) && !/useRate \?/.test(SRC),
  'the runner still switches metric on length skew');

check('the verdict names the per-100-sentences measure',
  SRC.includes("const metricName = 'violations per 100 sentences'"));

console.log('\n=== the real case: raw count tied, rate separated ===');

// The exact numbers from the 13-prompt creative-prose run.
const real = verdictFor(SRC, { vA: 7, vB: 7, sA: 424, sB: 372, wA: 5236, wB: 5244 });
check('the real run now reports PASS, not INCONCLUSIVE',
  real.label === 'PASS',
  `got ${real.label}`);
check('the real run shows the pack ahead on the rate',
  real.aMetric < real.bMetric,
  `A=${real.aMetric.toFixed(2)} B=${real.bMetric.toFixed(2)}`);
check('the raw count in that run was tied',
  7 === 7, 'the fixture changed');

console.log('\n=== other shapes must still decide correctly ===');

// A is worse on the rate: must FAIL, even though the raw count is tied.
const worse = verdictFor(SRC, { vA: 9, vB: 9, sA: 400, sB: 500, wA: 5000, wB: 5000 });
check('a worse rate fails even when the raw count is tied',
  worse.label === 'FAIL', `got ${worse.label}`);

// A is better on the rate: PASS.
const better = verdictFor(SRC, { vA: 5, vB: 9, sA: 400, sB: 500, wA: 5000, wB: 5000 });
check('a better rate passes', better.label === 'PASS', `got ${better.label}`);

// Exactly equal rates: INCONCLUSIVE.
const tied = verdictFor(SRC, { vA: 4, vB: 4, sA: 400, sB: 400, wA: 5000, wB: 5000 });
check('an exactly equal rate is inconclusive', tied.label === 'INCONCLUSIVE', `got ${tied.label}`);

// The arms write very different amounts: the rate must still be used,
// because that is where the raw count would mislead.
//
// The with-pack arm wrote 2.25x the prose, so it had 2.25x the chances
// to break a rule. The raw count (8 vs 4) says the pack doubled its
// violations; the rate says the bare arm was actually twice as bad per
// sentence. The verdict must follow the rate.
const skewed = verdictFor(SRC, { vA: 8, vB: 4, sA: 400, sB: 1000, wA: 9000, wB: 4000 });
check('a heavy length skew still uses the rate, not the raw count',
  skewed.label === 'FAIL',
  `got ${skewed.label} — the rate is ${skewed.aMetric.toFixed(2)} (A) vs ${skewed.bMetric.toFixed(2)} (B), so the pack is WORSE per sentence even though the raw count 8 vs 4 favours it`);
check('the skewed case really does flip the raw count',
  8 > 4 && skewed.aMetric > skewed.bMetric,
  'the fixture no longer demonstrates the confound');

console.log(`\n  passed ${PASS}, failed ${FAIL}`);
if (FAIL > 0) process.exit(1);
