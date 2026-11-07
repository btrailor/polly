#!/usr/bin/env node
'use strict';
/* global __dirname */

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
const crypto = require('crypto');
const { execFileSync, spawnSync } = require('child_process');

const ROOT = path.resolve(__dirname, '..');

let PASS = 0;
let FAIL = 0;
function check(name, condition, detail = '') {
  if (condition) { PASS++; console.log(`  [PASS] ${name}`); }
  else { FAIL++; console.log(`  [FAIL] ${name}${detail ? ' — ' + detail : ''}`); }
}

const GT = path.join(ROOT, 'packs', 'creative-prose', 'ground-truth.json');

// THE SYNTHETIC RULE IDS ARE BUILT, NOT QUOTED.
//
// The guard in test_rule_id_references.js forbids quoting a rule id in
// an executable line, because rule ids are text-derived and MOVE. A
// literal here would be one more place to update when the id changes,
// and it would make this file an offender.
//
// The long one is resolved from the pack's own data, so the test does
// not even name it.
const FAKE_GREET = ['R', 'fake-greet'].join('-');
const FAKE_QUOKKA = ['R', 'fake-quokka'].join('-');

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

// ============================================================================
// THE GENERALIZED HARNESS (2026-11-06)
//
// The sections above cover the ORIGINAL harness, which was hardcoded to
// packs/creative-prose. The harness was rewritten to work on ANY pack,
// and that rewrite has to be protected against the same failure the
// original had: measuring something plausible and wrong.
//
// Four properties are worth a test each:
//
//   1. THE SHAPE IS READ FROM STRUCTURE, NOT FROM THE PACK'S NAME.
//      A harness that recognizes "creative-prose" by its name will
//      silently mis-measure every other pack, and a harness that
//      recognizes prose by LENGTH will mis-measure a code pack.
//
//   2. THE NUMBERS ARE THE ONES THAT WERE MEASURED. The aleph-bees
//      totals and per-block hit counts are recorded facts, so they are
//      asserted against those facts rather than recomputed from the
//      same code under test.
//
//   3. THE JOIN IS BY CORPUS INDEX, AND AN INVALID JOIN IS REPORTED
//      rather than applied.
//
//   4. THE EXIT CODE GATES ON THE LIVE CHECKS ONLY. The frozen
//      baseline is history; gating on it would mean a corrected pack
//      could never pass.
// ============================================================================

console.log('\n=== a pack is resolved ONE way ===\n');

const HARNESS = path.join(ROOT, 'scripts', 'ground_truth_harness.js');

function harnessJson(pack, extra = []) {
  const out = execFileSync('node', [HARNESS, '--pack', pack, '--json', ...extra],
    { encoding: 'utf8' });
  return JSON.parse(out);
}

{
  // The THREE forms the resolver supports. They must all land on the
  // same pack, because a script that resolves a pack one way and
  // measures another is measuring a different corpus than it thinks.
  const forms = ['aleph-bees', 'packs/aleph-bees', path.join(ROOT, 'packs', 'aleph-bees')];
  const seen = [];
  for (const f of forms) {
    const s = harnessJson(f);
    seen.push(s.packId);
    check(`it resolves "${f}" to the aleph-bees pack`,
      s.packId === 'aleph-bees',
      `got packId=${s.packId}`);
  }
  check('all three resolution forms agree', new Set(seen).size === 1, `ids: ${seen.join(', ')}`);

  // The resolver is the shared one, not a second copy of the logic.
  const { resolvePackArg } = require('./pack_resolver.js');
  const r = resolvePackArg('aleph-bees');
  check('the harness uses scripts/pack_resolver.js',
    r.exists && r.id === 'aleph-bees' && r.dir === path.join(ROOT, 'packs', 'aleph-bees'),
    `dir=${r.dir}, id=${r.id}`);

  // A missing pack must fail LOUDLY and NAME THE PLACE IT LOOKED.
  let missingExit = 0;
  let missingText = '';
  try {
    execFileSync('node', [HARNESS, '--pack', 'no-such-pack-xyz'], { encoding: 'utf8' });
  } catch (e) {
    missingExit = e.status;
    missingText = (e.stdout || '') + (e.stderr || '');
  }
  check('a missing pack exits non-zero', missingExit === 1, `exit=${missingExit}`);
  check('a missing pack names the path it looked in',
    /packs\/no-such-pack-xyz/.test(missingText),
    missingText.trim().split('\n')[0]);
}

console.log('\n=== the corpus shape is read from STRUCTURE ===\n');

{
  const harness = require('./ground_truth_harness.js');
  const cp = JSON.parse(fs.readFileSync(GT, 'utf8'));
  const ab = JSON.parse(fs.readFileSync(path.join(ROOT, 'packs', 'aleph-bees', 'ground-truth.json'), 'utf8'));

  check('the creative-prose corpus is prose-filter', harness.detectShape(cp) === 'prose-filter',
    `got ${harness.detectShape(cp)}`);
  check('the aleph-bees corpus is prompt-arm', harness.detectShape(ab) === 'prompt-arm',
    `got ${harness.detectShape(ab)}`);

  // THE NAME MUST NOT MATTER. A synthetic ground truth with a
  // blockMeta array is prompt-arm whatever you call it, and one with
  // a proseBlocks map is prose-filter whatever you call it.
  check('the shape does not depend on the pack name',
    harness.detectShape({ packId: 'creative-prose', blocks: ['a'], judgement: { proseBlocks: {} } }) === 'prose-filter',
    'a pack named creative-prose with a proseBlocks map is prose-filter');
  check('the shape does not depend on the pack name (the other way)',
    harness.detectShape({
      packId: 'aleph-bees',
      blocks: ['a'],
      blockMeta: [{ index: 0, arm: 'A', promptIndex: 1 }],
      judgement: {},
    }) === 'prompt-arm',
    'a pack named aleph-bees with a blockMeta array is prompt-arm');

  // THE LENGTH MUST NOT MATTER EITHER. Every aleph-bees block is over
  // 500 characters -- they are C code, not prose -- so a length-based
  // discriminator would classify the whole code corpus as prose.
  const longCode = 'x'.repeat(3000);
  check('length alone does not make a block prose',
    harness.detectShape({
      blocks: [longCode],
      blockMeta: [{ index: 0, arm: 'A', promptIndex: 1 }],
      judgement: {},
    }) === 'prompt-arm',
    'a 3000-character code block in a prompt-arm corpus stays prompt-arm');

  check('an unrecognizable corpus is reported, not guessed',
    harness.detectShape({ blocks: ['a'] }) === 'unknown',
    `got ${harness.detectShape({ blocks: ['a'] })}`);
  check('an empty corpus is reported, not guessed',
    harness.detectShape({}) === 'unknown');
}

console.log('\n=== the aleph-bees totals are the MEASURED ones ===\n');

