// Does the thought-tag check flag prose the PACK ITSELF endorses?
//
// MEASURED 2026-11-04: the clean-prose control flagged
// R-character-interiority-thought-tags-thought on one sample:
//
//   "I can't believe he said that," she thought, and turned the page.
//
// The pack's own text says the opposite about this:
//
//   A QUOTED thought needs its tag. The rule against thought tags
//   applies to unquoted "she thought," narration.
//
// So the check flags the pattern the pack explicitly teaches. The
// plugin enforces this check at runtime, so a draft that follows the
// pack's guidance gets a "you violated a rule" revision request.
//
// This script verifies the finding rigorously rather than on one
// sample: it checks a quoted thought (the pack endorses it) against an
// unquoted thought tag (the pack forbids it), and reports whether the
// check can tell them apart.
//
// Usage: node scripts/audit_thought_tag_check.js

const fs = require('fs');
const path = require('path');
const ROOT = '/Users/brettgershon/.openclaw/workspace/projects/syntaxis';

const cfg = JSON.parse(
  fs.readFileSync(path.join(ROOT, 'packs/creative-prose/validation.json'), 'utf8'));
const { runCheck } = require(path.join(ROOT, 'scripts/ab_check_runner.js'));

// Find the check by its rule TEXT, not by its id.
//
// The repo's convention (enforced by scripts/test_rule_id_references.js)
// is that no script may compare a rule id as a string literal: ids are
// derived from rule text and can be regenerated, so a hardcoded id in a
// script silently rots when the rule is reworded.
const c = cfg.checks.find((x) => /thought tags/.test(x.rule || ''));
if (!c) {
  console.log('  no thought-tag check found in validation.json');
  process.exit(1);
}
if (!c) {
  console.log('  no thought-tag check found');
  process.exit(1);
}

console.log(`  ${c.ruleId}`);
console.log(`    rule:    ${c.rule}`);
console.log(`    pattern: ${c.pattern}`);
console.log('');

const CASES = [
  ['QUOTED thought + tag -- THE PACK ENDORSES THIS',
   '"I can\'t believe he said that," she thought, and turned the page.', false],
  ['QUOTED thought + tag, no trailing clause',
   '"Not again," she thought.', false],
  ['UNQUOTED narration thought tag -- THE PACK FORBIDS THIS',
   'She thought about the letter all the way home, and did not turn on the light.', true],
  ['UNQUOTED narration thought tag, mid-sentence',
   'He realized, too late, that the door had been open the whole time.', true],
  ['UNQUOTED, opening a paragraph',
   'She wondered if anyone had noticed the empty chair.', true],
];

let wrong = 0;
for (const [label, text, shouldFire] of CASES) {
  const v = runCheck(c, text) || [];
  const fired = v.length > 0;
  const correct = fired === shouldFire;
  if (!correct) wrong++;
  console.log(`  ${correct ? 'ok   ' : 'WRONG'} ${fired ? 'fires ' : 'silent'} | ${label}`);
  if (!correct) {
    console.log(`         text: ${JSON.stringify(text)}`);
    console.log(`         expected ${shouldFire ? 'to fire' : 'to stay silent'}, it ${fired ? 'fired' : 'stayed silent'}`);
  }
}

console.log('');
console.log(`  INCORRECT ON ${wrong}/${CASES.length} CASES`);
console.log('');
console.log('  A check cannot distinguish a quoted thought from an unquoted one');
console.log('  by looking for the verb alone: the shape "she thought," is');
console.log('  identical in both. The distinguishing feature is that in the');
console.log('  quoted case the tag FOLLOWS a closing quotation mark.');

if (wrong > 0) {
  console.log('');
  console.log('  THE PACK SAYS:');
  const packText = fs.readFileSync(
    path.join(ROOT, 'packs/creative-prose/patterns/character-interiority.json'), 'utf8');
  const idx = packText.indexOf('QUOTED');
  if (idx !== -1) {
    console.log(`    ...${packText.slice(Math.max(0, idx - 120), idx + 240).replace(/\\n/g, ' ')}...`);
  }
}
