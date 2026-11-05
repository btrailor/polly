#!/usr/bin/env node
'use strict';

/**
 * The ground-truth harness: make procedure §2 step 4 repeatable.
 *
 * WHAT §2 STEP 4 SAYS
 *
 *   "Exercise ground truth with interaction (input, reload, edge cases),
 *    not just clean load."
 *
 * That was a manual ritual. It is now a command that exits non-zero
 * when the pack is not trustworthy, so a pack change can be validated
 * without a person reading output.
 *
 * WHAT IT MEASURES, AND WHY EACH PART IS SEPARATE
 *
 * The pack's checks are mechanical, and a mechanical check has two
 * independent failure modes. A harness that reported one number would
 * hide the difference between them:
 *
 *   1. THE CHECK FIRES WHEN IT SHOULD NOT. A false positive. The prose
 *      is fine and the pack says it is not. This is the dangerous one:
 *      it trains the reader to ignore the pack, and it makes the
 *      specialist revise correct prose.
 *
 *   2. THE CHECK MISSES A REAL VIOLATION. A false negative. The prose
 *      breaks a rule the pack states and the check does not see it.
 *      This is what the 2026-11-03 measurement found: the creative-prose
 *      specialist broke two rules the pack states, while the pack's own
 *      mechanical checks reported 0 violations.
 *
 * The harness measures both, SEPARATELY, against real model output:
 *
 *   - PRECISION: of the blocks the check fires on, how many are real?
 *     Measured against the reader's judgement, recorded in the
 *     ground-truth file.
 *   - SENSITIVITY: of the blocks the reader judged to break a rule,
 *     how many does the check catch?
 *
 * The corpus is rebuilt from the tracked A/B reports if it is missing,
 * so this works after a reboot -- which the old /tmp-dependent scripts
 * did not.
 *
 * Usage:
 *   node scripts/ground_truth_harness.js
 *   node scripts/ground_truth_harness.js --json
 *   node scripts/ground_truth_harness.js --rebuild
 *
 * Exit codes:
 *   0 = the harness ran and the pack's checks are within tolerance
 *   1 = a check is outside tolerance, or the harness could not run
 */

const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');

const ROOT = path.resolve(__dirname, '..');
const PACK_DIR = path.join(ROOT, 'packs', 'creative-prose');
const GROUND_TRUTH = path.join(PACK_DIR, 'ground-truth.json');
const VALIDATION = path.join(PACK_DIR, 'validation.json');
const TMP_COPY = '/tmp/corpus.json';

function parseArgs(argv) {
  const out = { json: false, rebuild: false };
  for (let i = 2; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--json') out.json = true;
    else if (a === '--rebuild') out.rebuild = true;
  }
  return out;
}

/**
 * Load the ground truth, rebuilding it from the tracked reports if it is
 * missing.
 *
 * The corpus used to live ONLY in /tmp, which macOS is free to clear --
 * and SIXTEEN scripts depend on it. The rebuild is what makes this
 * harness survive a reboot.
 */
function loadGroundTruth(rebuild) {
  if (!fs.existsSync(GROUND_TRUTH) || rebuild) {
    const script = path.join(ROOT, 'scripts', 'build_ground_truth.js');
    const args = rebuild ? [] : ['--no-tmp'];
    try {
      execFileSync('node', [script, ...args], { encoding: 'utf8', stdio: 'pipe' });
    } catch (e) {
      const msg = (e.stdout || '') + (e.stderr || '');
      throw new Error(`could not rebuild the ground truth:\n${msg.trim()}`);
    }
  }
  if (!fs.existsSync(GROUND_TRUTH)) {
    throw new Error(`no ground truth at ${GROUND_TRUTH}, and it could not be rebuilt`);
  }
  return JSON.parse(fs.readFileSync(GROUND_TRUTH, 'utf8'));
}

/**
 * A sentence is the unit that matters: the rule is about prose, so the
 * context that decides is the sentence the match sits in.
 */