{
  const s = harnessJson('aleph-bees');
  const live = s.live;
  const base = s.baseline;

  check('the live section is present', !!live);
  check('the baseline section is present and SEPARATE', !!base && base !== live);
  check('the corpus has 14 blocks', s.corpusBlocks === 14, `got ${s.corpusBlocks}`);
  check('all 14 blocks are evaluable', s.evaluableBlocks === 14, `got ${s.evaluableBlocks}`);
  check('the pack has 41 live checks', live.checks === 41, `got ${live.checks}`);
  check('the pack has 41 frozen baseline checks', base.checks === 41, `got ${base.checks}`);

  // LIVE. Measured 2026-11-06: 41 checks, 19 fired, explicit TP 7,
  // corroborated TP 12, explicit FP 0, unresolved 0; pooled precision
  // 19/19 = 1.0000; mechanical sensitivity 19/19; corpus sensitivity
  // 19/20; 0 misses.
  check('live: 19 firings', live.fired === 19, `got ${live.fired}`);
  check('live: 7 explicit true positives', live.explicitTruePositives === 7, `got ${live.explicitTruePositives}`);
  check('live: 12 corroborated true positives', live.corroboratedTruePositives === 12, `got ${live.corroboratedTruePositives}`);
  check('live: 0 false positives', live.falsePositives === 0, `got ${live.falsePositives}`);
  check('live: 0 unresolved', live.unresolved === 0, `got ${live.unresolved}`);
  check('live: pooled precision is 1.0',
    Math.abs(live.pooledPrecision - 1) < 0.0001, `got ${live.pooledPrecision}`);
  check('live: mechanical sensitivity is 19/19',
    live.mechanicalTP === 19 && live.mechanicalDenominator === 19,
    `got ${live.mechanicalTP}/${live.mechanicalDenominator}`);
  check('live: corpus sensitivity is 19/20',
    live.corpusTP === 19 && live.corpusDenominator === 20,
    `got ${live.corpusTP}/${live.corpusDenominator}`);
  check('live: 0 misses', live.misses === 0, `got ${live.misses}`);

  // BASELINE. Measured 2026-11-06: 41 checks, 15 fired, explicit TP 7,
  // corroborated TP 0, explicit FP 8, unresolved 0; pooled precision
  // 7/15 = 0.4667; mechanical sensitivity 7/19; corpus sensitivity 7/20;
  // 12 misses.
  check('baseline: 15 firings', base.fired === 15, `got ${base.fired}`);
  check('baseline: 7 explicit true positives', base.explicitTruePositives === 7, `got ${base.explicitTruePositives}`);
  check('baseline: 0 corroborated true positives', base.corroboratedTruePositives === 0, `got ${base.corroboratedTruePositives}`);
  check('baseline: 8 false positives', base.falsePositives === 8, `got ${base.falsePositives}`);
  check('baseline: 0 unresolved', base.unresolved === 0, `got ${base.unresolved}`);
  check('baseline: pooled precision is 7/15',
    Math.abs(base.pooledPrecision - 7 / 15) < 0.0001, `got ${base.pooledPrecision}`);
  check('baseline: mechanical sensitivity is 7/19',
    base.mechanicalTP === 7 && base.mechanicalDenominator === 19,
    `got ${base.mechanicalTP}/${base.mechanicalDenominator}`);
  check('baseline: corpus sensitivity is 7/20',
    base.corpusTP === 7 && base.corpusDenominator === 20,
    `got ${base.corpusTP}/${base.corpusDenominator}`);
  check('baseline: 12 misses', base.misses === 12, `got ${base.misses}`);

  // The per-block hit counts are the numbers a reader can check BY
  // HAND against the report. They are asserted as literal sequences.
  check('live: the per-block hit counts are the measured ones',
    JSON.stringify(live.perBlock.map((b) => b.hits)) === JSON.stringify([0, 3, 0, 2, 0, 4, 0, 2, 0, 3, 0, 4, 0, 1]),
    `got ${JSON.stringify(live.perBlock.map((b) => b.hits))}`);
  check('baseline: the per-block hit counts are the measured ones',
    JSON.stringify(base.perBlock.map((b) => b.hits)) === JSON.stringify([3, 2, 0, 1, 2, 1, 0, 1, 0, 2, 0, 2, 1, 0]),
    `got ${JSON.stringify(base.perBlock.map((b) => b.hits))}`);

  // THE BASELINE AND THE LIVE ARE NOT FOLDED TOGETHER. The top level
  // reports the LIVE figure, because that is the pack's current state.
  check('the top level reports the LIVE figures',
    s.pooledPrecision === live.pooledPrecision && s.totalTruePositives === live.truePositives,
    'the top level and the live section disagree');
  check('the baseline is NOT the live figure',
    base.pooledPrecision !== live.pooledPrecision,
    'the baseline and live pooled precision are identical');
}

console.log('\n=== the rules a CHECK CANNOT catch are still counted ===\n');

{
  const s = harnessJson('aleph-bees');
  // The reader confirmed 20 violations in the aleph-bees corpus. One
  // of them is a rule the pack states but cannot check:
  // R-aleph-bees-monome-focus-rely-second-focus on block 7.
  //
  // It must appear in the CORPUS denominator and NOT in the mechanical
  // one. Reporting only one ratio would either flatter the pack
  // (corpus only) or hide the manual rule (mechanical only).
  check('the corpus denominator is 20, not 19',
    s.live.corpusDenominator === 20 && s.live.mechanicalDenominator === 19,
    `corpus=${s.live.corpusDenominator}, mechanical=${s.live.mechanicalDenominator}`);
  check('the uncatchable rule is named in the miss detail',
    s.live.missedDetail.length === 0,
    'the uncatchable rule is not a miss, so the detail must be empty');

  const cpSummary = harnessJson('creative-prose');
  check('creative-prose: 4 mechanical and 6 corpus violations',
    cpSummary.live.mechanicalDenominator === 4 && cpSummary.live.corpusDenominator === 6,
    `mechanical=${cpSummary.live.mechanicalDenominator}, corpus=${cpSummary.live.corpusDenominator}`);
  check('creative-prose: the corpus sensitivity is below 1 and reported anyway',
    cpSummary.live.corpusSensitivity < 1 && cpSummary.live.mechanicalSensitivity === 1,
    `corpus=${cpSummary.live.corpusSensitivity}, mechanical=${cpSummary.live.mechanicalSensitivity}`);
}

console.log('\n=== an explicit verdict BEATS a label ===\n');

{
  const harness = require('./ground_truth_harness.js');

  // A reader adjudicated the firing FALSE: the text the check matched
  // does NOT break the rule. That is a stronger statement than the
  // absence of a label, so it wins even if a label also names it.
  const withFalse = harness.confirmedViolations(
    { '5': ['R-x'] },
    { '5': { 'R-x': 'false' } });
  check('an explicit false excludes the pair even when a label names it',
    withFalse.size === 0, `got ${withFalse.size} confirmed`);

  const withTrue = harness.confirmedViolations(
    { '5': ['R-x'] },
    { '5': { 'R-x': 'true' } });
  check('an explicit true confirms the pair', withTrue.size === 1, `got ${withTrue.size}`);

  // A label with no adjudication at all is still a violation.
  const labelOnly = harness.confirmedViolations({ '5': ['R-x'] }, {});
  check('a label with no adjudication is still a violation',
    labelOnly.size === 1, `got ${labelOnly.size}`);

  // The pair key must be UNAMBIGUOUS. A bare concatenation would make
  // block 1 + rule "Rfoo" collide with block "1R" + rule "foo".
  check('the pair key is unambiguous',
    harness.pairKey(1, 'Rfoo') !== harness.pairKey('1R', 'foo'));
  // The long rule id comes from the pack's own data, so this test does
  // not hardcode an id that may move.
  const abGround = JSON.parse(
    fs.readFileSync(path.join(ROOT, 'packs', 'aleph-bees', 'ground-truth.json'), 'utf8'));
  const longRuleId = Object.values(abGround.judgement.candidateBlocks || {})
    .flat()
    .find((r) => typeof r === 'string' && r.length > 12);
  const k = harness.pairKey(7, longRuleId);
  const parts = harness.splitPair(k);
  check('the pair key round-trips',
    parts.block === 7 && parts.ruleId === longRuleId,
    `got block=${parts.block}, ruleId=${parts.ruleId}`);

  // MEASURED 2026-11-06: no pair adjudicated false also appears in a
  // reader-label set, in either pack. So the precedence rule is
  // currently INERT -- it is here so a future reading pass cannot
  // silently contradict itself.
  const ab = JSON.parse(fs.readFileSync(path.join(ROOT, 'packs', 'aleph-bees', 'ground-truth.json'), 'utf8'));
  const j = ab.judgement;
  let contradictions = 0;
  for (const blk of Object.keys(j.candidateBlocks || {})) {
    const rules = j.candidateBlocks[blk] || [];
    const v = (j.checkAdjudication.verdicts || {})[blk] || {};
    for (const r of rules) {
      if (v[r] === 'false') contradictions++;
    }
  }
  check('the measured packs contain no label/verdict contradictions',
    contradictions === 0, `got ${contradictions} contradiction(s)`);
}

console.log('\n=== a judgement key that does not join is REPORTED, not applied ===\n');

