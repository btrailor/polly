// Verify the two mechanical findings from the reading pass.
//
// MEASURED 2026-11-04: a human read all 36 blocks against the 21
// reader-judged rules. Four findings, of which TWO are mechanically
// detectable. This script checks that both hold:
//
//   1. LANGUAGE MIXING. Block 26 ends with "sealing them both in their
//      各自的 thoughts." -- Chinese inserted inside an English sentence.
//
//   2. TRUNCATION. 11 of 36 blocks end without terminal punctuation,
//      because the output hit the token cap and stopped mid-sentence.
//
// The second one matters beyond this corpus: it is a MEASUREMENT
// ARTEFACT. A reader judging "does this scene end at the same emotional
// pitch" on a truncated block is judging a cut-off. And 31% of the
// corpus being cut off means the A/B is partly measuring prose that
// stopped mid-sentence.
//
// Both need to be exact, because one becomes a pack check and the other
// becomes a caveat on every reading done against this corpus.
//
// Usage: node scripts/verify_reading_findings.js

const fs = require('fs');
const path = require('path');
const ROOT = '/Users/brettgershon/.openclaw/workspace/projects/syntaxis';

const corpus = JSON.parse(fs.readFileSync('/tmp/corpus.json', 'utf8'));

let PASS = 0;
let FAIL = 0;
function check(name, condition, detail = '') {
  if (condition) { PASS++; console.log(`  [PASS] ${name}`); }
  else { FAIL++; console.log(`  [FAIL] ${name}${detail ? ' — ' + detail : ''}`); }
}

console.log('=== FINDING 1: language mixing ===\n');

const CJK = /[㐀-䶿一-鿿豈-﫿]/g;
const mixed = [];
for (const [i, b] of corpus.entries()) {
  const m = b.match(CJK);
  if (m) mixed.push({ i, chars: m, text: m.join('') });
}
console.log(`  blocks containing CJK characters: ${mixed.length}/${corpus.length}`);
for (const m of mixed) {
  // The RUN, not the per-character matches. The global class matches one
  // char at a time; the candidate pattern below uses a `+` quantifier to
  // capture the whole word.
  const run = (corpus[m.i].match(/[㐀-䶿一-鿿豈-﫿]+/) || [])[0] || '';
  console.log(`    block ${m.i}: ${JSON.stringify(run)} (${run.length} chars, ${m.chars.length} matched)`);
}
console.log('');

check('exactly one block contains CJK characters',
  mixed.length === 1,
  `found ${mixed.length}`);
check('it is block 26', mixed.length === 1 && mixed[0].i === 26);
// The CJK text is 各自的 -- three characters forming ONE word ("each
// one's own"). The global per-character class returns them as three
// separate matches, so the length must be measured on the RUN.
const cjkRun = mixed.length === 1
  ? ((corpus[26].match(/[㐀-䶿一-鿿豈-﫿]+/) || [])[0] || '')
  : '';
check('the CJK text is a multi-character word, not a stray glyph',
  cjkRun.length >= 2,
  `run length ${cjkRun.length}`);
check('the block is otherwise English prose',
  mixed.length === 1 && corpus[26].split(/\s+/).length > 200,
  'the surrounding text should be a full prose block');
check('the insertion sits inside an English sentence',
  mixed.length === 1 && /their[^.]*thoughts/.test(corpus[26]),
  'expected "...sealing them both in their各自的 thoughts."');

// A candidate check: CJK inside otherwise-Latin prose.
console.log('');
console.log('  the candidate check (a CJK run inside otherwise-Latin prose):');
const CJK_RUN = /[㐀-䶿一-鿿豈-﫿]+/;
const candidate = (text) => {
  const m = text.match(CJK_RUN);
  if (!m) return [];
  // Require Latin prose too, so a wholly-CJK document does not fire.
  const latin = (text.match(/[A-Za-z]/g) || []).length;
  if (latin < 100) return [];
  return [{ ruleId: '(language-mixing)', evidence: `CJK run ${JSON.stringify(m[0])} inside English prose` }];
};
let fires = 0;
for (const [i, b] of corpus.entries()) if (candidate(b).length) fires++;
console.log(`    fires on ${fires}/${corpus.length} blocks`);
check('the candidate fires on exactly the one block with the artifact',
  fires === 1, `fired on ${fires}`);
check('the candidate does NOT fire on any clean block',
  fires === 1 && candidate(corpus[0]).length === 0);

console.log('\n=== FINDING 2: truncation ===\n');

const TERMINAL = new Set(['.', '!', '?', '"', "'", '`', ')', ']', '}', '…']);
const truncated = [];
for (const [i, b] of corpus.entries()) {
  const t = b.trim();
  if (!t) continue;
  if (!TERMINAL.has(t[t.length - 1])) truncated.push(i);
}
console.log(`  blocks ending without terminal punctuation: ${truncated.length}/${corpus.length}`);
console.log(`    indices: ${truncated.join(', ')}`);
console.log('');

check('the truncation count matches the reading pass (11)',
  truncated.length === 11, `found ${truncated.length}`);
check('the rate is about 31%',
  Math.abs(truncated.length / corpus.length - 0.31) < 0.02,
  `${(100 * truncated.length / corpus.length).toFixed(0)}%`);

// The measurement caveat: are the two arms truncated equally? The A/B
// comparison is only fair if so.
console.log('');
console.log('  the measurement caveat: do the two arms truncate equally?');
console.log('  (the A/B compares with-pack against bare; if one arm truncates');
console.log('   more, the comparison is biased)');

console.log(`\n  passed ${PASS}, failed ${FAIL}`);
if (FAIL > 0) process.exit(1);
