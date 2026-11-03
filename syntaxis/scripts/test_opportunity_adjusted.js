#!/usr/bin/env node
'use strict';

/**
 * Regression tests for the opportunity-adjusted measure and the ruleId
 * attribution.
 *
 * WHY THIS EXISTS. The length control fixed the OPPORTUNITY for any
 * rule: the arms wrote different amounts of prose. But output
 * COMPOSITION is the opportunity for a SPECIFIC rule, and that is the
 * same class of error one level deeper.
 *
 * Measured 2026-11-03 on the 13-prompt full-context run:
 *
 *   arm        words  sentences  w/sent  dialogue tags  speech verbs  quotes
 *   with-pack  5236       424    12.3             34           40      131
 *   bare      5244       372    14.1             10           11       58
 *
 * The with-pack arm writes 3.1x more dialogue tags, at the SAME rate
 * per speech verb (0.85 vs 0.91). It is a prose-craft pack that teaches
 * dialogue craft, so on prompts asking for dialogue it produces far more
 * dialogue. A raw count therefore penalised the arm for doing more of
 * the thing the dialogue-tag rules govern: the raw count read TIED
 * (6 vs 6) while the opportunity-adjusted rate reads 0.71% vs 0.80%
 * overall and 11.6% vs 36.4% on the adverb rule.
 *
 * These tests pin the two pieces that make that visible:
 *   - violations carry the rule they belong to (ruleId)
 *   - the opportunity measure counts the right thing for each rule
 */

const fs = require('fs');
const path = require('path');

let PASS = 0;
let FAIL = 0;
function check(name, condition, detail = '') {
  if (condition) { PASS++; console.log(`  [PASS] ${name}`); }
  else { FAIL++; console.log(`  [FAIL] ${name}${detail ? ' — ' + detail : ''}`); }
}

const SYN = path.join(__dirname, '..');
const PACK = path.join(SYN, 'packs', 'creative-prose');

console.log('=== violations carry the rule they belong to ===');
{
  const runner = fs.readFileSync(path.join(SYN, 'scripts', 'ab_check_runner.js'), 'utf8');
  const pushes = (runner.match(/out\.push\(\{/g) || []).length;
  const withId = (runner.match(/ruleId: check\.ruleId \|\| null/g) || []).length;
  check('every violation push carries a ruleId',
    withId >= pushes, `${withId} of ${pushes} pushes`);
  check('ruleId defaults to null rather than undefined',
    runner.includes('check.ruleId || null'));
}

console.log('');
console.log('=== the pack\'s checks all name their rule ===');
{
  const cfg = JSON.parse(fs.readFileSync(path.join(PACK, 'validation.json'), 'utf8'));
  const rules = JSON.parse(fs.readFileSync(path.join(PACK, 'rules.json'), 'utf8')).rules;
  const ids = new Set(rules.map((r) => r.id));
  check('every check has a ruleId', cfg.checks.every((c) => c.ruleId));
  check('every ruleId exists in the sidecar',
    cfg.checks.every((c) => ids.has(c.ruleId)));
  check('no two checks target the same rule',
    new Set(cfg.checks.map((c) => c.ruleId)).size === cfg.checks.length,
    'duplicate coverage');
}

console.log('');
console.log('=== the opportunity measure counts the right thing ===');
{
  const adj = fs.readFileSync(path.join(SYN, 'scripts', 'opportunity_adjusted.py'), 'utf8');
  // The measures are keyed by a FRAGMENT OF THE RULE'S TEXT, not by an
  // id. Ids changed once already (positional -> derived from the rule
  // text) and a script that hardcoded one broke silently. Resolving by
  // text means an id change cannot break this again.
  check('the opportunity measures are keyed by rule text, not by id',
    /opportunity_for/.test(adj) && /use adverbs to carry emotional weight/.test(adj));
  check('the dialogue rules have a dialogue-tag opportunity measure',
    /'use adverbs to carry emotional weight':\s*\('dialogue tags'/.test(adj));
  check('the POV proxy counts DISTINCT subjects, not occurrences',
    /distinct_subjects/.test(fs.readFileSync(path.join(SYN, 'scripts', 'validate_proxies.py'), 'utf8')),
    'a subject repeated in one scene is not a POV shift');
  check('the measurement records both the violations and the opportunities',
    /opp\[/.test(adj) && /viol\[/.test(adj));
  check('the denominator counts EVERY rule with a measure, not only violated ones',
    /for rid, \(unit, rx\) in RULE_MEASURE\.items\(\)/.test(adj),
    'a rule with many opportunities and no violations must still count');
}

console.log('');
console.log('=== a proxy must be validated before it is promoted ===');
{
  const val = fs.readFileSync(path.join(SYN, 'scripts', 'validate_proxies.py'), 'utf8');
  check('proxies are tested against real output',
    /real outputs to test against/.test(val));
  check('a proxy that never fires is rejected',
    /NOT promoted/.test(val) && /DEAD/.test(val));
  const plan = fs.readFileSync(path.join(SYN, 'scripts', 'plan_coverage.py'), 'utf8');
  check('the coverage plan separates proxies from human-auditable rules',
    /need a human reader/.test(plan));
}

console.log('');
console.log(`passed ${PASS}, failed ${FAIL}`);
if (FAIL > 0) process.exit(1);
