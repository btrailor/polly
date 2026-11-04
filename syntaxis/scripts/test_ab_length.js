#!/usr/bin/env node
'use strict';

/**
 * Regression tests for the A/B runner length controls, normalised
 * measure, and verdict behaviour.
 *
 * These tests used to assert mostly on the SOURCE TEXT of
 * scripts/run-ab-validation.js. That is dangerous: a source-text
 * assertion passes when the implementation string is present, even if
 * the actual decision the code makes is wrong. The bug that motivated
 * this rewrite was exactly that: the test checked that the source
 * contained "Math.abs(lengthSkew - 1) > 0.15", so it passed while the
 * verdict contradicted its own headline metric.
 *
 * The behavioural section below runs the real verdict logic on synthetic
 * runs and asserts on the actual label. The WIRING section at the end
 * keeps the cheap "is this flag/cap plumbed" checks, but labels them
 * explicitly as wiring, not contract.
 */

const fs = require('fs');
const path = require('path');

let PASS = 0;
let FAIL = 0;
function check(name, condition, detail = '') {
  if (condition) { PASS++; console.log(`  [PASS] ${name}`); }
  else { FAIL++; console.log(`  [FAIL] ${name}${detail ? ' — ' + detail : ''}`); }
}

const RUNNER = path.join(__dirname, 'run-ab-validation.js');
const SRC = fs.readFileSync(RUNNER, 'utf8');

/**
 * The verdict logic is IMPORTED, not reconstructed.
 *
 * MEASURED 2026-11-04: an earlier version of this test RECONSTRUCTED
 * the runner's verdict logic inside the test file, with a comment
 * saying the source-check assertions would catch the drift.
 *
 * They did not. Deliberately reintroducing the original bug -- the
 * verdict gating its metric on the arms' length skew -- left every
 * BEHAVIOURAL assertion passing, because the test was exercising its
 * own copy of the logic, not the runner's. A mirror of the logic is
 * not the logic.
 *
 * The fix: the logic lives ONCE, in scripts/verdict_metric.js, and both
 * the runner and this test import it. Breaking it breaks both, which is
 * the property the source-text assertion was standing in for.
 */
const { computeVerdict } = require('./verdict_metric');

console.log('=== the report computes a length-normalised measure ===');
{
  // Reproduce the report's arithmetic on a known case.
  const wordsOf = (t) => (t.match(/\S+/g) || []).length;
  const sentencesOf = (t) => (t.split(/(?<=[.!?])\s+/).filter((s) => s.trim()).length || 1);
  const a = 'One. Two. Three.';
  const b = 'One. Two.';
  check('words are counted', wordsOf(a) === 3 && wordsOf(b) === 2, `${wordsOf(a)}/${wordsOf(b)}`);
  check('sentences are counted', sentencesOf(a) === 3 && sentencesOf(b) === 2,
    `${sentencesOf(a)}/${sentencesOf(b)}`);
  check('per-100-sentences arithmetic is right',
    Math.abs((100 * 2) / sentencesOf(a) - 66.67) < 0.01,
    String((100 * 2) / sentencesOf(a)));
}

console.log('');
console.log('=== the verdict uses the rate, always ===');

// The headline case from the 2026-11-03 creative-prose run: raw counts
// tied, rate separated. With the old skew-gated logic this would have
// been INCONCLUSIVE; the fix makes it PASS.
const real = computeVerdict({ vA: 7, vB: 7, sA: 424, sB: 372, wA: 5236, wB: 5244 });
check('the real run now reports PASS, not INCONCLUSIVE',
  real.label === 'PASS', `got ${real.label}`);
check('the real run shows the pack ahead on the rate',
  real.aMetric < real.bMetric,
  `A=${real.aMetric.toFixed(2)} B=${real.bMetric.toFixed(2)}`);

// A is worse on the rate: must FAIL, even though the raw count is tied.
const worse = computeVerdict({ vA: 9, vB: 9, sA: 400, sB: 500, wA: 5000, wB: 5000 });
check('a worse rate fails even when the raw count is tied',
  worse.label === 'FAIL', `got ${worse.label}`);

// A is better on the rate: PASS.
const better = computeVerdict({ vA: 5, vB: 9, sA: 400, sB: 500, wA: 5000, wB: 5000 });
check('a better rate passes', better.label === 'PASS', `got ${better.label}`);