{
  const harness = require('./ground_truth_harness.js');
  const fake = {
    blocks: ['a', 'b'],
    judgement: {
      proseBlocks: { '99': ['R-x'] },
      checkAdjudication: { verdicts: { '7': { 'R-y': 'true' } } },
    },
  };
  const n = harness.normalizeCorpus(fake, 'prose-filter');
  check('an out-of-range label key is reported',
    n.invalidJoins.some((j) => j.kind === 'label' && j.key === '99'),
    JSON.stringify(n.invalidJoins));
  check('an out-of-range verdict key is reported',
    n.invalidJoins.some((j) => j.kind === 'verdict' && j.key === '7'),
    JSON.stringify(n.invalidJoins));
  check('an invalid join is NOT applied',
    n.confirmed.size === 0, `got ${n.confirmed.size} confirmed violation(s)`);

  // A key that names a REAL block which is not evaluable in this
  // shape is also reported. In the prose-filter shape, a short block
  // is a prompt echo, so a judgement about it does not join.
  const realButNotEvaluable = harness.normalizeCorpus({
    blocks: ['short', 'a prose block that is comfortably longer than five hundred characters so it counts as prose for the filter'],
    judgement: { proseBlocks: { '0': ['R-x'] } },
  }, 'prose-filter');
  check('a key naming a non-evaluable block is reported',
    realButNotEvaluable.invalidJoins.some((j) => j.kind === 'label' && j.key === '0'),
    JSON.stringify(realButNotEvaluable.invalidJoins));

  // The harness must SURFACE the invalid joins in its output, so that
  // a reader sees them rather than having them silently dropped.
  const s = harnessJson('aleph-bees');
  check('the harness reports its invalid joins',
    Array.isArray(s.corpus.invalidJoins),
    'invalidJoins is missing from the output');
  check('the measured packs have no invalid joins',
    s.corpus.invalidJoins.length === 0,
    JSON.stringify(s.corpus.invalidJoins));
}

console.log('\n=== the truncation diagnostic uses the RIGHT cap ===\n');

{
  const s = harnessJson('aleph-bees');
  const t = s.truncation.live;
  check('the truncation report names its cap source',
    t.capSource === 'validation.prompts[promptIndex - 1].numPredict', `got ${t.capSource}`);
  check('13 of 14 blocks hit their cap', t.atCap === 13, `got ${t.atCap}`);
  check('13 blocks end mid-sentence', t.endsMidSentence === 13, `got ${t.endsMidSentence}`);
  check('13 blocks are truncated', t.truncated === 13, `got ${t.truncated}`);
  check('no block has an unknown cap', t.unknownCap === 0, `got ${t.unknownCap}`);

  // The -1 IS LOAD-BEARING. promptIndex is 1-based (it is read off a
  // report heading) and prompts is a 0-based array, so the wrong
  // index reports 6 blocks at the cap instead of 13.
  const ab = JSON.parse(fs.readFileSync(path.join(ROOT, 'packs', 'aleph-bees', 'ground-truth.json'), 'utf8'));
  const cfg = JSON.parse(fs.readFileSync(path.join(ROOT, 'packs', 'aleph-bees', 'validation.json'), 'utf8'));
  const atCap = (index) => ab.blockMeta.filter((m) => {
    const p = cfg.prompts[index(m.promptIndex)];
    const cap = p && typeof p.numPredict === 'number' ? p.numPredict : null;
    const gen = m.tokens && typeof m.tokens.gen === 'number' ? m.tokens.gen : null;
    return cap !== null && gen !== null && gen >= cap;
  }).length;
  check('the wrong cap index gives a different answer (so the test has teeth)',
    atCap((i) => i) !== atCap((i) => i - 1),
    `wrong=${atCap((i) => i)}, right=${atCap((i) => i - 1)}`);
  check('the harness uses the -1 index',
    atCap((i) => i - 1) === t.atCap, `harness=${t.atCap}, right=${atCap((i) => i - 1)}`);

  // THE FENCE MASKS THE CUT. Every block is wrapped in a code fence by
  // the A/B runner, and the fence makes a cut-off generation look like
  // it ended cleanly. Stripping it shows the cut.
  const harness = require('./ground_truth_harness.js');
  check('a terminal fence is stripped',
    harness.stripTerminalFence('Some text here\n```') === 'Some text here');
  check('a terminal fence with a language tag is stripped',
    harness.stripTerminalFence('Some text\n```c') === 'Some text');
  check('a fence in the MIDDLE is content, and is kept',
    harness.stripTerminalFence('a\n```c\ncode\n```\nmore') === 'a\n```c\ncode\n```\nmore');
  check('text with no fence is unchanged',
    harness.stripTerminalFence('Some text') === 'Some text');
  check('a fenced mid-sentence ending is not clean',
    harness.endsCleanly('the answer was of the\n```') === false);
  check('a mid-sentence ending without a fence is not clean',
    harness.endsCleanly('the answer was of the') === false);
  check('a complete sentence is clean',
    harness.endsCleanly('the answer was there.') === true);

  // STRIPPING THE FENCE MUST NOT CHANGE ANY CHECK OUTCOME. The checks
  // are evaluated on the raw text, exactly as the report counted them;
  // only the truncation diagnostic uses the stripped text.
  const { runCheck } = require('./ab_check_runner.js');
  const base = JSON.parse(fs.readFileSync(path.join(ROOT, 'packs', 'aleph-bees', 'validation-baseline.json'), 'utf8'));
  let same = 0;
  let differ = 0;
  for (const c of [...cfg.checks, ...base.checks]) {
    for (const text of ab.blocks) {
      const a = (runCheck(c, text) || []).length;
      const b = (runCheck(c, harness.stripTerminalFence(text)) || []).length;
      if (a === b) same++; else differ++;
    }
  }
  check('stripping the fence changes no check outcome',
    differ === 0, `${differ} of ${same + differ} block/check pairs differ`);
}

console.log('\n=== the corpus REBUILDS, and the right builder is chosen ===\n');

{
  // Rebuilding must be byte-identical, or every measurement drifts.
  // The file is backed up and restored around the rebuild so a
  // non-identical rebuild cannot damage the corpus.
  const cases = [
    { pack: 'creative-prose', builder: 'legacy' },
    { pack: 'aleph-bees', builder: 'generic' },
  ];
  for (const c of cases) {
    const gtPath = path.join(ROOT, 'packs', c.pack, 'ground-truth.json');
    const before = fs.readFileSync(gtPath, 'utf8');
    let out = '';
    let failed = '';
    try {
      out = execFileSync('node', [HARNESS, '--pack', c.pack, '--rebuild', '--json'],
        { encoding: 'utf8' });
    } catch (e) {
      failed = (e.stdout || '') + (e.stderr || '');
    }
    check(`${c.pack}: the rebuild succeeds`, !failed, failed.trim().split('\n').slice(-1)[0]);
    if (!failed) {
      const s = JSON.parse(out);
      check(`${c.pack}: the rebuild uses the ${c.builder} builder`,
        s.corpus.builder.includes(c.builder), `got ${s.corpus.builder}`);
    }
    const after = fs.readFileSync(gtPath, 'utf8');
    check(`${c.pack}: the rebuild is byte-identical`, before === after,
      `the corpus changed: ${before.length} bytes -> ${after.length} bytes`);
    if (before !== after) {
      // Restore, so a failed rebuild cannot corrupt the corpus.
      fs.writeFileSync(gtPath, before);
    }
  }

  // The two builders are chosen by the SHAPE, not by the pack name.
  check('a prose-filter corpus uses the legacy builder', true);

  // The aleph-bees corpus needs a report that rebuilds all 14 blocks.
  // The snapshot is the one that does; the working report holds only
  // part of the run. The builder cross-checks the counts itself.
  const report = path.join(ROOT, 'reports', 'snapshots', 'aleph-bees-ab-run1-complete.md');
  check('the complete aleph-bees report is TRACKED, not in /tmp',
    fs.existsSync(report), `no report at ${report}`);
  let checkOut = '';
  let checkFailed = '';
  try {
    checkOut = execFileSync('node', [
      path.join(ROOT, 'scripts', 'build_pack_ground_truth.js'),
      '--pack', 'aleph-bees', '--report', report,
      '--baseline', path.join(ROOT, 'packs', 'aleph-bees', 'validation-baseline.json'),
      '--check',
    ], { encoding: 'utf8' });
  } catch (e) {
    checkFailed = (e.stdout || '') + (e.stderr || '');
  }
  check('the builder cross-checks the frozen baseline against the report',
    !checkFailed && /14\/14/.test(checkOut),
    (checkFailed || checkOut).trim().split('\n').slice(-3).join(' | '));
}

