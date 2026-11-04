// A labelled set for the thought-tag rule, and candidate patterns to fix it.
//
// MEASURED 2026-11-04: the live check
// R-character-interiority-thought-tags-thought is INVERTED relative to
// the rule it claims to enforce. Wrong on 4 of 6 cases.
//
// THE RULE, from the pack's own text (character-interiority.json):
//
//   **Direct thought**: "I can't believe he said that," she thought.
//   (A QUOTED thought needs its tag. The rule against thought tags
//   applies to unquoted "she thought," narration -- the narrator
//   reporting a thought in their own voice -- not to a deliberately
//   quoted thought.)
//
// So:
//   QUOTED thought + tag   -> ALLOWED, the tag is required
//   UNQUOTED narration tag  -> FORBIDDEN
//
// The live pattern requires a COMMA after the verb:
//
//   \b(she|he|they)\s+(thought|wondered|knew|realized|hoped|decided|remembered)\s*,
//
// The comma correlates with the ALLOWED case, because in the quoted
// form the tag follows a closing quotation mark and the sentence
// continues ("..., she thought, and turned the page."). The forbidden
// unquoted form usually has NO comma ("She thought about the letter").
// So the pattern fires on the allowed case and misses the forbidden one.
//
// This script holds the labelled cases and evaluates candidate
// patterns against them, so the fix is chosen by measurement rather
// than by intuition.
//
// Usage: node scripts/test_thought_tag_rule.js

const fs = require('fs');
const path = require('path');
const ROOT = '/Users/brettgershon/.openclaw/workspace/projects/syntaxis';

let PASS = 0;
let FAIL = 0;
function check(name, condition, detail = '') {
  if (condition) { PASS++; console.log(`  [PASS] ${name}`); }
  else { FAIL++; console.log(`  [FAIL] ${name}${detail ? ' — ' + detail : ''}`); }
}

// [label, text, shouldFire]
const CASES = [
  // --- QUOTED thoughts: the pack says the tag is REQUIRED ---
  ['quoted, tag + comma', '"I can\'t believe he said that," she thought, and turned the page.', false],
  ['quoted, tag + comma (2)', '"Not again," she thought, and did not move.', false],
  ['quoted, tag, sentence end', '"Not again," she thought.', false],
  ['quoted, tag, he', '"This cannot be right," he thought, and put the letter down.', false],
  ['quoted, tag, they', '"They are lying," they thought, and looked away.', false],
  ['quoted, tag, mid-paragraph', 'She set the cup down. "It is over," she thought, and did not look up.', false],
  ['quoted, curly quotes', '“I can’t believe he said that,” she thought, and turned the page.', false],

  // --- UNQUOTED narration: the pack FORBIDS these ---
  ['narration, no comma', 'She thought about the letter all the way home.', true],
  ['narration, opening a paragraph', 'She wondered if anyone had noticed the empty chair.', true],
  ['narration, mid-sentence, comma', 'He realized, too late, that the door had been open the whole time.', true],
  ['narration, clause after', 'He knew the answer before she finished the question.', true],
  ['narration, "she realized" + clause', 'She realized that the letter had never been meant for her.', true],
  ['narration, "they decided" + clause', 'They decided to leave before anyone could answer.', true],
  ['narration, "he hoped" + clause', 'He hoped she would not ask again.', true],
  ['narration, "she remembered" + clause', 'She remembered the sound of the gate closing.', true],
  ['narration, continued after a quote but separate', '"Go," she said. She thought about it all night.', true],

  // --- CONTROLS: no thought tag at all ---
  ['no tag', 'She opened the letter and read it twice.', false],
  ['no tag, dialogue', '"Sit down," he said. "We have a while."', false],
  ['no tag, sensory', 'Cold water. Wet rope. The taste of salt.', false],
  ['no tag, thought without a pronoun', 'Thought of the garden, the gate, the long drive home.', false],
  ['no tag, verb not in the list', 'She smiled, and the room quieted.', false],
];

// ---------------------------------------------------------------------------
// Candidate patterns
// ---------------------------------------------------------------------------

