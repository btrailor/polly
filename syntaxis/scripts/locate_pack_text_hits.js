// Precisely WHERE does the live check hit the pack's own text, and does
// it hit the ENDORSED example or only the PROHIBITION?
//
// This matters because the two have different weights:
//   - a hit inside a PROHIBITION is the pack NAMING what to avoid; a
//     model is not going to copy that shape, so it is a false positive
//     in name only.
//   - a hit inside an ENDORSED EXAMPLE is the real bug, because the
//     model IS being shown that shape to imitate.
//
// MEASURED 2026-11-04: an earlier reading of the audit output said the
// pack's own endorsed example is matched. That needs checking, because
// the two hits printed by the audit looked like they were in the
// example but the CONTEXT WINDOW was 200 chars wide and showed both
// the example and the prohibition.
//
// Usage: node scripts/locate_pack_text_hits.js

const fs = require('fs');
const path = require('path');
const ROOT = '/Users/brettgershon/.openclaw/workspace/projects/syntaxis';
const { SyntaxisRuntime } = require(path.join(ROOT, 'runtime/js/syntaxis-runtime.js'));

const VERBS = 'thought|wondered|knew|realized|hoped|decided|remembered';
const PRON = 'she|he|they';
const LIVE = new RegExp(`\\b(${PRON})\\s+(${VERBS})\\s*,`, 'gi');
const NARROW = new RegExp(`(?<![,]["”]\\s)\\b(${PRON})\\s+(${VERBS})\\s*,`, 'gi');

const injected = new SyntaxisRuntime(path.join(ROOT, 'packs/creative-prose')).load().inject();

// The pack's endorsed example, verbatim from the pack body.
const ENDORSED = '"I can\'t believe he said that," she thought.';
const PROHIBITION_EXAMPLE = 'unquoted "she thought," narration';

console.log('  the pack\'s ENDORSED example, verbatim:\n');
console.log(`    ${ENDORSED}`);
console.log('');
console.log(`    LIVE matches it:   ${LIVE.test(ENDORSED)}`);
LIVE.lastIndex = 0;
console.log(`    NARROW matches it: ${NARROW.test(ENDORSED)}`);
NARROW.lastIndex = 0;
console.log('');

console.log('  the LEGITIMATE VARIANT -- a quoted thought with a tag AND a');
console.log('  trailing clause (also endorsed by the pack):\n');
const VARIANT = '"I can\'t believe he said that," she thought, and turned the page.';
console.log(`    ${VARIANT}`);
console.log('');
LIVE.lastIndex = 0;
console.log(`    LIVE matches it:   ${LIVE.test(VARIANT)}   <- a false positive if true`);
LIVE.lastIndex = 0;
NARROW.lastIndex = 0;
console.log(`    NARROW matches it: ${NARROW.test(VARIANT)}`);
NARROW.lastIndex = 0;
console.log('');

console.log('  where the live check hits the pack\'s own text, precisely:\n');
let m;
let n = 0;
LIVE.lastIndex = 0;
while ((m = LIVE.exec(injected)) !== null) {
  n++;
  // Find the exact position and classify it.
  const at = m.index;
  const before = injected.slice(Math.max(0, at - 120), at);
  const after = injected.slice(at, at + 120);
  const inProhibition = /DO NOT use thought tags/.test(injected.slice(Math.max(0, at - 260), at + 60));
  const inExample = /\*\*Direct thought\*\*/.test(injected.slice(Math.max(0, at - 260), at));
  console.log(`    hit ${n} at char ${at}: "${m[0]}"`);
  console.log(`      ...${before.slice(-90).replace(/\s+/g, ' ')}[[${m[0]}]]${after.slice(0, 70).replace(/\s+/g, ' ')}...`);
  console.log(`      near a DO NOT line: ${inProhibition ? 'YES (naming what to avoid)' : 'no'}`);
  console.log(`      inside the *Direct thought* example: ${inExample ? 'YES (shown to imitate)' : 'no'}`);
  console.log('');
  if (m.index === LIVE.lastIndex) LIVE.lastIndex++;
}
if (!n) console.log('    no hits\n');

console.log('  NARROW\'s hits in the pack\'s own text:\n');
let m2;
let n2 = 0;
NARROW.lastIndex = 0;
while ((m2 = NARROW.exec(injected)) !== null) {
  n2++;
  const at = m2.index;
  const before = injected.slice(Math.max(0, at - 120), at);
  const after = injected.slice(at, at + 120);
  const inProhibition = /DO NOT use thought tags/.test(injected.slice(Math.max(0, at - 260), at + 60));
  const inExample = /\*\*Direct thought\*\*/.test(injected.slice(Math.max(0, at - 260), at));
  console.log(`    hit ${n2} at char ${at}: "${m2[0]}"`);
  console.log(`      ...${before.slice(-90).replace(/\s+/g, ' ')}[[${m2[0]}]]${after.slice(0, 70).replace(/\s+/g, ' ')}...`);
  console.log(`      near a DO NOT line: ${inProhibition ? 'YES (naming what to avoid)' : 'no'}`);
  console.log(`      inside the *Direct thought* example: ${inExample ? 'YES (shown to imitate)' : 'no'}`);
  console.log('');
  if (m2.index === NARROW.lastIndex) NARROW.lastIndex++;
}
if (!n2) console.log('    no hits\n');