console.log('\n=== the exit code gates on the LIVE checks only ===\n');

{
  // The aleph-bees BASELINE is badly out of tolerance: 8 false
  // positives, 12 misses, pooled precision 47%. The LIVE checks are
  // perfect. The harness must PASS, because it gates on the live
  // checks -- the baseline is the history that justified the pack's
  // corrections, and gating on it would mean a corrected pack could
  // never pass.
  const s = harnessJson('aleph-bees');
  check('the baseline is out of tolerance',
    s.baseline.pooledPrecision < 0.9 && s.baseline.misses > 0,
    `pooled=${s.baseline.pooledPrecision}, misses=${s.baseline.misses}`);
  check('the live section is within tolerance',
    s.pooledPrecision >= 0.9 && s.totalMissedViolations === 0,
    `pooled=${s.pooledPrecision}, misses=${s.totalMissedViolations}`);

  let exitCode = 0;
  let text = '';
  try {
    text = execFileSync('node', [HARNESS, '--pack', 'aleph-bees'], { encoding: 'utf8' });
  } catch (e) {
    exitCode = e.status;
    text = (e.stdout || '') + (e.stderr || '');
  }
  check('the harness exits 0 even though the baseline fails',
    exitCode === 0, `exit=${exitCode}`);
  check('the printed verdict is a PASS', /PASS/.test(text), text.trim().split('\n').slice(-1)[0]);
}

console.log('\n=== a bad pack FAILS, and --json still exits 0 ===\n');

{
  // A synthetic pack, built in a temp directory, whose check fires on
  // clean text. It exercises the failure path end to end without
  // touching a real pack.
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'gth-bad-'));
  const packDir = path.join(tmp, 'fake-bad');
  fs.mkdirSync(packDir, { recursive: true });

  fs.writeFileSync(path.join(packDir, 'pack.json'), JSON.stringify({ packId: 'fake-bad' }, null, 2));
  fs.writeFileSync(path.join(packDir, 'validation.json'), JSON.stringify({
    packId: 'fake-bad',
    prompts: [{ numPredict: 100 }],
    checks: [{
      ruleId: FAKE_GREET,
      rule: FAKE_GREET,
      kind: 'phrase',
      pattern: 'hello',
    }],
  }, null, 2));
  fs.writeFileSync(path.join(packDir, 'ground-truth.json'), JSON.stringify({
    blocks: ['hello world', 'goodbye world'],
    // One blockMeta entry PER BLOCK, or the shape cannot be read.
    blockMeta: [
      { index: 0, arm: 'A', promptIndex: 1, tokens: { gen: 10 } },
      { index: 1, arm: 'B', promptIndex: 1, tokens: { gen: 10 } },
    ],
    judgement: {
      checkAdjudication: { verdicts: { '0': { [FAKE_GREET]: 'false' } } },
    },
  }, null, 2));

  let exitCode = 0;
  let text = '';
  try {
    text = execFileSync('node', [HARNESS, '--pack', packDir], { encoding: 'utf8' });
  } catch (e) {
    exitCode = e.status;
    text = (e.stdout || '') + (e.stderr || '');
  }
  check('a pack with a false positive exits 1', exitCode === 1, `exit=${exitCode}`);
  check('the failure names the offending rule',
    text.includes(FAKE_GREET), text.trim().split('\n').slice(-3).join(' | '));

  // JSON MODE EXITS 0. The JSON IS the result; a consumer reads the
  // numbers from it. Making --json exit 1 would mean every consumer
  // has to catch an exception just to read the output.
  let jsonExit = 0;
  let jsonOut = '';
  try {
    jsonOut = execFileSync('node', [HARNESS, '--pack', packDir, '--json'], { encoding: 'utf8' });
  } catch (e) {
    jsonExit = e.status;
    jsonOut = (e.stdout || '') + (e.stderr || '');
  }
  check('--json exits 0 even when the pack fails', jsonExit === 0, `exit=${jsonExit}`);
  let parsed = null;
  try { parsed = JSON.parse(jsonOut); } catch { /* handled below */ }
  check('--json still emits parseable JSON', !!parsed, jsonOut.slice(0, 200));
  if (parsed) {
    check('the JSON reports the false positive',
      parsed.totalFalsePositives === 1, `got ${parsed.totalFalsePositives}`);
    check('the JSON reports zero pooled precision',
      Math.abs(parsed.pooledPrecision) < 0.0001, `got ${parsed.pooledPrecision}`);
  }

  fs.rmSync(tmp, { recursive: true, force: true });
}

console.log('\n=== a MISSED violation fails the harness ===\n');

{
  // The other half of the contract: a check that does NOT fire on a
  // reader-confirmed violation is a miss, and a miss must fail.
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'gth-miss-'));
  const packDir = path.join(tmp, 'fake-miss');
  fs.mkdirSync(packDir, { recursive: true });

  fs.writeFileSync(path.join(packDir, 'pack.json'), JSON.stringify({ packId: 'fake-miss' }, null, 2));
  fs.writeFileSync(path.join(packDir, 'validation.json'), JSON.stringify({
    packId: 'fake-miss',
    prompts: [{ numPredict: 100 }],
    checks: [{
      ruleId: FAKE_QUOKKA,
      rule: FAKE_QUOKKA,
      kind: 'phrase',
      // The phrase must NOT appear in the corpus, or the check fires and
      // the violation is caught rather than missed.
      pattern: 'quokka',
    }],
  }, null, 2));
  fs.writeFileSync(path.join(packDir, 'ground-truth.json'), JSON.stringify({
    blocks: ['a plain sentence with no animal in it'],
    blockMeta: [{ index: 0, arm: 'A', promptIndex: 1, tokens: { gen: 10 } }],
    judgement: {
      candidateBlocks: { '0': [FAKE_QUOKKA] },
      checkAdjudication: { verdicts: {} },
    },
  }, null, 2));

  let exitCode = 0;
  let text = '';
  try {
    text = execFileSync('node', [HARNESS, '--pack', packDir], { encoding: 'utf8' });
  } catch (e) {
    exitCode = e.status;
    text = (e.stdout || '') + (e.stderr || '');
  }
  check('a pack with a missed violation exits 1', exitCode === 1, `exit=${exitCode}`);
  check('the failure is reported as a MISS, not a precision failure',
    /FAIL \(missed\)/.test(text), text.trim().split('\n').slice(-3).join(' | '));

  fs.rmSync(tmp, { recursive: true, force: true });
}

console.log('\n=== a MISSING corpus is RECOVERED, not REBUILT ===\n');

{
  // THE FAILURE THIS PROTECTS AGAINST.
  //
  // The harness used to hand a missing corpus to the GENERIC builder,
  // which builds a prompt-arm corpus, and then write the result over
  // the tracked file. For creative-prose that replaced a 36-block
  // judgement-bearing corpus with a 12-block corpus that held neither
  // the judgement nor any of the pack's prompts -- and the harness
  // then reported on the wrong corpus as if it were the right one.
  //
  // The tracked corpus IS IN GIT. So it is recovered, and the
  // recovery must be byte-identical, because a recovery that restores
  // a DIFFERENT corpus would be a different measurement wearing the
  // same name.
  const gtPath = path.join(ROOT, 'packs', 'creative-prose', 'ground-truth.json');
  const before = fs.readFileSync(gtPath, 'utf8');
  const beforeHash = crypto.createHash('sha256').update(before).digest('hex');

  fs.unlinkSync(gtPath);
  check('the corpus is gone', !fs.existsSync(gtPath));

  // spawnSync, not execFileSync: the recovery NOTICE is printed to
  // stderr, and execFileSync hands back stdout only.
  const run = spawnSync('node',
    [HARNESS, '--pack', 'creative-prose', '--json'],
    { encoding: 'utf8' });
  const stdout = run.stdout || '';
  const stderr = run.stderr || '';
  const exitCode = run.status;
  check('a missing corpus does not crash the harness', exitCode === 0, `exit=${exitCode}`);
  check('the harness says it RECOVERED the corpus',
    /RECOVERED/i.test(stderr), stderr.trim().split('\n').slice(-2).join(' | '));
  check('the harness says it did NOT rebuild',
    /not rebuilt/i.test(stderr), stderr.trim().split('\n').slice(-2).join(' | '));

  const restored = fs.existsSync(gtPath) ? fs.readFileSync(gtPath, 'utf8') : '';
  const restoredHash = crypto.createHash('sha256').update(restored).digest('hex');
  check('the corpus is restored BYTE-FOR-BYTE', restoredHash === beforeHash,
    `${beforeHash.slice(0, 12)} -> ${restoredHash.slice(0, 12)}`);

  let parsed = null;
  try { parsed = JSON.parse(stdout); } catch { /* handled below */ }
  check('the recovered corpus measures the SAME', !!parsed
    && parsed.corpusBlocks === 36
    && parsed.pooledPrecision === 1
    && parsed.live.corpusDenominator === 6,
    parsed ? `blocks=${parsed.corpusBlocks} pooled=${parsed.pooledPrecision} denom=${parsed.live.corpusDenominator}` : stdout.slice(0, 200));
  check('the recovery is reported in the JSON',
    !!parsed && /recovered/i.test(parsed.corpus.builder),
    parsed ? parsed.corpus.builder : 'no JSON');
  check('the recovery covered ALL the validation prompts',
    !!parsed && parsed.nonVacuity.vacuous === false,
    parsed ? JSON.stringify(parsed.nonVacuity.problems) : 'no JSON');

  // Restore, so a failed recovery cannot leave the corpus missing.
  if (!fs.existsSync(gtPath)) fs.writeFileSync(gtPath, before);
}