function sentenceAround(text, idx) {
  const before = text.slice(0, idx);
  const after = text.slice(idx);
  const sStart = Math.max(
    before.lastIndexOf('. '), before.lastIndexOf('? '), before.lastIndexOf('! '),
    before.lastIndexOf('.\n'), before.lastIndexOf('?\n'), before.lastIndexOf('!\n'),
    -1) + 1;
  const endRel = Math.min(
    ...['. ', '? ', '! ', '.\n', '?\n', '!\n']
      .map((d) => { const i = after.indexOf(d); return i === -1 ? Infinity : i; }));
  const sEnd = Number.isFinite(endRel) ? idx + endRel + 1 : text.length;
  return text.slice(sStart, sEnd).trim();
}

/**
 * The reader's judgement, recorded per block.
 *
 * A block is one of:
 *   { type: 'prompt' }          the prompt itself -- no prose to judge
 *   { type: 'prose', violations: [ruleId, ...] }   what a reader found
 *   { type: 'prose', violations: [] }              clean prose
 *
 * The judgement is the expensive part: it was produced by reading every
 * block against the pack's rules, and it is recorded so the harness does
 * not have to re-read them. What the harness DOES is re-run the checks
 * and compare, so a change to a check is immediately visible.
 */
function loadJudgement(groundTruth) {
  const j = groundTruth.judgement;
  if (j) return j;
  return null;
}

