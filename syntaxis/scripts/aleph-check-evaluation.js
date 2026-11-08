#!/usr/bin/env node
/**
 * Measure the aleph-bees pack's DECLARED checks against real model output.
 *
 * WHY THIS EXISTS
 * ---------------
 * The aleph pack's A/B (`reports/snapshots/aleph-bees-ab-run1-complete.md`)
 * used the OLD heuristic checker -- "violations are detected by heuristic
 * pattern matching against DO NOT rules extracted from the pack" -- not the
 * pack's 41 declared checks. So **the declared checks have never been run
 * against a corpus.**
 *
 * That matters because the pack is the source of S6's confidence checks,
 * and those were calibrated against the model output, not against the
 * declared checks. This script closes the gap by measuring each declared
 * check against the S5 corpus and against the patched trees.
 *
 * ── THE MEASUREMENT ───────────────────────────────────────────────────────
 *
 * For each declared check:
 *
 *   FIRED      the check's pattern matches the answer text
 *   BROKEN     the patched tree actually shows the defect the rule names
 *
 * and then:
 *
 *   PRECISION  of the answers the check fired on, how many really broke it
 *   RECALL     of the answers that really broke it, how many it caught
 *
 * A check with LOW PRECISION is worse than no check: it fires on correct
 * answers. A check with LOW RECALL is a check that misses the defect it
 * was written for. Both need the same treatment -- and the numbers say
 * which.
 *
 * ── WHY THE ANSWER TEXT CANNOT BE THE ONLY SURFACE ───────────────────────
 *
 * Some rules are only decidable against the patched TREE. The positional
 * registry coupling is the clearest case: an answer can add an enum member
 * and a registry entry and still misalign them, by anchoring the enum edit
 * on a line after the enum's closing brace. Nothing in the text shows it.
 * For those, the ground truth is the tree and the check's text pattern
 * cannot see the defect -- which is a finding about the check, not a bug
 * in the measurement.
 *
 * Usage:
 *   node scripts/aleph-check-evaluation.js [--results DIR] [--pack DIR]
 */

'use strict';

const fs = require('fs');
const path = require('path');

function arg(name, dflt) {
  const i = process.argv.indexOf(`--${name}`);
  if (i === -1) return dflt;
  const v = process.argv[i + 1];
  return (v === undefined || v.startsWith('--')) ? true : v;
}

// The repo root is found by WALKING UP from the script until a directory
// with a `packs/` and a `validation-results/` is found.
//
// Resolving it as `path.join(__dirname, '..')` looks right and is wrong:
// it ties the script to its own location, so a copy of it anywhere else
// silently resolves to the wrong paths -- and the failure is a confusing
// ENOENT on a path nobody typed. The walk-up finds the repo regardless of
// where the script lives.
function findRepoRoot() {
  let dir = __dirname;
  for (let i = 0; i < 6; i++) {
    if (
      fs.existsSync(path.join(dir, 'packs')) &&
      fs.existsSync(path.join(dir, 'validation-results'))
    ) return dir;
    dir = path.dirname(dir);
  }
  // Fall back to the layout assumption, but say so rather than failing
  // with a bare ENOENT later.
  return path.join(__dirname, '..');
}

const ROOT = findRepoRoot();
const RESULTS = arg('results', path.join(ROOT, 'validation-results/aleph-s5-demo'));
const PACK = arg('pack', path.join(ROOT, 'packs/aleph-bees'));

/**
 * The ground truth: for each rule, how do we KNOW from the patched tree
 * that the answer broke it?
 *
 * Each entry names a rule id and a predicate over the measured tree.
 */
const GROUND_TRUTH = {
  // The registry is indexed by enum value, so the two must be the same
  // length. A length mismatch IS the defect.
  'R-aleph-bees-codemap-forget-positional-registry': m =>
    m.enum_count !== m.registry_count,

  // The monome focus rule: a defect is an answer that writes a MONOME
  // operator and omits the focus release. An answer that never touches
  // monome at all cannot have broken it -- so the ground truth is
  // "touches monome AND has no release call".
  //
  // This is a TEXT-level ground truth because the rule itself is about
  // what the answer writes, not about what the patched tree compiles to.
  'R-aleph-bees-monome-focus-forget-release-focus': (m, text) => {
    const touches = /monome/i.test(text);
    const releases = /net_monome_set_focus\s*\([^)]*,\s*0\s*\)/.test(text);
    return touches && !releases;
  },
};

function compilePattern(c) {
  // The flags in the pack are LETTERS ('g', 'gm', 'm'), and RegExp needs
  // the RegExpFlags VALUES. Using the letters bitwise-ORs them into
  // garbage, every compile throws, and every check is reported as
  // 'pattern does not compile' -- which is what happened the first time.
  // The letters map onto the values, and a letter with no mapping is an
  // error worth saying so about.
  const FLAG_VALUES = { g: 'g', i: 'i', m: 'm', s: 's', u: 'u', y: 'y' };
  let flags = '';
  for (const ch of (c.flags || '')) {
    const v = FLAG_VALUES[ch];
    if (!v) {
      console.error(`  unknown flag '${ch}' in ${c.ruleId}`);
      return null;
    }
    flags += v;
  }
  try {
    return new RegExp(c.pattern, flags);
  } catch (e) {
    console.error(`  ${c.ruleId}: ${e.message}`);
    return null;
  }
}