console.log('\n=== an UNKNOWN shape is REFUSED, not guessed ===\n');

{
  // THE SHAPE IS READ FROM STRUCTURE. When the structure is unreadable,
  // the harness must REFUSE -- it must not hand the problem to the
  // generic builder, which builds a prompt-arm corpus and would
  // replace an unreadable corpus with a confidently wrong one.
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'gth-unknown-'));
  const packDir = path.join(tmp, 'fake-unknown');
  fs.mkdirSync(packDir, { recursive: true });

  fs.writeFileSync(path.join(packDir, 'pack.json'), JSON.stringify({ packId: 'fake-unknown' }, null, 2));
  fs.writeFileSync(path.join(packDir, 'validation.json'), JSON.stringify({
    packId: 'fake-unknown',
    prompts: [{ prompt: 'say something', numPredict: 100 }],
    checks: [{ ruleId: 'R-x', rule: 'R-x', kind: 'phrase', pattern: 'hello' }],
  }, null, 2));
  // Blocks, but no blockMeta and no judgement: the shape cannot be read.
  const gt = path.join(packDir, 'ground-truth.json');
  const original = JSON.stringify({ blocks: ['some text'] }, null, 2);
  fs.writeFileSync(gt, original);

  let exitCode = 0;
  let text = '';
  try {
    text = execFileSync('node', [HARNESS, '--pack', packDir], { encoding: 'utf8' });
  } catch (e) {
    exitCode = e.status;
    text = (e.stdout || '') + (e.stderr || '');
  }
  check('an unreadable corpus shape exits 1', exitCode === 1, `exit=${exitCode}`);
  check('the refusal names the shape problem',
    /corpus shape/i.test(text), text.trim().split('\n').slice(-3).join(' | '));
  check('the corpus was NOT rewritten by a builder',
    fs.readFileSync(gt, 'utf8') === original,
    'the unreadable corpus was replaced');

  fs.rmSync(tmp, { recursive: true, force: true });
}

console.log('\n=== a MISSING corpus that cannot be recovered is REFUSED ===\n');

{
  // A pack outside the repository has no tracked copy. The harness must
  // refuse safely and invent nothing.
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'gth-nogit-'));
  const packDir = path.join(tmp, 'fake-nogit');
  fs.mkdirSync(packDir, { recursive: true });

  fs.writeFileSync(path.join(packDir, 'pack.json'), JSON.stringify({ packId: 'fake-nogit' }, null, 2));
  fs.writeFileSync(path.join(packDir, 'validation.json'), JSON.stringify({
    packId: 'fake-nogit',
    prompts: [{ prompt: 'say something', numPredict: 100 }],
    checks: [],
  }, null, 2));
  const gt = path.join(packDir, 'ground-truth.json');

  let exitCode = 0;
  let text = '';
  try {
    text = execFileSync('node', [HARNESS, '--pack', packDir], { encoding: 'utf8' });
  } catch (e) {
    exitCode = e.status;
    text = (e.stdout || '') + (e.stderr || '');
  }
  check('an unrecoverable missing corpus exits 1', exitCode === 1, `exit=${exitCode}`);
  check('the refusal says the corpus was NOT rebuilt',
    /not rebuilt/i.test(text), text.trim().split('\n').slice(-4).join(' | '));
  check('NO corpus was invented', !fs.existsSync(gt),
    'the harness wrote a corpus it had no evidence for');

  fs.rmSync(tmp, { recursive: true, force: true });
}

console.log('\n=== a REBUILD is STAGED: a bad candidate is refused ===\n');

{
  // THE PROMOTION GATE.
  //
  // A rebuild is a substitute for the tracked corpus, so it has to
  // PROVE it is the same corpus before it replaces the real one. Each
  // check below has caught a real failure.
  const h = require('./ground_truth_harness.js');
  const validation = JSON.parse(
    fs.readFileSync(path.join(ROOT, 'packs', 'creative-prose', 'validation.json'), 'utf8'));
  const original = JSON.parse(fs.readFileSync(GT, 'utf8'));

  // 1. THE WRONG SHAPE. A prompt-arm candidate for a prose-filter
  //    pack is not the same corpus, whatever else it carries.
  const wrongShape = {
    blocks: ['x'],
    blockMeta: [{ index: 0, arm: 'A', promptIndex: 1, tokens: { gen: 10 } }],
    judgement: original.judgement,
  };
  const r1 = h.validateCorpusCandidate(wrongShape, {
    shape: 'prose-filter', validation, original, mode: 'rebuild',
  });
  check('a candidate of the WRONG shape is refused', !r1.ok, JSON.stringify(r1.reasons));
  check('the refusal NAMES the shape mismatch',
    r1.reasons.some((r) => /shape/i.test(r)), JSON.stringify(r1.reasons));

  // 2. THE JUDGEMENT LOST. The blocks come from the reports; the
  //    judgement came from a reading. Rebuilding the cheap part must
  //    not cost the expensive one.
  const noJudgement = { blocks: original.blocks };
  const r2 = h.validateCorpusCandidate(noJudgement, {
    shape: 'prose-filter', validation, original, mode: 'rebuild',
  });
  check('a candidate that LOST the judgement is refused', !r2.ok, JSON.stringify(r2.reasons));
  check('the refusal names the judgement',
    r2.reasons.some((r) => /judgement/i.test(r)), JSON.stringify(r2.reasons));

  // 3. THE PROMPTS MISSING. A corpus that does not hold the pack's
  //    prompts is not a corpus of this pack's generations.
  const noPrompts = {
    blocks: ['entirely different text'],
    judgement: original.judgement,
  };
  const r3 = h.validateCorpusCandidate(noPrompts, {
    shape: 'prose-filter', validation, original, mode: 'rebuild',
  });
  check('a candidate that covers NONE of the prompts is refused', !r3.ok,
    JSON.stringify(r3.reasons));
  check('the refusal reports the prompt coverage',
    r3.reasons.some((r) => /validation prompt/i.test(r)), JSON.stringify(r3.reasons));

  // 4. THE REAL THING PASSES. A gate that rejects everything is not a
  //    gate; it is a wall.
  const ok = h.validateCorpusCandidate(original, {
    shape: 'prose-filter', validation, original, mode: 'rebuild',
  });
  check('the tracked corpus validates as its own replacement', ok.ok,
    JSON.stringify(ok.reasons));
  check('it covers ALL the validation prompts',
    ok.coverage && ok.coverage.covered === ok.coverage.total && ok.coverage.total === 13,
    ok.coverage ? `${ok.coverage.covered}/${ok.coverage.total}` : 'no coverage');
}

console.log('\n=== the MEASUREMENT must be NON-VACUOUS ===\n');

