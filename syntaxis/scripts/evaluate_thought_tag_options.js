// Evaluate the NARROW fix: exclude the quoted case, keep the scope.
//
// MEASURED 2026-11-04. Two separate findings about
// R-character-interiority-thought-tags-thought, and they pull in
// opposite directions.
//
// FINDING 1 (unambiguous, must be fixed). The check fires on the case
// the pack EXPLICITLY endorses:
//
//   "I can't believe he said that," she thought, and turned the page.
//
// The pack's own text: "A QUOTED thought needs its tag. The rule
// against thought tags applies to unquoted 'she thought,' narration --
// not to a deliberately quoted thought."
//
// FINDING 2 (a scope question, not a clear bug). The check misses the
// unquoted narration the rule forbids:
//
//   She thought about the letter all the way home.
//
// because the pattern requires a trailing comma, and that form has a
// clause instead.
//
// FIXING FINDING 2 BY WIDENING THE PATTERN COSTS PRECISION. The wider
// candidate fires on 9 of 36 real corpus blocks, including:
//
//   "the figure she knew would be here"      <- not a thought tag
//   "she remembered--its hands frozen"        <- appositive, not a tag
//
// so it flags constructions the rule does not forbid. Because the
// PLUGIN ENFORCES THIS AT RUNTIME, every one of those is a needless
// rewrite of good prose.
//
// So the narrow fix is right for Finding 1 and deliberately does not
// attempt Finding 2. Finding 2 needs a decision about how far the rule
// reaches, which is a craft question, not a regex question -- and the
// cost of guessing wrong is paid on every good draft.
//
// This script measures both options against all three available
// surfaces: the labelled cases, the real corpus, and the pack's own
// text.
//
// Usage: node scripts/evaluate_thought_tag_options.js

const fs = require('fs');
const path = require('path');
const ROOT = '/Users/brettgershon/.openclaw/workspace/projects/syntaxis';

const corpus = JSON.parse(fs.readFileSync('/tmp/corpus.json', 'utf8'));
const cfg = JSON.parse(
  fs.readFileSync(path.join(ROOT, 'packs/creative-prose/validation.json'), 'utf8'));
const { runCheck } = require(path.join(ROOT, 'scripts/ab_check_runner.js'));
const { SyntaxisRuntime } = require(path.join(ROOT, 'runtime/js/syntaxis-runtime.js'));

const VERBS = 'thought|wondered|knew|realized|hoped|decided|remembered';
const PRON = 'she|he|they';

const OPTIONS = {
  'LIVE (trailing comma)': `\\b(${PRON})\\s+(${VERBS})\\s*,`,
  'NARROW (exclude quoted, keep comma)': `(?<![,]["”]\\s)\\b(${PRON})\\s+(${VERBS})\\s*,`,
  'WIDE (exclude quoted, no comma)': `(?<![,]["”]\\s)\\b(${PRON})\\s+(${VERBS})\\b`,
};

// The pack's endorsed cases: the check MUST stay silent on these.
const MUST_BE_SILENT = [
  ['quoted thought + tag + comma', '"I can\'t believe he said that," she thought, and turned the page.'],
  ['quoted thought + tag + comma (2)', '"Not again," she thought, and did not move.'],
  ['quoted thought + tag, end', '"Not again," she thought.'],
  ['quoted thought + tag, he', '"This cannot be right," he thought, and put the letter down.'],
  ['quoted thought + tag, they', '"They are lying," they thought, and looked away.'],
  ['quoted thought + tag, mid-paragraph', 'She set the cup down. "It is over," she thought, and did not look up.'],
  ['curly quotes', '“I can’t believe he said that,” she thought, and turned the page.'],
];

// The forbidden unquoted narration the rule names.
const SHOULD_FIRE = [
  ['narration, no comma', 'She thought about the letter all the way home.'],
  ['narration, opening a paragraph', 'She wondered if anyone had noticed the empty chair.'],
  ['narration, that-clause', 'She realized that the letter had never been meant for her.'],
  ['narration, if-clause', 'She wondered if anyone had noticed the empty chair.'],
  ['narration, they decided', 'They decided to leave before anyone could answer.'],
  ['narration, he hoped', 'He hoped she would not ask again.'],
  ['narration, she remembered', 'She remembered the sound of the gate closing.'],
  ['narration, he knew', 'He knew the answer before she finished the question.'],
];

const injected = new SyntaxisRuntime(path.join(ROOT, 'packs/creative-prose')).load().inject();

console.log('  three surfaces, three questions\n');
console.log('  1. SILENT on the pack\'s endorsed quoted thoughts?');
console.log('  2. FIRES on the forbidden unquoted narration?');
console.log('  3. How many real corpus blocks does it flag?\n');

for (const [name, pattern] of Object.entries(OPTIONS)) {
  const re = new RegExp(pattern, 'gi');

  let falsePos = 0;
  for (const [, text] of MUST_BE_SILENT) {
    re.lastIndex = 0;
    if (re.test(text)) falsePos++;
  }

  let truePos = 0;
  for (const [, text] of SHOULD_FIRE) {
    re.lastIndex = 0;
    if (re.test(text)) truePos++;
  }

  let blocks = 0;
  const hits = [];
  for (let i = 0; i < corpus.length; i++) {
    re.lastIndex = 0;
    const m = re.exec(corpus[i]);
    if (m) { blocks++; hits.push({ i, span: m[0] }); }
  }

  // The pack's own text: a hit there means the check flags the pack's
  // own example, which is a false positive by definition.
  re.lastIndex = 0;
  const packHit = re.exec(injected);

  console.log(`  ${name}`);
  console.log(`     ${pattern}`);
  console.log(`     false positives on endorsed quoted thoughts: ${falsePos}/${MUST_BE_SILENT.length}`);
  console.log(`     true positives on forbidden narration:      ${truePos}/${SHOULD_FIRE.length}`);
  console.log(`     real corpus blocks flagged:                  ${blocks}/${corpus.length}`);
  console.log(`     hits the pack's OWN text:                    ${packHit ? 'YES (false positive)' : 'no'}`);
  console.log('');
}

console.log('  READING THE TABLE:');
console.log('');
console.log('  LIVE  — silent on 0 of the endorsed cases (so it flags the pack\'s');
console.log('          own example), fires on 0 of the forbidden ones, and flags');
console.log('          0 real blocks. It is effectively DEAD and wrong when it');
console.log('          does fire.');
console.log('');
console.log('  NARROW — fixes the inverted case, keeps the scope, and stays');
console.log('          silent on real output. Correct, but it catches nothing.');
console.log('');
console.log('  WIDE  — fixes the inverted case and catches the forbidden form,');
console.log('          but flags 9 of 36 real blocks, some of which are NOT');
console.log('          thought tags ("the figure she knew would be here").');
console.log('');
console.log('  The choice between NARROW and WIDE is a question about how far');
console.log('  the rule reaches, and it costs precision. That is a decision to');
console.log('  make on the evidence, not one to make by regex.');