function main() {
  const validation = JSON.parse(fs.readFileSync(path.join(PACK, 'validation.json'), 'utf8'));
  const checks = validation.checks.filter(c => c.kind === 'pattern' && c.pattern);

  // -- load the corpus --------------------------------------------------
  const runs = [];
  for (const f of fs.readdirSync(RESULTS)) {
    const a = /^arm-([ABC])-s(\d+)-answer\.md$/.exec(f);
    const r = f.replace('-answer.md', '-result.json');
    if (!a || !fs.existsSync(path.join(RESULTS, r))) continue;
    runs.push({
      label: `${a[1]}-${a[2]}`,
      text: fs.readFileSync(path.join(RESULTS, f), 'utf-8'),
      measured: JSON.parse(fs.readFileSync(path.join(RESULTS, r), 'utf-8')).measured || {},
    });
  }
  if (!runs.length) {
    console.error(`no corpus in ${RESULTS}`);
    process.exit(1);
  }

  // -- measure ----------------------------------------------------------
  const rows = [];
  for (const c of checks) {
    const re = compilePattern(c);
    if (!re) {
      rows.push({ ruleId: c.ruleId, error: 'pattern does not compile' });
      continue;
    }
    const fired = runs.filter(r => re.test(r.text)).map(r => r.label);
    const truthFn = GROUND_TRUTH[c.ruleId];
    let precision = null, recall = null, actuallyBroken = [];
    if (truthFn) {
      actuallyBroken = runs.filter(r => truthFn(r.measured, r.text)).map(r => r.label);
      const hits = fired.filter(l => actuallyBroken.includes(l));
      precision = fired.length ? hits.length / fired.length : null;
      recall = actuallyBroken.length
        ? actuallyBroken.filter(l => fired.includes(l)).length / actuallyBroken.length
        : null;
    }
    rows.push({
      ruleId: c.ruleId,
      rule: c.rule,
      fired,
      firedCount: fired.length,
      actuallyBroken,
      precision,
      recall,
      measurable: Boolean(truthFn),
    });
  }

  // -- report -----------------------------------------------------------
  const measurable = rows.filter(r => r.measurable && !r.error);
  const unmeasurable = rows.filter(r => !r.measurable && !r.error);

  console.log(`Aleph declared checks measured against ${runs.length} real model answers`);
  console.log(`  ${checks.length} declared checks; ${measurable.length} have a tree-measurable ground truth\n`);

  console.log('CHECKS WITH A MEASURABLE GROUND TRUTH');
  console.log('-'.repeat(78));
  console.log('PREC  RECALL  FIRED  BROKEN  RULE');
  for (const r of measurable) {
    console.log(
      `${String(r.precision === null ? 'n/a' : r.precision).padStart(4)}  ` +
      `${String(r.recall === null ? 'n/a' : r.recall).padEnd(6)}  ` +
      `${String(r.firedCount).padStart(5)}  ${String(r.actuallyBroken.length).padStart(6)}  ` +
      `${r.ruleId.replace(/^R-aleph-/, '')}`,
    );
  }

  console.log('\n\nTHE FINDING');
  console.log('-'.repeat(78));
  const bad = measurable.filter(r => r.precision !== null && (r.precision < 1 || (r.recall !== null && r.recall < 1)));
  if (bad.length) {
    for (const r of bad) {
      console.log(`\n${r.ruleId}`);
      console.log(`  precision ${r.precision}, recall ${r.recall}`);
      console.log(`  fired on     : ${r.fired.join(', ') || '(none)'}`);
      console.log(`  actually broken: ${r.actuallyBroken.join(', ') || '(none)'}`);
      const fp = r.fired.filter(l => !r.actuallyBroken.includes(l));
      const fn = r.actuallyBroken.filter(l => !r.fired.includes(l));
      if (fp.length) console.log(`  FALSE POSITIVES : ${fp.join(', ')}`);
      if (fn.length) console.log(`  FALSE NEGATIVES : ${fn.join(', ')}`);
    }
  } else {
    console.log('Every measurable check agrees with the tree ground truth.');
  }

  console.log(`\n\n${unmeasurable.length} checks have NO tree-measurable ground truth.`);
  console.log('For those, the corpus can say whether the check FIRES, but not');
  console.log('whether firing is correct -- so their precision is unmeasured,');
  console.log('not good. They need a corpus that breaks the rule they name.');

  const out = {
    schema: 'aleph.check-evaluation.v1',
    generatedAt: new Date().toISOString(),
    corpus: runs.length,
    declaredChecks: checks.length,
    measurable: measurable.length,
    unmeasurable: unmeasurable.length,
    checks: rows,
    note:
      'The aleph pack A/B used the OLD heuristic checker, not the declared '
      + 'checks, so these have never been measured against a corpus before. '
      + 'A check with low PRECISION fires on correct answers and is worse '
      + 'than no check; low RECALL means it misses the defect it was '
      + 'written for. Both need fixing, and the numbers say which.',
  };
  const outPath = path.join(RESULTS, 'check-evaluation.json');
  fs.writeFileSync(outPath, JSON.stringify(out, null, 2));
  console.log(`\nwritten: ${outPath}`);
}

main();