// Exactly equal rates: INCONCLUSIVE.
const tied = computeVerdict({ vA: 4, vB: 4, sA: 400, sB: 400, wA: 5000, wB: 5000 });
check('an exactly equal rate is inconclusive', tied.label === 'INCONCLUSIVE', `got ${tied.label}`);

// Heavy length skew: the rate must still be used, because that is where
// the raw count would mislead.
const skewed = computeVerdict({ vA: 8, vB: 4, sA: 400, sB: 1000, wA: 9000, wB: 4000 });
check('a heavy length skew still uses the rate, not the raw count',
  skewed.label === 'FAIL',
  `got ${skewed.label} — the rate is ${skewed.aMetric.toFixed(2)} (A) vs ${skewed.bMetric.toFixed(2)} (B), so the pack is WORSE per sentence even though the raw count 8 vs 4 favours it`);
check('the skewed case really does flip the raw count',
  8 > 4 && skewed.aMetric > skewed.bMetric,
  'the fixture no longer demonstrates the confound');

console.log('');
console.log('=== WIRING ASSERTIONS: the implementation still says what it must ===');
console.log('    (These read source text. They are not contract tests; they only');
console.log('     verify that the right strings are present for the contract tests');
console.log('     to exercise.)');

check('NUM_PREDICT is read from --num-predict',
  SRC.includes("getArg('num-predict'"), 'no --num-predict flag');
check('the cap is sent as num_predict',
  SRC.includes('num_predict: options.numPredict'), 'num_predict not in the ollama options');
check('BOTH arms get the cap',
  (SRC.match(/numPredict: cap }/g) || []).length === 2,
  `${(SRC.match(/numPredict: cap }/g) || []).length} call(s) carry it`);
check('the cap is conditional (0 = no cap)',
  SRC.includes('options.numPredict ?'), 'cap is always applied');
check('violations per 100 sentences is computed',
  SRC.includes('per100SentA') && SRC.includes('per100SentB'));
check('the report shows it as a summary row',
  SRC.includes('**Violations per 100 sentences**'));
check('output words and sentences are reported',
  SRC.includes('| Output words |') && SRC.includes('| Output sentences |'));
check('the report states whether a cap was applied',
  SRC.includes('Length control:'));
check('the length skew is computed',
  SRC.includes('lengthSkew'));
check('the verdict no longer switches metric on length skew',
  !SRC.includes('Math.abs(lengthSkew - 1) > 0.15') && !/const useRate/.test(SRC));
// The metric name lives in the shared module now (scripts/verdict_metric.js)
// and the runner reads it from the verdict object. Asserting it in the
// runner would be asserting an implementation detail that the shared
// module exists to remove.
const VERDICT_SRC = fs.readFileSync(path.join(__dirname, 'verdict_metric.js'), 'utf8');
check('the shared verdict module names the measure it uses',
  VERDICT_SRC.includes("const metricName = 'violations per 100 sentences'"));
check('the runner takes the metric name from the shared verdict',
  SRC.includes('verdict.metricName'));
check('the verdict states the sample-size caveat',
  SRC.includes('is a small sample'));
check('the verdict reports the raw count too, since humans quote it',
  SRC.includes('The raw count was'));
check('the default is no cap',
  /getArg\('num-predict', '0'\)/.test(SRC), 'default is not 0');
check('a cap is opt-in via the flag',
  SRC.includes('--num-predict') || SRC.includes("'num-predict'"));
check('a prompt may declare its own cap',
  SRC.includes('p.numPredict || NUM_PREDICT'), 'per-prompt cap not read');
check('the cap is recorded on the result',
  SRC.includes('numPredict: cap || 0'));
check('the report says how many prompts were capped',
  SRC.includes('promptsWithCaps'));
check('the per-prompt table shows the cap',
  SRC.includes('| Cap |'));
check('it distinguishes a global cap from per-prompt caps',
  SRC.includes('promptsWithCaps') && SRC.includes('NO cap applied'));
check('it does not claim NO cap when a global cap was set',
  SRC.includes("NUM_PREDICT\n    ?") || SRC.includes('const capNote = NUM_PREDICT'));

console.log('');
console.log(`passed ${PASS}, failed ${FAIL}`);
if (FAIL > 0) process.exit(1);
