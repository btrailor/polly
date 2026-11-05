#!/usr/bin/env node
'use strict';

/**
 * Test the corrected adverbs check.
 *
 * THE PROBLEM THIS FIXES
 *
 * The ground-truth harness measured the enforced check
 * R-prose-style-adverbs-carry-emotional at 0% precision: it fires on 7
 * corpus blocks and is wrong every time. The plugin ENFORCES these
 * checks at runtime, so each false positive makes the model rewrite
 * good prose.
 *
 * The rule is "DO NOT use adverbs to carry EMOTIONAL weight". The
 * pattern matched any dialogue tag followed by an -ly adverb, so it
 * caught manner ("softly", "politely", "firmly") and timing ("finally")
 * as well as emotion. Every one of the corpus's 7 dialogue-tag adverbs
 * is a manner or a timing.
 *
 * THE FIX
 *
 * Match the emotion-naming adverbs specifically. The list is a
 * JUDGEMENT, and this test exists to hold the judgement honest in both
 * directions:
 *
 *   - it must still CATCH the emotion adverbs the rule names
 *   - it must not catch manner and timing adverbs
 *
 * A test that only checked the second half would pass a pattern broken
 * enough to never fire. That is the "silent no-op" failure, and it is
 * exactly what a corpus with zero true positives for this rule cannot
 * catch: the corpus cannot tell a precise check from a dead one.
 *
 * Run: node scripts/test_adverbs_check.js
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

const PACK = path.join(ROOT, 'packs', 'creative-prose');
const val = JSON.parse(fs.readFileSync(path.join(PACK, 'validation.json'), 'utf8'));

// NO RULE ID IS HARDCODED. Rule ids are derived from a rule's own
// text and change when the text changes, so the id is resolved here by
// a fragment of the rule text -- and a fragment that matches two rules
// is a loud failure rather than a guess.
const ADVERB_FRAGMENT = 'DO NOT use adverbs to carry emotional weight';
const checkDef = val.checks.find((c) => (c.rule || '').includes(ADVERB_FRAGMENT));
if (!checkDef) {
  console.error(`  ERROR: no check for the rule "${ADVERB_FRAGMENT}"`);
  process.exit(1);
}
const re = new RegExp(checkDef.pattern, 'gi');

console.log('=== the check must CATCH emotion adverbs ===\n');

// The rule's own example first.
const RULE_EXAMPLE = '"Stop it!" she said angrily, her hands trembling.';
check('it catches the rule\'s own example', re.test(RULE_EXAMPLE),
  'the pattern does not match "she said angrily"');

const EMOTIONS = [
  '"Get out!" he shouted angrily.',
  '"I\'m sorry," she said sadly, not looking up.',
  '"Are you okay?" he asked nervously.',
  '"We did it!" she cried happily.',
  '"I know," he said quietly, but his voice broke.',   // "quietly" is MANNER -- see below
];
for (const s of EMOTIONS) {
  re.lastIndex = 0;
  const caught = re.test(s);
  // "quietly" names a manner (volume), not an emotion, so the corrected
  // pattern should NOT catch it. It is listed here to make that
  // explicit rather than to assert it is caught.
  if (s.includes('quietly')) {
    check('it does not catch "said quietly" -- that is a manner, not an emotion', !caught);
  } else {
    check(`it catches: "${s.slice(0, 46)}..."`, caught);
  }
}

console.log('\n=== the check must NOT catch manner or timing adverbs ===\n');

// These are the corpus's actual false positives. Each one is prose that
// does NOT break the rule, and each one was a real false positive in
// the measured corpus.
const MANNERS = [
  '"Happy birthday," he said softly, his voice tinged with nervousness.',
  '"I\'m sorry," he said softly, but there was an edge to it that made her bristle.',
  '"Next time, just remember," she said softly, "we\'re not alone here."',
  '"Fine," she said finally, her voice flat.',
  '"Excuse me," she said politely.',
  '"I care about you a lot, Emma," he said firmly.',
  '"I\'m not playing games," he said softly.',
  // "nervousness" is a noun, not an adverb.
  '"I\'m not playing games," he said softly, his face a mask of nervousness.',
];
for (const s of MANNERS) {
  re.lastIndex = 0;
  check(`it does not catch: "${s.slice(0, 50)}..."`, !re.test(s));
}

console.log('\n=== the pattern is not a silent no-op ===\n');

// A pattern that fires on nothing is broken in the other direction.
// This is the check the CORPUS cannot make, because the corpus has no
// true positive for this rule -- the reading pass found no block where
// an emotion adverb broke it.
re.lastIndex = 0;
const POSITIVE_CORPUS = [
  'He turned and shouted angrily at the door.',
  'She whispered sadly, "it doesn\'t matter."',
  'He said nervously, "I think someone\'s following us."',
];
const hits = POSITIVE_CORPUS.filter((s) => { re.lastIndex = 0; return re.test(s); });
check('it fires on prose that does break the rule', hits.length === POSITIVE_CORPUS.length,
  `${hits.length}/${POSITIVE_CORPUS.length} matched -- the pattern may be too narrow`);

console.log('\n=== the measured corpus result ===\n');

const gtPath = path.join(PACK, 'ground-truth.json');
if (fs.existsSync(gtPath)) {
  const gt = JSON.parse(fs.readFileSync(gtPath, 'utf8'));
  const prose = gt.blocks.filter((b) => b.length >= 500);
  let fired = 0;
  for (const b of prose) { re.lastIndex = 0; if (re.test(b)) fired++; }
  check('it no longer fires on the corpus false positives', fired === 0,
    `it still fires on ${fired} corpus block(s)`);
} else {
  console.log('  (no ground truth — skipped)');
}

console.log(`\n  passed ${PASS}, failed ${FAIL}`);
if (FAIL > 0) process.exit(1);
