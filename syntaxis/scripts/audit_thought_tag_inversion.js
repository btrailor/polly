// The thought-tag check fires on the case the pack ALLOWS and misses the
// case the pack FORBIDS.
//
// MEASURED 2026-11-04. The pack's own text says:
//
//   **Direct thought**: "I can't believe he said that," she thought.
//   (A QUOTED thought needs its tag. The rule against thought tags
//   applies to unquoted "she thought," narration -- the narrator
//   reporting a thought in their own voice -- not to a deliberately
//   quoted thought.)
//
// The check's pattern is:
//
//   \b(she|he|they)\s+(thought|wondered|knew|realized|hoped|decided|remembered)\s*,
//
// The trailing comma is what makes the difference, and it makes the
// check behave in the OPPOSITE way to the rule:
//
//   ALLOWED by the pack, and FLAGGED:
//     "I can't believe he said that," she thought, and turned the page.
//
//   FORBIDDEN by the pack, and NOT FLAGGED:
//     She thought about the letter all the way home.
//     She wondered if anyone had noticed the empty chair.
//
// The first is a quoted thought -- the pack says it NEEDS the tag. The
// second is the narrator reporting a thought in their own voice, which
// is exactly what the rule forbids -- but with no comma after the verb,
// so the pattern does not match.
//
// WHY THE COMMA MATTERS: in the quoted form, the tag follows a closing
// quotation mark and the sentence continues, so there is a comma. In
// the unquoted narration form, the verb is followed by a clause, not a
// comma. So "thought," correlates with the ALLOWED case and the
// forbidden case has no comma at all.
//
// WHY IT MATTERS: the plugin ENFORCES this check at runtime. A draft
// that follows the pack's guidance on quoted thoughts gets told it
// broke a rule, and is asked to rewrite. A draft that breaks the
// actual rule is not flagged.
//
// Usage: node scripts/audit_thought_tag_inversion.js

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
console.log(`  ${c.ruleId}`);
console.log(`    pattern: ${c.pattern}`);
console.log('');

const CASES = [
  // [label, text, shouldFire, why]
  ['quoted thought, tag + comma',
   '"I can\'t believe he said that," she thought, and turned the page.',
   false, 'the pack says a QUOTED thought NEEDS its tag'],
  ['quoted thought, tag + comma (second)',
   '"Not again," she thought, and did not move.',
   false, 'same shape'],
  ['quoted thought, tag, end of sentence',
   '"Not again," she thought.',
   false, 'the pack says a QUOTED thought NEEDS its tag'],
  ['unquoted narration thought tag',
   'She thought about the letter all the way home, and did not turn on the light.',
   true, 'the pack FORBIDS the narrator reporting a thought in their own voice'],
  ['unquoted narration, opening a paragraph',
   'She wondered if anyone had noticed the empty chair.',
   true, 'the pack FORBIDS this'],
  ['unquoted narration, mid-sentence',
   'He realized, too late, that the door had been open the whole time.',
   true, 'the pack FORBIDS this'],
];

let wrong = 0;
let falsePos = 0;
let falseNeg = 0;

for (const [label, text, shouldFire, why] of CASES) {
  const v = runCheck(c, text) || [];
  const fired = v.length > 0;
  const correct = fired === shouldFire;
  if (!correct) {
    wrong++;
    if (fired) falsePos++; else falseNeg++;
  }
  console.log(`  ${correct ? 'ok   ' : 'INVERTED'} ${fired ? 'fires ' : 'silent'} | ${label}`);
  console.log(`           ${why}`);
}

console.log('');
console.log(`  wrong on ${wrong}/${CASES.length}  (${falsePos} false positives, ${falseNeg} false negatives)`);
console.log('');
if (falseNeg > 0) {
  console.log('  THE SERIOUS DIRECTION: the check MISSES the violation it exists');
  console.log('  to catch. The plugin enforces it at runtime, so a specialist');
  console.log('  that writes "She thought about the letter" -- exactly what the');
  console.log('  pack forbids -- is never told to fix it.');
}
if (falsePos > 0) {
  console.log('  AND it FLAGS the case the pack teaches, so a correct draft');
  console.log('  gets a needless revision request.');
}

console.log('');
console.log('  THE SHAPE OF THE FIX: the pattern must not require the comma to');
console.log('  follow the verb. It should require the ABSENCE of a preceding');
console.log('  closing quotation mark, which is what marks the quoted case.');
console.log('  Something like: a thought verb that is NOT preceded by " or \\u201d.');

process.exit(wrong > 0 ? 1 : 0);