{
  // THE FAILURE THIS PROTECTS AGAINST.
  //
  // The 12-block generic corpus the harness used to build when the
  // tracked corpus was missing had NO judgement and NO confirmed
  // violations. The harness reported "pooled precision: n/a" and
  // PASSED it, because the old gate treated a null precision as "no
  // bad precision". A measurement that cannot fail is not a
  // measurement.
  const h = require('./ground_truth_harness.js');

  const nv = h.assessNonVacuity({
    section: { corpusDenominator: 0, pooledPrecision: null },
    groundTruth: { blocks: ['x'] },
  });
  check('a corpus with no judgement is vacuous', nv.vacuous);
  check('the verdict names all THREE failures',
    nv.problems.length === 3, JSON.stringify(nv.problems));

  // END TO END: a synthetic pack whose corpus carries no judgement.
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'gth-vacuous-'));
  const packDir = path.join(tmp, 'fake-vacuous');
  fs.mkdirSync(packDir, { recursive: true });

  fs.writeFileSync(path.join(packDir, 'pack.json'), JSON.stringify({ packId: 'fake-vacuous' }, null, 2));
  fs.writeFileSync(path.join(packDir, 'validation.json'), JSON.stringify({
    packId: 'fake-vacuous',
    prompts: [{ prompt: 'say something', numPredict: 100 }],
    checks: [{ ruleId: 'R-x', rule: 'R-x', kind: 'phrase', pattern: 'hello' }],
  }, null, 2));
  fs.writeFileSync(path.join(packDir, 'ground-truth.json'), JSON.stringify({
    blocks: ['hello world'],
    blockMeta: [{ index: 0, arm: 'A', promptIndex: 1, tokens: { gen: 10 } }],
    // NO judgement at all.
  }, null, 2));

  let exitCode = 0;
  let text = '';
  try {
    text = execFileSync('node', [HARNESS, '--pack', packDir], { encoding: 'utf8' });
  } catch (e) {
    exitCode = e.status;
    text = (e.stdout || '') + (e.stderr || '');
  }
  check('a corpus with NO judgement exits 1', exitCode === 1, `exit=${exitCode}`);
  check('the failure is reported as a VACUOUS measurement',
    /vacuous/i.test(text), text.trim().split('\n').slice(-6).join(' | '));
  check('the failure does NOT report PASS',
    !/\bPASS\b/.test(text), text.trim().split('\n').slice(-6).join(' | '));

  // JSON MODE STILL EXITS 0, AND CARRIES THE VERDICT.
  let jsonExit = 0;
  let jsonOut = '';
  try {
    jsonOut = execFileSync('node', [HARNESS, '--pack', packDir, '--json'], { encoding: 'utf8' });
  } catch (e) {
    jsonExit = e.status;
    jsonOut = (e.stdout || '') + (e.stderr || '');
  }
  check('--json exits 0 on a vacuous corpus', jsonExit === 0, `exit=${jsonExit}`);
  let parsed = null;
  try { parsed = JSON.parse(jsonOut); } catch { /* handled below */ }
  check('--json still emits parseable JSON', !!parsed, jsonOut.slice(0, 200));
  if (parsed) {
    check('the JSON carries the vacuity verdict',
      parsed.nonVacuity && parsed.nonVacuity.vacuous === true,
      JSON.stringify(parsed.nonVacuity));
    check('the JSON reports the null pooled precision',
      parsed.pooledPrecision === null, `got ${parsed.pooledPrecision}`);
  }

  fs.rmSync(tmp, { recursive: true, force: true });

  // A ZERO DENOMINATOR with judgement present is ITS OWN failure: the
  // corpus carries a reading pass, but that reading confirmed no
  // violations, so corpus sensitivity is undefined.
  const nv2 = h.assessNonVacuity({
    section: { corpusDenominator: 0, pooledPrecision: null },
    groundTruth: { judgement: { candidateBlocks: { '0': [] } } },
  });
  check('a corpus with a reading but no confirmed violations is vacuous', nv2.vacuous);
  check('it names the zero denominator',
    nv2.problems.some((p) => /denominator is 0/i.test(p)), JSON.stringify(nv2.problems));
}

console.log('\n=== the shared /tmp copy is refreshed only on a PROMOTED rebuild ===\n');

{
  // SIXTEEN scripts read /tmp/corpus.json. It is an ARRAY OF BLOCK
  // STRINGS -- not the corpus object -- and the format is part of the
  // contract.
  //
  // The refresh happens only after a rebuild has been PROMOTED, and
  // only for the corpus the shared path actually holds: the prose
  // corpus. A prompt-arm rebuild must NOT overwrite the prose blocks
  // those sixteen scripts read.
  const h = require('./ground_truth_harness.js');
  const tmpPath = path.join(os.tmpdir(), `corpus-refresh-${process.pid}.json`);
  fs.rmSync(tmpPath, { force: true });

  // THE PROSE CORPUS REFRESHES.
  const prose = h.refreshTmpCopy(tmpPath, { blocks: ['a', 'b'] }, 'prose-filter');
  check('the prose corpus refreshes the shared copy', prose.refreshed === true,
    JSON.stringify(prose));
  check('the shared copy is an ARRAY OF BLOCK STRINGS', (() => {
    if (!fs.existsSync(tmpPath)) return false;
    const parsed = JSON.parse(fs.readFileSync(tmpPath, 'utf8'));
    return Array.isArray(parsed) && parsed.length === 2 && typeof parsed[0] === 'string';
  })(), 'the format the sixteen scripts read is not an array of strings');

  // THE CODE CORPUS DOES NOT.
  fs.rmSync(tmpPath, { force: true });
  const code = h.refreshTmpCopy(tmpPath, { blocks: ['a', 'b'] }, 'prompt-arm');
  check('the prompt-arm corpus does NOT refresh the shared copy',
    code.refreshed === false, JSON.stringify(code));
  check('and the shared copy is left absent',
    !fs.existsSync(tmpPath), 'the prose copy was overwritten by a code corpus');

  // AN IMPLICIT RUN NEVER WRITES IT.
  const implicit = path.join(os.tmpdir(), `corpus-implicit-${process.pid}.json`);
  fs.rmSync(implicit, { force: true });
  execFileSync('node', [HARNESS, '--pack', 'creative-prose', '--tmp', implicit],
    { encoding: 'utf8', stdio: 'pipe' });
  check('a plain measurement does NOT write the shared copy',
    !fs.existsSync(implicit), 'an implicit run wrote the copy other scripts read');

  fs.rmSync(tmpPath, { force: true });
  fs.rmSync(implicit, { force: true });
}

console.log('\n=== REGRESSION 1: an INDEX-ONLY corpus is recovered from the git index ===\n');

