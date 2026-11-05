#!/usr/bin/env node
'use strict';

/**
 * Test the ground-truth harness and the corpus rebuild.
 *
 * WHAT IS BEING PROTECTED
 *
 * The harness is the thing that makes procedure §2 step 4 repeatable. A
 * harness that silently measures the wrong thing is worse than no
 * harness, because it reports a number.
 *
 * So these checks cover three things:
 *
 *   1. The corpus is REBUILDABLE from the tracked reports. It used to
 *      live only in /tmp, which macOS is free to clear, and SIXTEEN
 *      scripts depend on it. A rebuild that drifts would make every
 *      measurement quietly wrong.
 *
 *   2. The harness keys judgements by CORPUS INDEX. The first version
 *      keyed by position in the prose list, which put 11 of 13 verdicts
 *      against the wrong block and reported them as unadjudicated.
 *
 *   3. The harness reports PRECISION and SENSITIVITY separately, and
 *      the exit code reflects them.
 *
 * Run: node scripts/test_ground_truth_harness.js
 */

const fs = require('fs');
const os = require('os');
const path = require('path');
const { execFileSync } = require('child_process');

const ROOT = path.resolve(__dirname, '..');

let PASS = 0;
let FAIL = 0;
function check(name, condition, detail = '') {
  if (condition) { PASS++; console.log(`  [PASS] ${name}`); }
  else { FAIL++; console.log(`  [FAIL] ${name}${detail ? ' — ' + detail : ''}`); }
}

const GT = path.join(ROOT, 'packs', 'creative-prose', 'ground-truth.json');

console.log('=== the corpus is durable and rebuildable ===\n');

check('the ground truth is TRACKED, not in /tmp',
  fs.existsSync(GT),
  `no ground truth at ${GT} -- run scripts/build_ground_truth.js`);

if (fs.existsSync(GT)) {
  const gt = JSON.parse(fs.readFileSync(GT, 'utf8'));
  check('it holds all 36 blocks', (gt.blocks || []).length === 36,
    `has ${(gt.blocks || []).length}`);
  check('it records the word count', typeof gt.wordCount === 'number' && gt.wordCount > 0);

  // The rebuild must be a VERIFY, and it must agree.
  const out = execFileSync('node',
    [path.join(ROOT, 'scripts', 'build_ground_truth.js'), '--check'],
    { encoding: 'utf8' });
  check('it rebuilds identically from the tracked reports',
    /VERIFIED/.test(out),
    out.split('\n').slice(-3).join(' | '));

  // A rebuild must not change the file. If it does, the rebuild is
  // not deterministic and every measurement would drift.
  const before = fs.readFileSync(GT, 'utf8');
  execFileSync('node', [path.join(ROOT, 'scripts', 'build_ground_truth.js'), '--no-tmp'],
    { encoding: 'utf8', stdio: 'pipe' });
  check('the rebuild is idempotent', fs.readFileSync(GT, 'utf8') === before);
}

console.log('\n=== the judgement is recorded and complete ===\n');

if (fs.existsSync(GT)) {
  const gt = JSON.parse(fs.readFileSync(GT, 'utf8'));
  const j = gt.judgement;
  check('there is a recorded judgement', !!j);
  if (j) {
    check('it records the reader-judged rules',
      !!j.proseBlocks && Object.keys(j.proseBlocks).length > 0);
    check('it records the CHECK adjudication separately',
      !!j.checkAdjudication && !!j.checkAdjudication.verdicts,
      'the reading pass deliberately skipped mechanically-checked rules, so the check verdict is a separate record');
    check('the check adjudication has verdicts',
      Object.keys((j.checkAdjudication || {}).verdicts || {}).length > 0);

    // Every verdict must be true or false. A third value would mean
    // an undecided adjudication, which would silently become a
    // false positive or a missed violation.
    const vals = [];
    for (const blk of Object.keys(j.checkAdjudication.verdicts)) {
      for (const r of Object.keys(j.checkAdjudication.verdicts[blk])) {
        vals.push(j.checkAdjudication.verdicts[blk][r]);
      }
    }
    check('every verdict is true or false',
      vals.every((v) => v === 'true' || v === 'false'),
      `values: ${[...new Set(vals)].join(', ')}`);
    check('every verdict records its evidence',
      (j.checkAdjudication.detail || []).every((d) => d.evidence && d.reason),
      'a verdict without a quotation is not checkable');
  }
}