function main() {
  const args = parseArgs(process.argv);

  let groundTruth;
  try {
    groundTruth = loadGroundTruth(args.rebuild);
  } catch (e) {
    console.error(`  HARNESS ERROR: ${e.message}`);
    process.exit(1);
  }

  const cfg = JSON.parse(fs.readFileSync(VALIDATION, 'utf8'));
  const checks = cfg.checks || [];
  const blocks = groundTruth.blocks || [];
  const judgement = loadJudgement(groundTruth);

  const prose = blocks.filter((b) => b.length >= 500);
  const prompts = blocks.filter((b) => b.length < 500);

  if (!args.json) {
    console.log('=== GROUND-TRUTH HARNESS ===');
    console.log(`  pack:        ${cfg.packId}`);
    console.log(`  corpus:      ${blocks.length} blocks (${prose.length} prose, ${prompts.length} prompts)`);
    console.log(`  ground truth: ${groundTruth.groundTruthFile || 'ground-truth.json'}`);
    console.log(`  checks:      ${checks.length}`);
    console.log('');
  }

  if (!judgement) {
    // No recorded judgement yet. The harness can still run the checks
    // and report the firing rate, but it cannot judge precision
    // without a reader's verdict -- and it must say so rather than
    // report a number that looks like precision.
    if (!args.json) {
      console.log('  NO RECORDED READER JUDGEMENT in the ground-truth file.');
      console.log('  The firing rate below is NOT precision: it says how often a');
      console.log('  check fires, not how often it is right.');
      console.log('');
    }
    const firing = measureFiring(checks, prose);
    if (!args.json) printFiring(firing);
    if (args.json) console.log(JSON.stringify({ error: 'no recorded judgement', firing }, null, 2));
    process.exit(1);
  }

  // Run each check over every prose block and compare against the
  // recorded judgement.
  //
  // THE BLOCK KEY IS THE CORPUS INDEX, NOT A POSITION IN THE PROSE LIST.
  //
  // This is the second version of this harness. The first keyed every
  // judgement by the block's position among the prose blocks (0-22),
  // while the judgement file was recorded against the CORPUS index
  // (1-35, with gaps for the prompts). Every verdict landed against
  // the wrong block: 11 of 13 firings came back unadjudicated, and the
  // two that did match were false coincidences.
  //
  // The corpus index is the stable identity. A block is a block because
  // of WHERE IT IS in the corpus, not because of where it falls in a
  // filtered list -- and the filtered list changes the moment a prompt
  // is added or removed.
  const { runCheck } = require(path.join(ROOT, 'scripts', 'ab_check_runner.js'));
  const proseWithIndex = blocks
    .map((text, index) => ({ text, index }))
    .filter((b) => b.text.length >= 500);
  const judged = judgement.proseBlocks || {};

  // THE CHECK ADJUDICATION is the ground truth for PRECISION.
  //
  // It is a separate record from the reader-judged rules, because the
  // reading pass deliberately SKIPPED every rule that already had a
  // mechanical check. Measuring a check's precision against a
  // judgement that never looked at it would report 0% for every check
  // -- a measurement artifact, not a result.
  //
  // The adjudication records, per block and rule, whether the check
  // fired on a REAL break (true) or on prose where the rule was not
  // broken (false). The false verdicts are the ones that matter at
  // runtime: the plugin makes the model rewrite good prose on every
  // one of them.
  const checkVerdicts = (judgement.checkAdjudication && judgement.checkAdjudication.verdicts) || {};
  const checkDetail = (judgement.checkAdjudication && judgement.checkAdjudication.detail) || [];

  // Which firings have NO recorded verdict? Those are UNADJUDICATED,
  // and they are counted separately rather than being assumed false.
  // Assuming they are false would understate precision; assuming they
  // are true would overstate it. Counting them apart is the only
  // honest option, and it tells the reader what work is outstanding.
  let unadjudicated = 0;

  const results = [];
  for (const check of checks) {
    const ruleId = check.ruleId || null;
    let fired = 0;
    let truePositive = 0;
    let falsePositive = 0;
    let missed = 0;
    let noVerdict = 0;
    const fpSentences = [];

    for (const { index: idx, text } of proseWithIndex) {
      const hits = runCheck(check, text) || [];
      const recorded = judged[String(idx)] || [];
      const actuallyBroken = recorded.includes(ruleId);

      if (hits.length) {
        fired++;
        // The adjudication is per block AND rule.
        const v = (checkVerdicts[String(idx)] || {})[ruleId];
        if (v === 'true') {
          truePositive++;
        } else if (v === 'false') {
          falsePositive++;
          const re = new RegExp(check.pattern, check.flags ? check.flags.replace('g', '') : 'g');
          const found = text.match(re);
          if (found) {
            const at = text.indexOf(found[0]);
            fpSentences.push(sentenceAround(text, at));
          }
        } else {
          noVerdict++;
          unadjudicated++;
        }
      } else if (actuallyBroken) {
        // The reader judged this rule broken and the check did not see
        // it. That is a MISSED violation.
        missed++;
      }
    }

    // Precision is over the ADJUDICATED firings only. An unadjudicated
    // firing is excluded rather than counted either way.
    const adjudicated = truePositive + falsePositive;
    const precision = adjudicated > 0 ? truePositive / adjudicated : null;
    const sensitivity = (truePositive + missed) > 0
      ? truePositive / (truePositive + missed)
      : null;

    results.push({
      ruleId,
      rule: (check.rule || '').slice(0, 90),
      firedOnBlocks: fired,
      adjudicatedFirings: adjudicated,
      truePositive,
      falsePositive,
      unadjudicated: noVerdict,
      missed,
      precision,
      sensitivity,
      falsePositiveSentences: fpSentences.slice(0, 2),
    });
  }

  // The summary: the two failure modes, kept apart.
  const anyFired = results.filter((r) => r.firedOnBlocks > 0);
  const withPrecision = results.filter((r) => r.precision !== null);
  const avgPrecision = withPrecision.length
    ? withPrecision.reduce((s, r) => s + r.precision, 0) / withPrecision.length
    : null;
  const withSensitivity = results.filter((r) => r.sensitivity !== null);
  const avgSensitivity = withSensitivity.length
    ? withSensitivity.reduce((s, r) => s + r.sensitivity, 0) / withSensitivity.length
    : null;
  const totalMissed = results.reduce((s, r) => s + r.missed, 0);
  const totalFalsePositives = results.reduce((s, r) => s + r.falsePositive, 0);
  const totalTruePositives = results.reduce((s, r) => s + r.truePositive, 0);

  // TWO PRECISION FIGURES, because they measure different things and
  // reporting only one of them would mislead.
  //
  //   averagePrecision  the MEAN across checks. A check that fires once
  //                     and is right counts as much as a check that
  //                     fires seven times and is never right.
  //
  //   pooledPrecision   ALL firings pooled. This is the one that
  //                     matches the plugin's runtime cost: every false
  //                     positive makes the model rewrite good prose, so
  //                     the check that fires most and is least right
  //                     should weigh most.
  //
  // On the 2026-11-04 adjudication: mean 42%, pooled 23%. The gap IS
  // the finding -- R-prose-style-adverbs-carry-emotional fires 7 times
  // and is wrong every time, and the mean hides that behind two
  // checks that fire once and are right.
  const pooledAdjudicated = totalTruePositives + totalFalsePositives;
  const pooledPrecision = pooledAdjudicated > 0
    ? totalTruePositives / pooledAdjudicated
    : null;

  const summary = {
    pack: cfg.packId,
    corpusBlocks: blocks.length,
    proseBlocks: prose.length,
    checks: checks.length,
    checksThatFired: anyFired.length,
    averagePrecision: avgPrecision,
    pooledPrecision,
    averageSensitivity: avgSensitivity,
    totalTruePositives,
    totalMissedViolations: totalMissed,
    totalFalsePositives,
    totalUnadjudicated: unadjudicated,
    results,
  };

  if (args.json) {
    // JSON MODE EXITS 0.
    //
    // The JSON IS the result; a consumer reads the numbers from it. The
    // non-zero exit is for the human-readable mode, where it is a
    // signal a script can act on. Making --json exit 1 as well would
    // mean every consumer has to catch the exception just to read the
    // output.
    console.log(JSON.stringify(summary, null, 2));
    return;
  }
  printSummary(summary);

  // THE EXIT CODE IS THE POINT.
  //
  // A false positive and a missed violation are different failures and
  // get different tolerances: a check that fires wrongly is more
  // damaging than one that misses, because it makes the reader stop
  // trusting the pack.
  //
  // TWO THRESHOLDS, because two things can be wrong:
  //
  //   perCheckPrecision  EVERY check that fires must be right most of
  //                      the time. One bad check is one bad rule the
  //                      pack enforces on every draft.
  //
  //   pooledPrecision    ALL firings pooled must clear the floor. This
  //                      is the runtime cost: every false positive
  //                      makes the model rewrite good prose.
  //
  // The per-check floor is the stricter one on the current corpus:
  // R-prose-style-adverbs-carry-emotional is at 0%, so the harness
  // fails even though the pooled figure is 23%.
  const PRECISION_FLOOR = 0.9;
  const POOLED_PRECISION_FLOOR = 0.9;
  const MAX_MISSED = 0;
  const badPrecision = results.filter((r) => r.precision !== null && r.precision < PRECISION_FLOOR);
  const missedChecks = results.filter((r) => r.missed > MAX_MISSED);
  const pooledOk = pooledPrecision === null || pooledPrecision >= POOLED_PRECISION_FLOOR;

  if (!args.json) {
    console.log('');
    console.log('=== VERDICT ===');
    console.log(`  per-check precision floor: ${PRECISION_FLOOR}`);
    console.log(`  pooled precision floor:    ${POOLED_PRECISION_FLOOR}`);
    console.log(`  max missed violations per check: ${MAX_MISSED}`);
    if (unadjudicated) {
      console.log(`  NOTE: ${unadjudicated} firing(s) have no recorded verdict. They are`);
      console.log('  excluded from the precision figure rather than assumed either way.');
    }
    if (badPrecision.length === 0 && missedChecks.length === 0 && pooledOk) {
      console.log('  PASS: every adjudicated firing is right, and nothing was missed.');
    } else {
      for (const r of badPrecision) {
        console.log(`  FAIL (precision): ${r.ruleId || '(no rule id)'} at ${r.precision.toFixed(2)}`);
        for (const s of r.falsePositiveSentences) {
          console.log(`      fires on: "${s.slice(0, 110)}"`);
        }
      }
      for (const r of missedChecks) {
        console.log(`  FAIL (missed): ${r.ruleId || '(no rule id)'} missed ${r.missed} real violation(s)`);
      }
      if (!pooledOk) {
        console.log(`  FAIL (pooled precision): ${(pooledPrecision * 100).toFixed(0)}% < ${(POOLED_PRECISION_FLOOR * 100).toFixed(0)}%`);
      }
    }
  }

  if (badPrecision.length || missedChecks.length || !pooledOk) process.exit(1);
}

