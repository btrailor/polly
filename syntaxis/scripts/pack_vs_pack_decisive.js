// THE DECISIVE TEST for the pack-vs-pack comparison.
//
// The comparison reported "the current pack is WORSE -- 1.59 -> 1.65
// violations per 100 sentences", while the raw violation counts are
// IDENTICAL (7 and 7).
//
// MEASURED 2026-11-04: re-scoring both reports' bare arms with the
// same 13 declared checks gives:
//
//   historical  arm A: 7   arm B: 9
//   current     arm A: 7   arm B: 9
//
// But the RUNNER reported, for the current run, B=7 -- because that run
// happened when there were 12 checks, and the 13th (ornate prose)
// adds exactly 2 hits to the bare arm. The reports' own tables are
// therefore scored on different check sets, which is why the two
// runs' summaries do not line up.
//
// So two questions decide everything:
//
//   1. IS THE PROSE IDENTICAL? The bare arm is byte-identical across
//      the two runs (13/13). If arm A's prose is ALSO identical, then
//      the pack text changed from 39834 to 41425 chars and the model's
//      output did not change AT ALL. The pack edits had zero effect.
//
//   2. Is the rate difference real, or is it a denominator effect? The
//      historical arm wrote 121 more words and 15 more sentences, so
//      the same 7 violations are spread over more sentences.
//
// Usage: node scripts/pack_vs_pack_decisive.js

const fs = require('fs');
const path = require('path');
const ROOT = '/Users/brettgershon/.openclaw/workspace/projects/syntaxis';

const { runCheck } = require(path.join(ROOT, 'scripts/ab_check_runner.js'));
const cfg = JSON.parse(
  fs.readFileSync(path.join(ROOT, 'packs/creative-prose/validation.json'), 'utf8'));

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

const HIST = '/tmp/packvs/historical.md';
const CUR = path.join(ROOT, 'reports/creative-prose-ab-validation-2026-11-03-flow.md');

const H = extract(HIST);
const C = extract(CUR);

const words = (t) => (t.match(/\S+/g) || []).length;
const sentences = (t) => (t.split(/(?<=[.!?])\s+/).filter((s) => s.trim()).length || 1);
const score = (t) => cfg.checks.reduce((s, c) => s + (runCheck(c, t) || []).length, 0);

console.log('  QUESTION 1: is the prose identical?\n');
let sameA = 0, sameB = 0;
const differing = [];
for (let i = 0; i < Math.min(H.length, C.length); i++) {
  if (H[i].A && H[i].A === C[i].A) sameA++; else differing.push(i);
  if (H[i].B && H[i].B === C[i].B) sameB++;
}
console.log(`  arm A (with pack) identical: ${sameA}/${H.length}`);
console.log(`  arm B (bare)      identical: ${sameB}/${H.length}`);
if (differing.length) console.log(`  arm A differs at prompts: ${differing.join(', ')}`);
console.log('');

if (sameA === H.length) {
  console.log('  THE PACK TEXT CHANGED AND THE OUTPUT DID NOT CHANGE AT ALL.');
  console.log('  39834 chars -> 41425 chars of guidance, and the model produced');
  console.log('  byte-identical prose in every one of the 13 prompts.');
  console.log('');
  console.log('  THAT IS A STRONGER CLAIM THAN "the pack helps". It says the');
  console.log('  edits to the pack did nothing measurable to the output, and');
  console.log('  whatever effect the pack has comes from its EXISTENCE, not');
  console.log('  from its specific wording.');
  console.log('');
} else {
  console.log('  The pack text change DID change the output. Now: how much?\n');
}

console.log('  QUESTION 2: is the rate difference real, or a denominator effect?\n');
let hV = 0, cV = 0, hW = 0, cW = 0, hS = 0, cS = 0;
for (let i = 0; i < Math.min(H.length, C.length); i++) {
  hV += score(H[i].A); cV += score(C[i].A);
  hW += words(H[i].A); cW += words(C[i].A);
  hS += sentences(H[i].A); cS += sentences(C[i].A);
}
const hRate = (100 * hV) / Math.max(1, hS);
const cRate = (100 * cV) / Math.max(1, cS);
console.log(`  | | historical pack | current pack |`);
console.log(`  |---|---|---|`);
console.log(`  | violations | ${hV} | ${cV} |`);
console.log(`  | words | ${hW} | ${cW} |`);
console.log(`  | sentences | ${hS} | ${cS} |`);
console.log(`  | per 100 sentences | ${hRate.toFixed(2)} | ${cRate.toFixed(2)} |`);
console.log('');
console.log(`  violation COUNT difference: ${cV - hV}`);
console.log(`  rate difference: ${(cRate - hRate).toFixed(2)} per 100 sentences`);
console.log(`  the current arm wrote ${cW - hW} words and ${cS - hS} sentences ${cW - hW >= 0 ? 'MORE' : 'LESS'}`);
console.log('');

if (hV === cV) {
  console.log('  THE VIOLATION COUNTS ARE IDENTICAL. The rate difference is');
  console.log('  ENTIRELY a denominator effect: the same number of violations');
  console.log('  spread over a different number of sentences.');
  console.log('');
  console.log('  So "the current pack is WORSE" is arithmetically true and');
  console.log('  MEANINGLESS: one violation, moved between prompts.');
}

console.log('');
console.log('  WHAT THIS IS AND IS NOT.');
console.log('');
console.log('  IT IS: a measurement that the pack TEXT changed and the measured');
console.log('  outcome did not, on 13 prompts, against a 32B model.');
console.log('');
console.log('  IT IS NOT: a measurement that prose quality is unchanged. The');
console.log('  checks measure rule violations, not whether the prose is good,');
console.log('  and no human has read these outputs.');