console.log('\n=== the harness measures the right thing ===\n');

// The harness exits 1 on the current corpus, because the pack's checks
// ARE imprecise -- that is the finding, not a bug. So the JSON is
// captured even on a non-zero exit.
const harnessOut = execFileSync('node',
  [path.join(ROOT, 'scripts', 'ground_truth_harness.js'), '--json'],
  { encoding: 'utf8' });

const summary = JSON.parse(harnessOut);
check('it reports precision', summary.pooledPrecision !== null && summary.pooledPrecision !== undefined);
check('it reports sensitivity', summary.averageSensitivity !== null);
check('it reports precision and sensitivity SEPARATELY',
  'pooledPrecision' in summary && 'averagePrecision' in summary,
  'the mean across checks and the pooled figure are different measurements');
check('nothing is left unadjudicated', summary.totalUnadjudicated === 0,
  `${summary.totalUnadjudicated} firing(s) have no verdict`);
check('it counts true and false positives separately',
  typeof summary.totalTruePositives === 'number' && typeof summary.totalFalsePositives === 'number');
check('the per-check results are present', Array.isArray(summary.results) && summary.results.length === 13);

console.log('\n=== the exit code reflects the verdict ===\n');

// THE EXIT CODE MUST MATCH THE MEASUREMENT, NOT A HARD-CODED OUTCOME.
//
// The first version of this test asserted that the harness exits 1,
// because the corpus was imprecise (23% pooled precision) and that was
// the finding at the time. After the checks were corrected the harness
// started exiting 0 -- and the test failed, because it had hardcoded
// the OLD outcome.
//
// A test that hardcodes an outcome stops testing the thing it was
// written for. So the assertion is: the exit code agrees with the
// measured precision against the floor. Whatever the corpus says, the
// harness must say the same thing.
const FLOOR = 0.9;
let exitCode = 0;
let harnessText = '';
try {
  harnessText = execFileSync('node',
    [path.join(ROOT, 'scripts', 'ground_truth_harness.js')],
    { encoding: 'utf8' });
} catch (e) {
  exitCode = e.status === 1 ? 1 : 2;
  harnessText = (e.stdout || '') + (e.stderr || '');
}
const shouldFail = summary.pooledPrecision < FLOOR
  || summary.results.some((r) => r.precision !== null && r.precision < FLOOR)
  || summary.totalMissedViolations > 0;
check('the exit code matches the measured precision',
  (exitCode === 1) === shouldFail,
  `exit=${exitCode}, pooled=${summary.pooledPrecision}, shouldFail=${shouldFail}`);
check('the verdict line agrees with the exit code',
  (exitCode === 1) === /FAIL/.test(harnessText),
  'the printed verdict and the exit code disagree');

console.log('\n=== the numbers agree with the recorded verdicts ===\n');

{
  const gt = JSON.parse(fs.readFileSync(GT, 'utf8'));
  const v = gt.judgement.checkAdjudication.verdicts;
  let t = 0, f = 0;
  for (const blk of Object.keys(v)) {
    for (const r of Object.keys(v[blk])) {
      if (v[blk][r] === 'true') t++; else f++;
    }
  }
  check('the true-positive count matches the recorded verdicts',
    summary.totalTruePositives === t,
    `harness says ${summary.totalTruePositives}, verdicts say ${t}`);
  check('the false-positive count matches the recorded verdicts',
    summary.totalFalsePositives === f,
    `harness says ${summary.totalFalsePositives}, verdicts say ${f}`);
  const pooled = t / (t + f);
  check('the pooled precision matches the verdicts',
    Math.abs(summary.pooledPrecision - pooled) < 0.0001,
    `harness says ${summary.pooledPrecision}, verdicts say ${pooled}`);
}

console.log(`\n  passed ${PASS}, failed ${FAIL}`);
if (FAIL > 0) process.exit(1);
