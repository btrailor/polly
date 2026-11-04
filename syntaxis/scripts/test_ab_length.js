#!/usr/bin/env node
'use strict';

/**
 * Regression tests for the A/B's length control and normalised measure.
 *
 * Measured 2026-11-03 on creative-prose: the with-pack arm wrote 1,730
 * words against the bare arm's 1,243 (1.39x) because it received ~40K
 * chars of extra context. The raw violation count therefore rewarded the
 * arm that happens to write LESS, and the verdict was partly an artefact
 * of length.
 *
 * These tests pin:
 *  - the length cap reaches the model call
 *  - the report computes violations per 100 sentences
 *  - the verdict switches to the rate when the arms' lengths skew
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
const src = fs.readFileSync(RUNNER, 'utf8');

console.log('=== the length cap is plumbed to the model call ===');
check('NUM_PREDICT is read from --num-predict',
  src.includes("getArg('num-predict'"), 'no --num-predict flag');
check('the cap is sent as num_predict',
  src.includes('num_predict: options.numPredict'), 'num_predict not in the ollama options');
check('BOTH arms get the cap',
  (src.match(/numPredict: cap }/g) || []).length === 2,
  `${(src.match(/numPredict: cap }/g) || []).length} call(s) carry it`);
check('the cap is conditional (0 = no cap)',
  src.includes('options.numPredict ?'), 'cap is always applied');

console.log('');
console.log('=== the report computes a length-normalised measure ===');
check('violations per 100 sentences is computed',
  src.includes('per100SentA') && src.includes('per100SentB'));
check('the report shows it as a summary row',
  src.includes('**Violations per 100 sentences**'));
check('output words and sentences are reported',
  src.includes('| Output words |') && src.includes('| Output sentences |'));
check('the report states whether a cap was applied',
  src.includes('Length control:'));

console.log('');
console.log('=== the verdict uses the rate, always ===');
check('the length skew is computed',
  src.includes('lengthSkew'));
// CHANGED 2026-11-03: the verdict used to switch between the raw count
// and the rate based on the arms' length skew, which let a report
// contradict its own headline metric (raw 7 vs 7 -> INCONCLUSIVE, while
// the rate read 1.65 vs 1.88 -> the pack ahead). The rate is now used
// unconditionally; the raw count is still reported alongside it.
check('the verdict no longer switches metric on length skew',
  !src.includes('Math.abs(lengthSkew - 1) > 0.15') && !/const useRate/.test(src));
check('the verdict names which measure it used',
  src.includes("const metricName = 'violations per 100 sentences'"));
check('the verdict states the sample-size caveat',
  src.includes('is a small sample'));
check('the verdict reports the raw count too, since humans quote it',
  src.includes('The raw count was'));

console.log('');
console.log('=== the measurement itself is correct ===');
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
console.log('=== the norns reference still behaves (no cap by default) ===');
check('the default is no cap',
  /getArg\('num-predict', '0'\)/.test(src), 'default is not 0');
check('a cap is opt-in via the flag',
  src.includes('--num-predict') || src.includes("'num-predict'"));

console.log('');
console.log('=== per-prompt caps are supported ===');
check('a prompt may declare its own cap',
  src.includes('p.numPredict || NUM_PREDICT'), 'per-prompt cap not read');
check('the cap is recorded on the result',
  src.includes('numPredict: cap || 0'));
check('the report says how many prompts were capped',
  src.includes('promptsWithCaps'));
check('the per-prompt table shows the cap',
  src.includes('| Cap |'));

console.log('');
console.log('=== the length-control note is truthful ===');
check('it distinguishes a global cap from per-prompt caps',
  src.includes('promptsWithCaps') && src.includes('NO cap applied'));
check('it does not claim NO cap when a global cap was set',
  src.includes("NUM_PREDICT\n    ?") || src.includes('const capNote = NUM_PREDICT'));

console.log('');
console.log(`passed ${PASS}, failed ${FAIL}`);
if (FAIL > 0) process.exit(1);