function measureFiring(checks, prose) {
  const { runCheck } = require(path.join(ROOT, 'scripts', 'ab_check_runner.js'));
  const firing = [];
  for (const check of checks) {
    let fired = 0;
    for (const text of prose) {
      const hits = runCheck(check, text) || [];
      if (hits.length) fired++;
    }
    firing.push({ ruleId: check.ruleId || null, firedOnBlocks: fired });
  }
  return firing;
}

function printFiring(firing) {
  console.log('  FIRING RATE (not precision)');
  for (const f of firing) {
    if (f.firedOnBlocks) console.log(`    ${String(f.firedOnBlocks).padStart(2)} block(s)  ${f.ruleId || '(no rule id)'}`);
  }
  const quiet = firing.filter((f) => !f.firedOnBlocks).length;
  console.log(`    ${quiet} check(s) fired on nothing`);
}

function printSummary(s) {
  console.log('=== PRECISION (fires only when the rule really broke) ===');
  const withP = s.results.filter((r) => r.precision !== null);
  if (withP.length === 0) console.log('  (no check fired on any block)');
  for (const r of withP) {
    const mark = r.precision >= 0.9 ? '  ' : '!!';
    console.log(`  ${mark} ${String(r.firedOnBlocks).padStart(2)} fired  ${(r.precision * 100).toFixed(0).padStart(3)}% right  ${r.ruleId || '(no rule id)'}`);
    for (const sent of r.falsePositiveSentences) {
      console.log(`        fires on: "${sent.slice(0, 100)}"`);
    }
  }
  console.log('');
  console.log('=== SENSITIVITY (catches what really broke) ===');
  const withS = s.results.filter((r) => r.sensitivity !== null);
  if (withS.length === 0) console.log('  (no judged violation was missed)');
  for (const r of withS) {
    const mark = r.missed === 0 ? '  ' : '!!';
    console.log(`  ${mark} ${String(r.missed).padStart(2)} missed  ${(r.sensitivity * 100).toFixed(0).padStart(3)}% caught  ${r.ruleId || '(no rule id)'}`);
  }
  console.log('');
  console.log('=== TOTALS ===');
  console.log(`  checks:                ${s.checks}`);
  console.log(`  checks that fired:     ${s.checksThatFired}`);
  console.log(`  average precision:     ${s.averagePrecision === null ? 'n/a' : (s.averagePrecision * 100).toFixed(0) + '%'}   (mean across checks)`);
  console.log(`  pooled precision:      ${s.pooledPrecision === null ? 'n/a' : (s.pooledPrecision * 100).toFixed(0) + '%'}   (all firings pooled -- the runtime cost)`);
  console.log(`  average sensitivity:   ${s.averageSensitivity === null ? 'n/a' : (s.averageSensitivity * 100).toFixed(0) + '%'}`);
  console.log(`  true positives:        ${s.totalTruePositives}`);
  console.log(`  missed violations:     ${s.totalMissedViolations}`);
  console.log(`  false positives:       ${s.totalFalsePositives}`);
  console.log(`  unadjudicated:         ${s.totalUnadjudicated}`);
}

if (require.main === module) main();
