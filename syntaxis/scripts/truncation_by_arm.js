// Does the TRUNCATION rate differ between the A/B arms?
//
// MEASURED 2026-11-04: the reading pass found that 11 of 36 corpus
// blocks end mid-sentence, because the output hit the token cap and
// stopped. That is 31% of the corpus.
//
// WHY THIS COULD BIAS THE A/B: the arms are compared on violations per
// 100 sentences. If the with-pack arm truncates more (it writes more
// prose per prompt, so it hits the cap more often), then it has FEWER
// COMPLETE SENTENCES for the same number of violations, and its rate
// would be inflated -- making the pack look WORSE than it is.
//
// This measures the truncation rate per arm, per prompt, so the
// question is answered rather than assumed.
//
// Usage: node scripts/truncation_by_arm.js [oldReport.md] [newReport.md]

const fs = require('fs');
const path = require('path');
const ROOT = '/Users/brettgershon/.openclaw/workspace/projects/syntaxis';

const TERMINAL = new Set(['.', '!', '?', '"', "'", '`', ')', ']', '}', '…']);

function extract(f) {
  const text = fs.readFileSync(f, 'utf8');
  const out = [];
  for (const sec of text.split(/^## Prompt /m).slice(1)) {
    const a = sec.search(/### Run A \(with pack\)/);
    const b = sec.search(/### Run B \(bare\)/);
    const grab = (s, e) => {
      if (s === -1) return '';
      const body = sec.slice(s, e === -1 ? sec.length : e);
      const m = /```(?:text)?\r?\n([\s\S]*?)```/.exec(body);
      return m ? m[1].trim() : '';
    };
    out.push({ A: grab(a, b), B: grab(b, -1) });
  }
  return out;
}

const truncated = (t) => {
  const s = t.trim();
  return s.length > 0 && !TERMINAL.has(s[s.length - 1]);
};

const words = (t) => (t.match(/\S+/g) || []).length;

function analyse(label, file) {
  const arms = extract(file);
  const rows = [];
  for (const [i, arm] of arms.entries()) {
    rows.push({
      i,
      aWords: words(arm.A), bWords: words(arm.B),
      aTrunc: truncated(arm.A), bTrunc: truncated(arm.B),
    });
  }
  const aT = rows.filter((r) => r.aTrunc).length;
  const bT = rows.filter((r) => r.bTrunc).length;
  const aW = rows.reduce((s, r) => s + r.aWords, 0);
  const bW = rows.reduce((s, r) => s + r.bWords, 0);

  console.log(`  ${label}`);
  console.log(`    with-pack arm: ${aT}/${rows.length} truncated, ${aW} words total`);
  console.log(`    bare arm:      ${bT}/${rows.length} truncated, ${bW} words total`);
  console.log(`    truncation rate: with-pack ${(100 * aT / rows.length).toFixed(0)}%, ` +
    `bare ${(100 * bT / rows.length).toFixed(0)}%`);
  console.log(`    words per truncated block: with-pack ` +
    `${(aW / Math.max(1, rows.length)).toFixed(0)}, bare ${(bW / Math.max(1, rows.length)).toFixed(0)}`);
  console.log('');
  return { rows, aT, bT, aW, bW, n: rows.length };
}

const files = process.argv.slice(2);
if (files.length < 2) {
  console.log('  usage: node scripts/truncation_by_arm.js <oldReport.md> <newReport.md>');
  process.exit(1);
}

const oldA = analyse('OLD run', files[0]);
const newA = analyse('NEW run', files[1]);

console.log('  DOES THE TRUNCATION RATE DIFFER BETWEEN ARMS?\n');
for (const [name, r] of [['old run', oldA], ['new run', newA]]) {
  const diff = r.aT - r.bT;
  console.log(`  ${name}: with-pack ${r.aT} truncated vs bare ${r.bT} truncated ` +
    `(difference ${diff > 0 ? '+' : ''}${diff})`);
}
console.log('');
console.log('  THE BIAS, IF ANY. The arms are compared on violations per 100');
console.log('  sentences. If the with-pack arm truncates more, it has fewer');
console.log('  COMPLETE sentences for the same violations, so its rate is');
console.log('  inflated and the pack looks WORSE than it is. A difference of 0');
console.log('  means the comparison is not biased by truncation.');
console.log('');

const worst = Math.max(
  Math.abs(oldA.aT - oldA.bT),
  Math.abs(newA.aT - newA.bT));
console.log(`  worst per-run arm difference: ${worst} block(s)`);
if (worst > 2) {
  console.log('  MATERIAL: the arms truncate materially differently, so the');
  console.log('  per-100-sentences comparison is biased toward whichever arm');
  console.log('  truncates less. State this alongside any rate-based verdict.');
} else {
  console.log('  NOT MATERIAL: the arms truncate at comparable rates, so the');
  console.log('  per-100-sentences comparison is not biased by truncation.');
}