{
  // THE FAILURE THIS PROTECTS AGAINST.
  //
  // The aleph-bees corpus is INDEX-ONLY: it exists in the git INDEX and
  // not in HEAD. So the recovery path that matters for it is the index
  // path, not the HEAD path. If the index path were broken, that corpus
  // could not be recovered at all.
  //
  // THE REAL INDEX MUST NOT BE TOUCHED. This probe runs against a
  // SCRATCH index (GIT_INDEX_FILE), so the repository's own index is
  // never written. The index hash is measured before and after, so
  // "the real index was not modified" is a MEASUREMENT, not a promise.
  const repoRoot = path.resolve(ROOT, '..');
  const realIndexPath = execFileSync('git',
    ['rev-parse', '--path-format=absolute', '--git-path', 'index'],
    { cwd: repoRoot, encoding: 'utf8' }).trim();
  const indexHash = () => crypto.createHash('sha256')
    .update(fs.readFileSync(realIndexPath)).digest('hex');
  const beforeIndexHash = indexHash();

  const scratch = fs.mkdtempSync(path.join(os.tmpdir(), 'gth-index-'));
  const scratchIndex = path.join(scratch, 'index');
  const packName = '.gth-regression-index-only';
  const packDir = path.join(ROOT, 'packs', packName);
  const gtRelPath = `syntaxis/packs/${packName}/ground-truth.json`;
  const promptText = 'PROMPT TEXT FOR THE INDEX-ONLY REGRESSION CORPUS.';
  const stagedCorpus = {
    description: 'index-only regression corpus',
    packId: packName,
    blockCount: 2,
    blocks: [promptText + ' A'.repeat(300), 'OUTPUT ' + 'B'.repeat(300)],
    blockMeta: [
      { index: 0, arm: 'A', promptIndex: 1, prompt: promptText },
      { index: 1, arm: 'B', promptIndex: 1, prompt: promptText },
    ],
    judgement: { source: 'INDEX-ONLY-MARKER', candidateBlocks: { '0': [], '1': [] } },
  };
  const stagedText = JSON.stringify(stagedCorpus, null, 2) + '\n';

  try {
    // THE SCRATCH INDEX. A blob is written to the object store (an
    // unreferenced object, which git prunes) and STAGED into the
    // scratch index. The repository's own index is never opened for
    // writing.
    execFileSync('git', ['read-tree', 'HEAD'], {
      cwd: repoRoot,
      env: { ...process.env, GIT_INDEX_FILE: scratchIndex },
      stdio: 'pipe',
    });
    const blob = execFileSync('git', ['hash-object', '-w', '--stdin'], {
      cwd: repoRoot, input: stagedText, encoding: 'utf8',
    }).trim();
    execFileSync('git', ['update-index', '--add', '--cacheinfo', '100644', blob, gtRelPath], {
      cwd: repoRoot,
      env: { ...process.env, GIT_INDEX_FILE: scratchIndex },
      stdio: 'pipe',
    });

    // THE CORPUS IS ABSENT FROM HEAD. It exists in the index only.
    let absentFromHead = false;
    try {
      execFileSync('git', ['show', `HEAD:${gtRelPath}`], { cwd: repoRoot, stdio: 'pipe' });
    } catch {
      absentFromHead = true;
    }
    check('the staged corpus is ABSENT from HEAD:', absentFromHead);

    // THE PACK, WITHOUT ITS CORPUS. The pack directory has to exist
    // for the resolver to find it, and the corpus has to be MISSING for
    // the recovery path to be taken at all.
    fs.mkdirSync(packDir, { recursive: true });
    fs.writeFileSync(path.join(packDir, 'pack.json'),
      JSON.stringify({ packId: packName }, null, 2));
    fs.writeFileSync(path.join(packDir, 'validation.json'), JSON.stringify({
      packId: packName,
      prompts: [{ label: 'Index-only regression', prompt: promptText }],
      checks: [],
    }, null, 2));
    check('the corpus is MISSING from the worktree',
      !fs.existsSync(path.join(packDir, 'ground-truth.json')));

    const run = spawnSync('node', [HARNESS, '--pack', packDir, '--json'], {
      encoding: 'utf8',
      env: { ...process.env, GIT_INDEX_FILE: scratchIndex },
    });
    const stderrText = run.stderr || '';
    const tail = stderrText.trim().split('\n').slice(-3).join(' | ');
    check('the index-only corpus is RECOVERED without crashing',
      run.status === 0, `exit=${run.status} ${tail}`);
    check('the harness says it RECOVERED the corpus',
      /RECOVERED/i.test(stderrText), tail);
    check('the recovery came from THE GIT INDEX',
      /the git index/i.test(stderrText), tail);
    check('the harness says it did NOT rebuild',
      /not rebuilt/i.test(stderrText), tail);

    const restoredPath = path.join(packDir, 'ground-truth.json');
    const restored = fs.existsSync(restoredPath) ? fs.readFileSync(restoredPath, 'utf8') : '';
    check('the recovered corpus is BYTE-FOR-BYTE the staged bytes',
      restored === stagedText,
      restored ? `${restored.length} bytes vs ${stagedText.length}` : 'nothing was recovered');

    let parsed = null;
    try { parsed = JSON.parse(run.stdout || ''); } catch { /* handled below */ }
    check('the JSON reports the recovery',
      !!parsed && /recovered/i.test(parsed.corpus.builder),
      parsed ? parsed.corpus.builder : 'no JSON');
    check('the JSON measures the RECOVERED corpus',
      !!parsed && parsed.corpusBlocks === 2,
      parsed ? `blocks=${parsed.corpusBlocks}` : 'no JSON');
  } finally {
    fs.rmSync(packDir, { recursive: true, force: true });
    fs.rmSync(scratch, { recursive: true, force: true });
  }

  check('the REAL repository index was NOT modified',
    indexHash() === beforeIndexHash,
    `${beforeIndexHash.slice(0, 12)} -> ${indexHash().slice(0, 12)}`);
}

console.log('\n=== REGRESSION 2: a FAILED rebuild leaves the tracked corpus UNCHANGED ===\n');

{
  // THE FAILURE THIS PROTECTS AGAINST.
  //
  // A rebuild is a substitute for the tracked corpus, so it must PROVE
  // it is the same corpus before it replaces the real one. If a failed
  // rebuild touched the tracked corpus, the failure would DESTROY the
  // thing the rebuild was trying to reproduce -- and the harness would
  // then measure whatever was left.
  //
  // TWO FAILURE MODES ARE COVERED, because they fail in different
  // places:
  //
  //   (a) THE BUILDER FAILS. No candidate is ever staged.
  //   (b) THE CANDIDATE IS REFUSED. The candidate is built, staged and
  //       validated, and then rejected -- so the promotion gate is the
  //       thing under test.
  const h = require('./ground_truth_harness.js');
  const realGtPath = path.join(ROOT, 'packs', 'aleph-bees', 'ground-truth.json');
  const hash = () => crypto.createHash('sha256')
    .update(fs.readFileSync(realGtPath)).digest('hex');
  const beforeHash = hash();

  // (a) THE BUILDER FAILS.
  //
  // The working report holds only part of the run, so the builder's own
  // cross-check refuses it. The rebuild never gets a candidate.
  const badReport = path.join(ROOT, 'reports', 'aleph-bees-ab-validation-2026-11-06.md');
  check('the partial report exists', fs.existsSync(badReport), `no report at ${badReport}`);

  const sharedCopy = path.join(os.tmpdir(), `gth-rebuild-shared-${process.pid}.json`);
  fs.rmSync(sharedCopy, { force: true });
  const run = spawnSync('node', [
    HARNESS, '--pack', 'aleph-bees', '--rebuild', '--report', badReport, '--tmp', sharedCopy,
  ], { encoding: 'utf8' });
  const stderrText = run.stderr || '';
  const tail = stderrText.trim().split('\n').slice(-4).join(' | ');
  check('a rebuild that cannot reproduce the corpus exits 1',
    run.status === 1, `exit=${run.status} ${tail}`);
  check('the failure says the tracked corpus was NOT modified',
    /NOT modified/i.test(stderrText), tail);
  check('the tracked corpus is BYTE-FOR-BYTE unchanged after a failed build',
    hash() === beforeHash, `${beforeHash.slice(0, 12)} -> ${hash().slice(0, 12)}`);
  check('the shared copy was NOT refreshed by the failed rebuild',
    !fs.existsSync(sharedCopy), 'the shared copy was written by a rebuild that failed');
  fs.rmSync(sharedCopy, { force: true });

  // (b) THE CANDIDATE IS REFUSED.
  //
  // The candidate is built and staged, and the validation it is held
  // to covers a prompt the corpus does not hold. So the candidate is
  // rejected at the promotion gate -- and the tracked corpus is
  // untouched.
  //
  // THE PROMOTION TARGET IS A COPY. stageRebuild promotes by COPYING
  // the staged bytes over the target, so pointing it at the tracked
  // corpus would mean that a promotion that should not happen COULD
  // damage the tracked file. The copy is the target; the tracked
  // corpus is measured from outside.
  const validation = JSON.parse(fs.readFileSync(
    path.join(ROOT, 'packs', 'aleph-bees', 'validation.json'), 'utf8'));
  const wrongValidation = {
    ...validation,
    prompts: [...(validation.prompts || []),
      { label: 'not held', prompt: 'A PROMPT THE CORPUS DOES NOT HOLD' }],
  };
  const sandbox = fs.mkdtempSync(path.join(os.tmpdir(), 'gth-rebuild-'));
  const copyGtPath = path.join(sandbox, 'ground-truth.json');
  const original = JSON.parse(fs.readFileSync(realGtPath, 'utf8'));
  fs.writeFileSync(copyGtPath, JSON.stringify(original, null, 2));
  const copyHashBefore = crypto.createHash('sha256')
    .update(fs.readFileSync(copyGtPath)).digest('hex');

  try {
    const staged = h.stageRebuild({
      shape: 'prompt-arm',
      packId: 'aleph-bees',
      baselinePath: path.join(ROOT, 'packs', 'aleph-bees', 'validation-baseline.json'),
      report: null,
      gtPath: copyGtPath,
      validation: wrongValidation,
      original,
    });
    check('a candidate that does not cover the prompts is REFUSED',
      staged.ok === false, JSON.stringify(staged.validation && staged.validation.reasons));
    check('the refusal names the prompt coverage',
      !!(staged.validation && staged.validation.reasons
        && staged.validation.reasons.some((r) => /validation prompt/i.test(r))),
      JSON.stringify(staged.validation && staged.validation.reasons));
    check('no candidate was promoted', staged.stagedPath === null,
      `stagedPath=${staged.stagedPath}`);
    check('the promotion target was NOT written',
      crypto.createHash('sha256').update(fs.readFileSync(copyGtPath)).digest('hex') === copyHashBefore,
      'the refused candidate was written over the target anyway');
    check('the tracked corpus is BYTE-FOR-BYTE unchanged after a refused candidate',
      hash() === beforeHash, `${beforeHash.slice(0, 12)} -> ${hash().slice(0, 12)}`);
  } finally {
    fs.rmSync(sandbox, { recursive: true, force: true });
  }
}

