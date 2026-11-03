#!/usr/bin/env node
'use strict';

/**
 * Regression tests for the creative-prose pack's guidance.
 *
 * The 2026-11-03 A/B found a defect that no review of the prose could
 * see: three instructions that, taken together, pointed the model at a
 * mannered dialogue tag --
 *
 *   - "use 'said' as the default attribution. It is invisible."  (bare tag,
 *     but no instruction for where the emotion goes instead)
 *   - "'Whispered' over 'said quietly.'"  (teaches a mannered verb)
 *   - "DO NOT use adverbs to carry emotional weight"  (bans the result,
 *     offers no alternative)
 *
 * The model put the emotion in the tag because that was the only place
 * it had been told about. Measured: 14 weight-carrying adverbs with the
 * pack against 2 bare.
 *
 * The fix must survive. These tests pin it.
 *
 * Run: node scripts/test_pack_guidance.js
 */

const fs = require('fs');
const path = require('path');

let PASS = 0;
let FAIL = 0;
function check(name, condition, detail = '') {
  if (condition) { PASS++; console.log(`  [PASS] ${name}`); }
  else { FAIL++; console.log(`  [FAIL] ${name}${detail ? ' — ' + detail : ''}`); }
}

const PACK = path.join(__dirname, '..', 'packs', 'creative-prose', 'patterns');

// Normalised whitespace: the guidance wraps across lines, so a naive
// substring check on the raw body silently misses edits. That is not
// hypothetical -- it is how this file's own verification first reported
// the fix as missing when it was present.
function flat(name) {
  const body = JSON.parse(fs.readFileSync(path.join(PACK, `${name}.json`), 'utf8')).body;
  return body.replace(/\s+/g, ' ');
}

const dialogue = flat('dialogue-craft');
const prose = flat('prose-style');

console.log('=== the action-beat alternative is stated ===');
check('dialogue-craft says where the emotion goes',
  dialogue.includes('DO move the emotion into the dialogue and the action, never into the tag'));
check('dialogue-craft says the action beat IS the alternative',
  dialogue.includes('This is the alternative to the adverb'));
check('dialogue-craft says an action beat is where the weight goes',
  dialogue.includes('An action beat is where the emotion goes'));

console.log('');
console.log('=== the adverb ban has a positive alternative ===');
check('prose-style says where to put the weight',
  prose.includes('Put the weight in the verb or in the action beat instead'));
check('prose-style says what a modifier signals',
  prose.includes('If a tag needs a modifier, the scene is missing an action beat'));

console.log('');
console.log('=== the word-choice example is disambiguated ===');
check('prose-style flags the mannered-verb trap',
  prose.includes('that is the adverb problem wearing a different hat'));
check('the old ambiguous example is gone',
  !prose.includes('"Whispered" over "said quietly." The concrete word does the work of a phrase'));

console.log('');
console.log('=== the pack injects the guidance the model actually sees ===');
{
  const { SyntaxisRuntime } = require('../runtime/js/syntaxis-runtime');
  const rt = new SyntaxisRuntime(path.join(__dirname, '..', 'packs', 'creative-prose')).load();
  const text = rt.inject().replace(/\s+/g, ' ');
  check('the injected text contains the action-beat alternative',
    text.includes('never into the tag'), `${text.length} chars`);
  check('the injected text contains the adverb alternative',
    text.includes('Put the weight in the verb'));
  check('the injected text contains the word-choice disambiguation',
    text.includes('wearing a different hat'));
}

console.log('');
console.log('=== the checks that would catch the regression are declared ===');
{
  const cfg = JSON.parse(fs.readFileSync(
    path.join(__dirname, '..', 'packs', 'creative-prose', 'validation.json'), 'utf8'));
  const rules = cfg.checks.map((c) => c.rule).join(' | ');
  // The adverb rule is covered by ONE pattern check whose verb list is
  // the union of what used to be two checks (a pattern and a max-count).
  // Two checks on one rule double-counted: two adverb tags tripped the
  // pattern twice AND the max-count once, which is 3 violations for one
  // problem in the pack's terms.
  check('adverbs are checked',
    /adverb/i.test(rules), rules);
  check('a mannered dialogue tag is caught by one check',
    cfg.checks.some((c) => /adverb/i.test(c.rule) && /\\s\+\\w\+ly/.test(c.pattern)),
    JSON.stringify(cfg.checks.filter((c) => /adverb/i.test(c.rule)).map((c) => ({ kind: c.kind, pattern: c.pattern }))));
  check('the adverb check is not duplicated across two checks',
    cfg.checks.filter((c) => /adverb/i.test(c.rule)).length === 1,
    JSON.stringify(cfg.checks.filter((c) => /adverb/i.test(c.rule)).map((c) => c.kind)));
  check('a stock phrase is checked',
    /stock comparison|stock phrase/i.test(rules), rules);
  check('a directly-named emotion is checked',
    /name emotions|names an emotion/i.test(rules), rules);
}

console.log('');
console.log(`passed ${PASS}, failed ${FAIL}`);
if (FAIL > 0) process.exit(1);
