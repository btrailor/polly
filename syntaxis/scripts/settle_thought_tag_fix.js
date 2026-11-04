// Two things to settle before choosing the fix.
//
// 1. Does the NARROW pattern catch the genuine violation that HAS a
//    comma? "He realized, too late, that the door had been open." --
//    that is unquoted narration (the pack forbids it) and it has a
//    comma after the verb. If NARROW catches that, it is not dead.
//
// 2. Where exactly does the NARROW pattern hit the PACK'S OWN text? If
//    it is inside the PROHIBITION ("the rule against thought tags
//    applies to unquoted 'she thought,' narration"), that is a false
//    positive in name only -- the pack is NAMING what to avoid. If it
//    is inside the ENDORSED EXAMPLE, it is the real bug.
//
// Usage: node scripts/settle_thought_tag_fix.js

const fs = require('fs');
const path = require('path');
const ROOT = '/Users/brettgershon/.openclaw/workspace/projects/syntaxis';
const { SyntaxisRuntime } = require(path.join(ROOT, 'runtime/js/syntaxis-runtime.js'));

const VERBS = 'thought|wondered|knew|realized|hoped|decided|remembered';
const PRON = 'she|he|they';
const NARROW = `(?<![,]["”]\\s)\\b(${PRON})\\s+(${VERBS})\\s*,`;

// --- 1. the genuine violation with a comma ---
console.log('  1. does NARROW catch the forbidden form that has a comma?\n');
const WITH_COMMA = [
  ['unquoted narration, comma after verb', 'He realized, too late, that the door had been open the whole time.', true],
  ['unquoted narration, comma, she', 'She knew, with a certainty that surprised her, that he had never lied.', true],
  ['unquoted narration, comma, they', 'They decided, without speaking, to leave before anyone could answer.', true],
  ['quoted thought, comma', '"I can\'t believe he said that," she thought, and turned the page.', false],
  ['quoted thought, comma (2)', '"Not again," she thought, and did not move.', false],
  ['quoted thought, comma, he', '"This cannot be right," he thought, and put the letter down.', false],
  ['quoted thought, comma, they', '"They are lying," they thought, and looked away.', false],
  ['quoted thought, comma, mid-paragraph', 'She set the cup down. "It is over," she thought, and did not look up.', false],
  ['curly quotes', '“I can’t believe he said that,” she thought, and turned the page.', false],
];

let correct = 0;
for (const [label, text, shouldFire] of WITH_COMMA) {
  const re = new RegExp(NARROW, 'gi');
  const fired = re.test(text);
  const ok = fired === shouldFire;
  if (ok) correct++;
  console.log(`     ${ok ? 'ok   ' : 'WRONG'} ${fired ? 'fires ' : 'silent'} | ${label}`);
}
console.log(`\n     correct on ${correct}/${WITH_COMMA.length}\n`);

// --- 2. where does it hit the pack's own text? ---
console.log('  2. where does NARROW hit the pack\'s own text?\n');
const injected = new SyntaxisRuntime(path.join(ROOT, 'packs/creative-prose')).load().inject();
const re = new RegExp(NARROW, 'gi');
let m;
let n = 0;
while ((m = re.exec(injected)) !== null) {
  n++;
  const start = Math.max(0, m.index - 200);
  const ctx = injected.slice(start, m.index + m[0].length + 120).replace(/\s+/g, ' ');
  console.log(`     hit ${n}: "${m[0]}"`);
  console.log(`       ...${ctx}...`);
  console.log('');
  if (m.index === re.lastIndex) re.lastIndex++;
}
if (!n) console.log('     no hits\n');

console.log('  READING IT:');
console.log('  A hit inside a PROHIBITION ("the rule against thought tags applies');
console.log('  to unquoted \'she thought,\' narration") is the pack NAMING what to');
console.log('  avoid. A model is not going to copy that shape. So it is a false');
console.log('  positive in name only.');
console.log('  A hit inside an ENDORSED EXAMPLE is the real bug, because the model');
console.log('  IS being shown that shape to imitate.');