const VERBS = 'thought|wondered|knew|realized|hoped|decided|remembered';
const PRON = 'she|he|they';

const CANDIDATES = {
  'live (requires a trailing comma)':
    `\\b(${PRON})\\s+(${VERBS})\\s*,`,

  // The key idea: in the quoted form the tag follows a closing quotation
  // mark (optionally with a comma before it). In the unquoted form it
  // follows ordinary text. So EXCLUDE a tag preceded by quote-ish
  // punctuation, and do NOT require a trailing comma.
  'excludes a preceding closing quote':
    `(?<![,]["”]\\s)\\b(${PRON})\\s+(${VERBS})\\b`,

  // Same idea, expressed without variable-length lookbehind.
  'quote-aware, alternation':
    `(?:^|[^"”])\\b(${PRON})\\s+(${VERBS})\\b`,

  // Narration only: the tag must not be inside or right after a quote.
  'narration-tag, no leading quote':
    `(?<![”"])\\b(${PRON})\\s+(${VERBS})\\b`,
};

function evaluate(pattern) {
  const re = new RegExp(pattern, 'gi');
  const results = [];
  for (const [label, text, shouldFire] of CASES) {
    re.lastIndex = 0;
    const fired = re.test(text);
    results.push({ label, text, shouldFire, fired, ok: fired === shouldFire });
  }
  return results;
}

console.log('=== the live pattern, for reference ===');
const live = evaluate(CANDIDATES['live (requires a trailing comma)']);
const liveWrong = live.filter((r) => !r.ok);
console.log(`  wrong on ${liveWrong.length}/${CASES.length}`);
for (const r of liveWrong) {
  console.log(`    ${r.fired ? 'fires ' : 'silent'} | expected ${r.shouldFire ? 'fire ' : 'silent'} | ${r.label}`);
}

console.log('\n=== candidate patterns ===');
let best = null;
for (const [name, pattern] of Object.entries(CANDIDATES)) {
  let re;
  try { re = new RegExp(pattern, 'gi'); } catch (e) {
    console.log(`  ${name}: INVALID - ${e.message}`);
    continue;
  }
  const results = evaluate(pattern);
  const wrongRows = results.filter((r) => !r.ok);
  const wrongCount = wrongRows.length;
  const fp = results.filter((r) => r.fired && !r.shouldFire).length;
  const fn = results.filter((r) => !r.fired && r.shouldFire).length;
  console.log(`  ${name}`);
  console.log(`     wrong ${wrongCount}/${CASES.length}  (false pos ${fp}, false neg ${fn})`);
  for (const r of wrongRows) {
    console.log(`       ${r.fired ? 'fires ' : 'silent'} | expected ${r.shouldFire ? 'fire ' : 'silent'} | ${r.label}`);
    console.log(`         ${JSON.stringify(r.text.slice(0, 78))}`);
  }
  // BUG FIXED 2026-11-04: the comparison was `wrong.length < best.wrong.length`,
  // where `best.wrong` was stored as a NUMBER -- so `best.wrong.length` was
  // undefined and the comparison was always false. The "best" candidate was
  // therefore always the FIRST one evaluated, regardless of its score. The
  // correct candidate scored 0/21 and was never selected.
  if (!best || wrongCount < best.wrongCount) {
    best = { name, pattern, wrongCount };
  }
}

console.log('');
if (best) {
  console.log(`  BEST: ${best.name} (${best.wrongCount} wrong)`);
  console.log(`    ${best.pattern}`);
  check('a candidate pattern gets every labelled case right',
    best.wrongCount === 0,
    `best candidate still wrong on ${best.wrongCount}`);
  check('the best candidate is NOT the live pattern',
    best.name !== 'live (requires a trailing comma)',
    'the live pattern was reported as best, which means the comparison is broken again');
} else {
  check('a candidate pattern gets every labelled case right', false, 'no valid candidate');
}

console.log(`\n  passed ${PASS}, failed ${FAIL}`);
if (FAIL > 0) process.exit(1);
