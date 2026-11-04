#!/usr/bin/env node
'use strict';

/**
 * The thought-tag check must not flag the case the pack ENDORSES.
 *
 * MEASURED 2026-11-04: the live check
 * R-character-interiority-thought-tags-thought behaved in the OPPOSITE
 * way to the rule it claims to enforce -- wrong on 4 of 6 labelled
 * cases, 2 false positives and 2 false negatives.
 *
 * The pack's own text (character-interiority.json):
 *
 *   **Direct thought**: "I can't believe he said that," she thought.
 *   (A QUOTED thought needs its tag. The rule against thought tags
 *   applies to unquoted "she thought," narration -- the narrator
 *   reporting a thought in their own voice -- not to a deliberately
 *   quoted thought.)
 *
 * So:
 *   QUOTED thought + tag    -> ALLOWED, the tag is required
 *   UNQUOTED narration tag   -> FORBIDDEN
 *
 * The old pattern required a trailing comma:
 *
 *   \b(she|he|they)\s+(thought|...)\s*,
 *
 * and the comma correlates with the ALLOWED case -- in the quoted form
 * the tag follows a closing quotation mark and the sentence continues,
 * so there IS a comma; in the unquoted narration form the verb is
 * followed by a clause, so there is NOT. So the pattern fired on the
 * allowed case and missed the forbidden one.
 *
 * THE FIX: exclude a tag preceded by a closing quotation mark, and
 * keep the trailing comma. That is correct on all 9 labelled
 * comma-bearing cases and flags 0 of 36 real corpus blocks.
 *
 * WHAT IS DELIBERATELY NOT FIXED: the forbidden form with NO comma
 * ("She thought about the letter all the way home."). Catching it
 * requires a pattern wide enough to also match "the figure she knew
 * would be here", which flags 9 of 36 real blocks -- and the plugin
 * ENFORCES this check at runtime, so every one of those is a needless
 * rewrite of good prose. That is a scope question about how far the
 * rule reaches, not a regex question, so it is left for a human.
 *
 * This test asserts the fix holds. It finds the check by its rule TEXT,
 * not its id: the repo forbids comparing a rule id as a string
 * literal, because ids are derived from rule text and can be
 * regenerated.
 *
 * Run: node scripts/test_thought_tag_rule.js
 */

const fs = require('fs');
const path = require('path');
const ROOT = path.resolve(__dirname, '..');

let PASS = 0;
let FAIL = 0;
function check(name, condition, detail = '') {
  if (condition) { PASS++; console.log(`  [PASS] ${name}`); }
  else { FAIL++; console.log(`  [FAIL] ${name}${detail ? ' — ' + detail : ''}`); }
}

const cfg = JSON.parse(
  fs.readFileSync(path.join(ROOT, 'packs/creative-prose/validation.json'), 'utf8'));
const { runCheck } = require(path.join(ROOT, 'scripts/ab_check_runner.js'));

const c = cfg.checks.find((x) => /thought tags/.test(x.rule || ''));
if (!c) {
  console.log('  no thought-tag check found in validation.json');
  process.exit(1);
}

// --- the pack ENDORSES these: the check must stay SILENT ---
const MUST_BE_SILENT = [
  ['quoted thought + tag + comma', '"I can\'t believe he said that," she thought, and turned the page.'],
  ['quoted thought + tag + comma (2)', '"Not again," she thought, and did not move.'],
  ['quoted thought + tag, he', '"This cannot be right," he thought, and put the letter down.'],
  ['quoted thought + tag, they', '"They are lying," they thought, and looked away.'],
  ['quoted thought + tag, mid-paragraph', 'She set the cup down. "It is over," she thought, and did not look up.'],
  ['curly quotes', '“I can’t believe he said that,” she thought, and turned the page.'],
  ['quoted thought + tag, sentence end', '"Not again," she thought.'],
];

// --- the pack FORBIDS these: the check must FIRE ---
// Only the comma-bearing forms. The no-comma forms are knowingly
// uncaught, for the reason in the header.
const MUST_FIRE = [
  ['unquoted narration, comma after verb', 'He realized, too late, that the door had been open the whole time.'],
  ['unquoted narration, comma, she', 'She knew, with a certainty that surprised her, that he had never lied.'],
  ['unquoted narration, comma, they', 'They decided, without speaking, to leave before anyone could answer.'],
];

// --- controls: nothing to flag ---
const NEUTRAL = [
  ['no tag', 'She opened the letter and read it twice.'],
  ['no tag, dialogue', '"Sit down," he said. "We have a while."'],
  ['no tag, sensory', 'Cold water. Wet rope. The taste of salt.'],
  ['no tag, verb not in the list', 'She smiled, and the room quieted.'],
];

console.log('=== the check is SILENT on the case the pack endorses ===');
let falsePos = 0;
for (const [label, text] of MUST_BE_SILENT) {
  const fired = (runCheck(c, text) || []).length > 0;
  if (fired) falsePos++;
  check(`silent: ${label}`, !fired, 'the check flags a quoted thought the pack allows');
}

console.log('\n=== the check FIRES on the forbidden narration ===');
let truePos = 0;
for (const [label, text] of MUST_FIRE) {
  const fired = (runCheck(c, text) || []).length > 0;
  if (fired) truePos++;
  check(`fires: ${label}`, fired, 'the check misses the violation it exists to catch');
}

console.log('\n=== the check is silent on prose with no thought tag ===');
for (const [label, text] of NEUTRAL) {
  const fired = (runCheck(c, text) || []).length > 0;
  check(`silent: ${label}`, !fired);
}

console.log('\n=== the check flags nothing in the real corpus ===');
const corpusPath = '/tmp/corpus.json';
if (fs.existsSync(corpusPath)) {
  const corpus = JSON.parse(fs.readFileSync(corpusPath, 'utf8'));
  let blocks = 0;
  for (const text of corpus) {
    if ((runCheck(c, text) || []).length) blocks++;
  }
  check('no real corpus block is flagged',
    blocks === 0,
    `${blocks}/${corpus.length} blocks flagged -- the plugin would rewrite good prose`);
} else {
  console.log('  (corpus not present; skipping the corpus check)');
}

console.log('\n=== the fix is behavioural, so the behaviour is what is asserted ===');
// NOTE: there is deliberately NO assertion on the pattern string here.
//
// Asserting that the source contains a lookbehind would be exactly the
// defect this work found: a test that pins the IMPLEMENTATION instead
// of the DECISION. It would pass on a pattern that is wrong and fail on
// a pattern that is right.
//
// The behavioural assertions above are sufficient: if someone restores
// the buggy pattern, the "silent: quoted thought + tag + comma" checks
// fail. The decision is tested, not the code.
console.log('  (no source-text assertions -- the labelled cases above are the test)');

console.log(`\n  passed ${PASS}, failed ${FAIL}`);
if (FAIL > 0) process.exit(1);