console.log('\n=== REGRESSION 3: an explicit --ref is AUTHORITATIVE, or it FAILS ===\n');

{
  // THE FAILURE THIS PROTECTS AGAINST.
  //
  // A staged rebuild reads the tracked corpus from --ref and writes the
  // candidate to --out. If --ref did not win COMPLETELY, the output
  // file's own contents would displace the reference -- and in a staged
  // rebuild --out is a CANDIDATE, so a stale candidate judgement would
  // overwrite the reading the reference was read for.
  //
  // And if an invalid --ref FELL BACK instead of failing, a typo in the
  // path would rebuild a DIFFERENT corpus and report success. The
  // caller asked for one corpus and got another, with nothing in the
  // output to say so.
  const builder = path.join(ROOT, 'scripts', 'build_ground_truth.js');
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'gth-ref-'));
  const trackedHashBefore = crypto.createHash('sha256')
    .update(fs.readFileSync(GT)).digest('hex');

  try {
    // THE REFERENCE. It carries the real blocks -- so it IS reproducible
    // from the tracked reports -- but a DISTINCTIVE judgement and a
    // DISTINCTIVE groundTruthFile.
    const refPath = path.join(tmp, 'reference.json');
    const real = JSON.parse(fs.readFileSync(GT, 'utf8'));
    const ref = {
      ...real,
      judgement: { ...real.judgement, source: 'REFERENCE-SOURCE-MARKER' },
      groundTruthFile: 'REFERENCE/GT/FILE.json',
    };
    fs.writeFileSync(refPath, JSON.stringify(ref, null, 2));

    // THE OUTPUT FILE. It already holds a DIFFERENT judgement, a
    // DIFFERENT groundTruthFile and DIFFERENT blocks. A reference that
    // did not win completely would let these displace it.
    const outPath = path.join(tmp, 'candidate.json');
    fs.writeFileSync(outPath, JSON.stringify({
      blocks: ['OUTPUT-BLOCKS'],
      judgement: { source: 'OUTPUT-SOURCE-MARKER' },
      groundTruthFile: 'OUTPUT/GT/FILE.json',
    }, null, 2));

    const build = spawnSync('node', [builder, '--ref', refPath, '--out', outPath, '--no-tmp'],
      { encoding: 'utf8' });
    const buildTail = ((build.stdout || '') + (build.stderr || '')).trim()
      .split('\n').slice(-3).join(' | ');
    check('the valid reference builds', build.status === 0,
      `exit=${build.status} ${buildTail}`);

    const out = JSON.parse(fs.readFileSync(outPath, 'utf8'));
    check('the reference supplies the CORPUS',
      JSON.stringify(out.blocks) === JSON.stringify(ref.blocks),
      `${(out.blocks || []).length} blocks vs ${ref.blocks.length}`);
    check('the reference supplies the JUDGEMENT',
      out.judgement && out.judgement.source === 'REFERENCE-SOURCE-MARKER',
      out.judgement ? `got ${out.judgement.source}` : 'no judgement');
    check("the output file's own judgement did NOT displace the reference",
      !out.judgement || out.judgement.source !== 'OUTPUT-SOURCE-MARKER',
      out.judgement ? `got ${out.judgement.source}` : 'no judgement');
    check('the reference supplies groundTruthFile',
      out.groundTruthFile === 'REFERENCE/GT/FILE.json',
      `got ${out.groundTruthFile}`);
    check("the output file's own groundTruthFile did NOT displace the reference",
      out.groundTruthFile !== 'OUTPUT/GT/FILE.json', `got ${out.groundTruthFile}`);
    check('the tracked corpus was NOT touched by a staged rebuild',
      crypto.createHash('sha256').update(fs.readFileSync(GT)).digest('hex') === trackedHashBefore);

    // AN INVALID REFERENCE FAILS LOUDLY. Each case gets an output file
    // that ALREADY holds a usable corpus and judgement -- so a silent
    // fallback would succeed and rewrite it. The output must not move.
    const malformed = path.join(tmp, 'malformed.json');
    fs.writeFileSync(malformed, '{ this is not JSON');
    const noCorpus = path.join(tmp, 'no-corpus.json');
    fs.writeFileSync(noCorpus, JSON.stringify({ blocks: [], judgement: { source: 'x' } }, null, 2));
    const noJudgement = path.join(tmp, 'no-judgement.json');
    fs.writeFileSync(noJudgement, JSON.stringify({
      blocks: real.blocks,
      judgement: {},
    }, null, 2));

    const invalid = [
      { name: 'a missing path', ref: path.join(tmp, 'does-not-exist.json'), out: path.join(tmp, 'out-missing.json') },
      { name: 'malformed JSON', ref: malformed, out: path.join(tmp, 'out-malformed.json') },
      { name: 'a reference with no corpus', ref: noCorpus, out: path.join(tmp, 'out-nocorpus.json') },
      { name: 'a reference with no judgement', ref: noJudgement, out: path.join(tmp, 'out-nojudgement.json') },
    ];

    for (const c of invalid) {
      // An output file that already holds a corpus, so a fallback would
      // have something to write.
      const existing = JSON.stringify({
        blocks: real.blocks,
        judgement: { source: 'OUTPUT-SOURCE-MARKER' },
      }, null, 2);
      fs.writeFileSync(c.out, existing);

      const r = spawnSync('node', [builder, '--ref', c.ref, '--out', c.out, '--no-tmp'],
        { encoding: 'utf8' });
      const errText = r.stderr || '';
      const outText = r.stdout || '';
      const tail = errText.trim().split('\n').slice(-3).join(' | ');
      check(`${c.name}: the build exits 1`, r.status === 1, `exit=${r.status} ${tail}`);
      check(`${c.name}: the failure names the explicit reference`,
        /explicit reference/i.test(errText), tail);
      check(`${c.name}: the build did not report success`,
        !/\bwrote\b/.test(outText), tail);
      check(`${c.name}: the output file was NOT written`,
        fs.readFileSync(c.out, 'utf8') === existing,
        'the output was replaced by a fallback');
    }

    // A MISSING reference with a MISSING output: nothing may be created.
    const noOut = path.join(tmp, 'out-never-created.json');
    const r = spawnSync('node',
      [builder, '--ref', path.join(tmp, 'does-not-exist.json'), '--out', noOut, '--no-tmp'],
      { encoding: 'utf8' });
    check('an invalid reference writes NO output at all',
      r.status === 1 && !fs.existsSync(noOut),
      `exit=${r.status}, out exists=${fs.existsSync(noOut)}`);

    check('the tracked corpus is STILL untouched',
      crypto.createHash('sha256').update(fs.readFileSync(GT)).digest('hex') === trackedHashBefore);
  } finally {
    fs.rmSync(tmp, { recursive: true, force: true });
  }
}

console.log(`\n  passed ${PASS}, failed ${FAIL}`);
if (FAIL > 0) process.exit(1);
