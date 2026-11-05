#!/usr/bin/env node
'use strict';

/**
 * Regression tests for the creative-prose pack's guidance.
 *
 * The 2026-11-03 A/B found a defect that no review of the prose could
 * see: three instructions that, taken together, pointed the model at a
 * mannered dialogue tag. The fix must survive.
 *
 * These tests used to assert mostly on the SOURCE TEXT of the pack
 * pattern bodies. Source-text checks are useful for wiring ("the right
 * sentence is present in the guidance") but they do not prove the model
 * sees it or that the resulting behaviour is correct. So this file adds
 * a behavioural section that exercises the pack own declared checks
 * against the old bad example and the new good example. If the model
 * follows the bad guidance, the checks catch it; if it follows the good
 * guidance, they do not.
 */

const fs = require('fs');
const path = require('path');

let PASS = 0;
let FAIL = 0;
function check(name, condition, detail = '') {
  if (condition) { PASS++; console.log(`  [PASS] ${name}`); }
  else { FAIL++; console.log(`  [FAIL] ${name}${detail ? ' — ' + detail : ''}`); }
}

const PACK = path.join(__dirname, '..', 'packs', 'creative-prose');
const { runCheck } = require('./ab_check_runner');

// Normalised whitespace: the guidance wraps across lines, so a naive
// substring check on the raw body silently misses edits. That is not
// hypothetical -- it is how this file's own verification first reported
// the fix as missing when it was present.
function flat(name) {
  const body = JSON.parse(fs.readFileSync(path.join(PACK, 'patterns', `${name}.json`), 'utf8')).body;
  return body.replace(/\s+/g, ' ');
}

const dialogue = flat('dialogue-craft');
const prose = flat('prose-style');

console.log('=== BEHAVIOUR: the pack own checks reject the old bad guidance ===');
{
  const cfg = JSON.parse(fs.readFileSync(path.join(PACK, 'validation.json'), 'utf8'));

  // The old bad example: "she said angrily" should be caught by the
  // adverb-on-dialogue-tag check.
  const badExample = '"Well," she said angrily, wiping the counter.';
  const badHits = cfg.checks.flatMap((c) => runCheck(c, badExample));
  check('the bad example triggers the adverb check',
    badHits.some((h) => /adverb/i.test(h.rule)),
    JSON.stringify(badHits.map((h) => h.rule)));

  // The new good example: an action beat carrying the weight should NOT
  // be caught.
  const goodExample = 'Her jaw tightened. "Well." She set the cup down too hard.';
  const goodHits = cfg.checks.flatMap((c) => runCheck(c, goodExample));
  check('the good action-beat example triggers no check',
    goodHits.length === 0,
    JSON.stringify(goodHits.map((h) => h.rule)));

  // The mannered verb should still be caught.
  const mannered = '"Stop," she chortled.';
  const manneredHits = cfg.checks.flatMap((c) => runCheck(c, mannered));
  check('a mannered verb is still caught',
    manneredHits.some((h) => /fancy|mannered|attribution/i.test(h.rule)),
    JSON.stringify(manneredHits.map((h) => h.rule)));
}

console.log('');
console.log('=== WIRING ASSERTIONS: the right sentences are present in the guidance ===');
console.log('    (These read source text. They prove the pack contains the');
console.log('     instruction, not that the model obeys it.)');

console.log('');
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
  const rt = new SyntaxisRuntime(PACK).load();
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
    path.join(PACK, 'validation.json'), 'utf8'));
  const rules = cfg.checks.map((c) => c.rule).join(' | ');
  // The adverb rule is covered by ONE pattern check whose verb list is
  // the union of what used to be two checks (a pattern and a max-count).
  // Two checks on one rule double-counted: two adverb tags tripped the
  // pattern twice AND the max-count once, which is 3 violations for one
  // problem in the pack terms.
  check('adverbs are checked',
    /adverb/i.test(rules), rules);
  // The adverb check must match an -ly adverb after a dialogue tag.
  //
  // It used to assert the literal shape \s+\w+ly, which was the shape
  // of the OLD pattern -- the one that matched ANY -ly adverb, and so
  // fired on manner and timing adverbs ("said softly", "said finally")
  // that do not break the rule. Measured 2026-11-04 by the ground-truth
  // harness: 7 firings, 0 correct, 23% pooled precision across the
  // pack's checks.
  //
  // The check now matches an -ly adverb that is NOT on the manner and
  // timing exclusion list. So the assertion has to be about BEHAVIOUR:
  // it catches an emotion adverb, and it does not catch a manner adverb.
  // Asserting the pattern's shape would lock in whichever pattern
  // happens to be current, and would have failed the fix that made the
  // check correct.
  {
    // runCheck is already imported at the top of this file.
    const adverbCheck = cfg.checks.find((c) => /adverb/i.test(c.rule));
    check('the adverb check catches an emotion adverb',
      adverbCheck && (runCheck(adverbCheck, '\"Get out!\" she said angrily.') || []).length > 0,
      adverbCheck ? JSON.stringify(adverbCheck.pattern) : 'no adverb check');
    check('the adverb check does not catch a manner adverb',
      adverbCheck && (runCheck(adverbCheck, '\"Fine,\" she said softly.') || []).length === 0,
      adverbCheck ? JSON.stringify(adverbCheck.pattern) : 'no adverb check');
    // The MANNERED VERB is a different rule, and a different check.
    check('a mannered VERB is still caught, by the fancy-attribution check',
      cfg.checks.some((c) => /fancy|mannered|attribution/i.test(c.rule) &&
        (runCheck(c, '\"Stop,\" she chortled.') || []).length > 0),
      'the fancy-attribution check must cover the mannered verb');
  }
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
