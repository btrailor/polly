#!/usr/bin/env node
'use strict';

/**
 * PACK-VS-PACK: the strict comparison the 2026-11-03 audit asked for.
 *
 * THE GAP (audit, section 7):
 *   "The bare arm is not a control for everything. It never sees the
 *    rules, so it measures only what a model does unprompted. A stricter
 *    comparison would be pack-vs-pack: the pre-fix pack against the
 *    post-fix pack."
 *
 * THE DESIGN:
 *   ARM A - the historical pack's injected text (commit 868a55d, the
 *           pack as onboarded, before the adverb fix and the guidance fix)
 *   ARM B - the current pack's injected text (HEAD)
 *
 *   Both arms get the SAME prompts and are scored by the SAME checks
 *   (the current validation.json, copied into the historical pack dir).
 *   Same question asked; same ruler used.
 *
 * WHY THIS IS NOT A QUICK CHECK: each arm is 13 prompts x 2 models, so
 * this is ~47 minutes of local GPU per arm. The bare arm is regenerated
 * in both runs, which is a free reproducibility check: the same seed
 * and the same prompt must produce the same bare prose in both reports.
 *
 * THIS SCRIPT compares the two reports. It does not run the A/B.
 *
 * Usage: node scripts/compare_pack_vs_pack.js <oldReport.md> <newReport.md>
 */

const fs = require('fs');
const path = require('path');
const ROOT = '/Users/brettgershon/.openclaw/workspace/projects/syntaxis';

const { runCheck } = require(path.join(ROOT, 'scripts/ab_check_runner.js'));
const cfg = JSON.parse(
  fs.readFileSync(path.join(ROOT, 'packs/creative-prose/validation.json'), 'utf8'));

function reportPath(p) {
  return path.isAbsolute(p) ? p : path.join(ROOT, p);
}

/**
 * A missing report is a FAILURE, not an empty arm.
 *
 * MEASURED 2026-11-04: the first version called readFileSync directly,
 * so a mistyped path crashed with a raw ENOENT stack trace and a zero
 * exit code -- a shell would read "exit=0" as success. That is the same
 * class as the comparison reporting a TIE when it had measured nothing.
 */
function readReport(p) {
  const f = reportPath(p);
  if (!fs.existsSync(f)) {
    console.error(`  ABORT: report not found: ${f}`);
    console.error('    A comparison with a missing arm compared nothing.');
    process.exit(1);
  }
  return fs.readFileSync(f, 'utf8');
}

/**
 * Pull the prose out of an A/B report, per prompt, per arm.
 *
 * The report has "## Prompt N:" sections, each with a "### Run A (with
 * pack)" and a "### Run B (bare)" subsection. The output prose is the
 * FIRST fenced block inside each subsection.
 *
 * MEASURED 2026-11-04: the first version of this parser searched for
 * the next "### " heading to bound the subsection. That fails, because
 * the PROSE ITSELF contains markdown headings -- the outputs are titled
 * "### Scene: The Meeting" inside the code fence. The heading search
 * found that and truncated the body before the fence, so every arm
 * extracted as empty and the whole comparison silently read as
 * "0 words, TIED".
 *
 * The fix: bound the subsection by the OTHER ARM'S heading, not by the
 * next heading of any kind. And extract the first fenced block after
 * the arm heading, rather than searching for headings at all.
 */
function extractArms(reportFile) {
  const text = readReport(reportFile);
  const prompts = [];
  const sections = text.split(/^## Prompt /m).slice(1);
  for (const sec of sections) {
    const label = (sec.split('\n')[0] || '').replace(/:.*/, '').trim();
    const aIdx = sec.search(/### Run A \(with pack\)/);
    const bIdx = sec.search(/### Run B \(bare\)/);

    const armText = (from, to) => {
      if (from === -1) return '';
      const start = from;
      const end = to === -1 ? sec.length : to;
      if (end <= start) return '';
      const body = sec.slice(start, end);
      // The first fenced block in the subsection is the output prose.
      const m = /```(?:text)?\r?\n([\s\S]*?)```/.exec(body);
      return m ? m[1].trim() : '';
    };

    prompts.push({
      label,
      A: armText(aIdx, bIdx),
      B: armText(bIdx, -1),
    });
  }
  return { text, prompts };
}

function words(t) { return (t.match(/\S+/g) || []).length; }
function sentences(t) { return (t.split(/(?<=[.!?])\s+/).filter((s) => s.trim()).length || 1); }

/**
 * Score prose with the pack's declared checks.
 */
function score(prose) {
  const hits = [];
  let perRule = {};
  for (const c of cfg.checks) {
    const v = runCheck(c, prose) || [];
    if (v.length) {
      hits.push(...v);
      perRule[c.ruleId] = (perRule[c.ruleId] || 0) + v.length;
    }
  }
  return { hits, perRule };
}

function summarise(label, prose) {
  const { hits, perRule } = score(prose);
  const w = words(prose);
  const s = sentences(prose);
  return {
    label, violations: hits.length, words: w, sentences: s,
    per100Sent: (100 * hits.length) / Math.max(1, s),
    per100Words: (100 * hits.length) / Math.max(1, w),
    perRule,
  };
}

const [oldFile, newFile] = process.argv.slice(2);
if (!oldFile || !newFile) {
  console.log('  usage: node scripts/compare_pack_vs_pack.js <oldReport.md> <newReport.md>');
  process.exit(1);
}

const oldR = extractArms(oldFile);
const newR = extractArms(newFile);

// Label the arms from the FILENAMES, not from a hardcoded assumption.
//
// The first version printed "OLD (historical pack 868a55d)" regardless
// of what was passed in. So a validation run -- comparing two
// current-pack reports to check the parser -- announced itself as a
// pack-vs-pack comparison it was not doing. A label that asserts
// something the script did not check is worse than no label.
const armLabel = (f) => {
  const base = path.basename(reportPath(f)).replace(/\.md$/, '');
  const isHistorical = /868a55d|historical|old/i.test(base);
  const isCurrent = /flow|final|head|current|new/i.test(base);
  if (isHistorical) return 'historical pack';
  if (isCurrent) return 'current pack';
  return 'run';
};

console.log(`  OLD (${armLabel(oldFile)}): ${oldFile}`);
console.log(`  NEW (${armLabel(newFile)}): ${newFile}`);
console.log(`  prompts parsed: old ${oldR.prompts.length}, new ${newR.prompts.length}`);
console.log(`  checks scoring both arms: ${cfg.checks.length} (identical file -> identical ruler)\n`);

/**
 * REFUSE TO REPORT A COMPARISON THAT MEASURED NOTHING.
 *
 * MEASURED 2026-11-04: this script's first version had a parser bug
 * that extracted ZERO words from every arm, and it still printed a full
 * table and a VERDICT line reading "0.00 vs 0.00 violations per 100
 * sentences -- TIED". A measurement that measured nothing looked
 * exactly like a measurement that found no difference.
 *
 * That is the same failure shape as three others found the same day:
 *   - the review flow's four failed steps, summarised by the review-note
 *     step as a verdict, because on_fail was `warn`
 *   - the plugin's scope check, which bailed when it could not identify
 *     the agent and so checked nothing, while every visible signal said
 *     it was working
 *   - the phantom check: a rule the pack never states
 *
 * So: if an arm carries no prose, this is not a TIE. It is a failure,
 * and it says so.
 */
const proseTotal = (r) => r.prompts.reduce((s, p) => s + words(p.A) + words(p.B), 0);
const oldProse = proseTotal(oldR);
const newProse = proseTotal(newR);
if (oldProse === 0 || newProse === 0) {
  console.error('  ABORT: an arm carries no prose, so nothing was compared.');
  console.error(`    old arm prose: ${oldProse} words`);
  console.error(`    new arm prose: ${newProse} words`);
  console.error('    A comparison that measured nothing is not a TIE. The report');
  console.error('    format was not parsed -- check the report layout.');
  process.exit(1);
}
if (oldR.prompts.length !== newR.prompts.length) {
  console.error(`  ABORT: the two reports have different prompt counts ` +
    `(${oldR.prompts.length} vs ${newR.prompts.length}). They are not comparable.`);
  process.exit(1);
}
console.log(`  prose extracted: old ${oldProse} words, new ${newProse} words (both non-zero)\n`);

const oldA = oldR.prompts.map((p) => summarise(p.label, p.A));
const newA = newR.prompts.map((p) => summarise(p.label, p.A));

// --- the reproducibility check on the bare arm ---
const oldB = oldR.prompts.map((p) => p.B);
const newB = newR.prompts.map((p) => p.B);
let identicalBare = 0;
for (let i = 0; i < Math.min(oldB.length, newB.length); i++) {
  if (oldB[i] && oldB[i] === newB[i]) identicalBare++;
}
console.log(`  REPRODUCIBILITY: the bare arm regenerated identically in both runs: ` +
  `${identicalBare}/${Math.min(oldB.length, newB.length)} prompts`);
console.log(`  (same seed, same prompt, no pack injected -- so it must be identical)`);
console.log('');

const total = (arr, k) => arr.reduce((s, x) => s + x[k], 0);
const oV = total(oldA, 'violations'), nV = total(newA, 'violations');
const oW = total(oldA, 'words'), nW = total(newA, 'words');
const oS = total(oldA, 'sentences'), nS = total(newA, 'sentences');
const oR = (100 * oV) / Math.max(1, oS), nR = (100 * nV) / Math.max(1, nS);

console.log('  PACK vs PACK (arm A of each run)');
console.log('');
console.log('  | Metric | Historical pack | Current pack |');
console.log('  |---|---|---|');
console.log(`  | Total violations | ${oV} | ${nV} |`);
console.log(`  | **Violations per 100 sentences** | **${oR.toFixed(2)}** | **${nR.toFixed(2)}** |`);
console.log(`  | Output words | ${oW} | ${nW} |`);
console.log(`  | Output sentences | ${oS} | ${nS} |`);
console.log(`  | Length skew (new/old) | - | ${(nW / Math.max(1, oW)).toFixed(2)}x |`);
console.log('');

const verdict = nR < oR ? 'BETTER' : nR > oR ? 'WORSE' : 'TIED';
const pct = oR > 0 ? Math.round((1 - nR / oR) * 100) : 0;

// MEASURED 2026-11-04: the first version of this script reported
// "the current pack is WORSE -- 1.59 -> 1.65 violations per 100
// sentences" while the raw violation counts were IDENTICAL (7 and 7).
// The rate difference was 100% a denominator effect: the current arm
// wrote 121 fewer words and 15 fewer sentences, so the same seven
// violations were spread over more sentences.
//
// "WORSE" on that basis is arithmetically true and MEANINGLESS: one
// violation, moved between prompts. So when the counts tie, the
// verdict must say so, and the rate difference must be labelled as a
// denominator effect rather than presented as a difference in outcome.
if (oV === nV) {
  console.log(`  VERDICT: NO DIFFERENCE IN VIOLATIONS -- ${oV} in both arms.`);
  console.log('');
  console.log(`  The rate moved ${oR.toFixed(2)} -> ${nR.toFixed(2)} per 100 sentences,`);
  console.log(`  but that is ENTIRELY a denominator effect: the current arm wrote`);
  console.log(`  ${nW - oW >= 0 ? 'MORE' : 'FEWER'} words (${Math.abs(nW - oW)}) and ${Math.abs(nS - oS)} ${nS - oS >= 0 ? 'more' : 'fewer'} sentences,`);
  console.log('  so the same violations were spread over a different base.');
  console.log('  Reporting that as "worse" would be a difference in arithmetic,');
  console.log('  not in outcome.');
  console.log('');
} else {
  console.log(`  VERDICT: the current pack is ${verdict} -- ${oR.toFixed(2)} -> ${nR.toFixed(2)} ` +
    `violations per 100 sentences${verdict === 'BETTER' ? ` (${pct}% reduction)` : ''}.`);
  console.log('');
  console.log(`  raw violation counts: ${oV} -> ${nV} (a difference of ${nV - oV}).`);
  console.log('');
}

console.log('  PER RULE (where the difference is):');
const ruleIds = new Set([...Object.keys(oldA.flatMap ? {} : {})]);
const allRules = new Set();
for (const s of [...oldA, ...newA]) for (const k of Object.keys(s.perRule)) allRules.add(k);
const rows = [];
for (const rid of allRules) {
  const o = oldA.reduce((s, x) => s + (x.perRule[rid] || 0), 0);
  const n = newA.reduce((s, x) => s + (x.perRule[rid] || 0), 0);
  if (o || n) rows.push({ rid, o, n });
}
rows.sort((a, b) => (b.o - b.n) - (a.o - a.n));
for (const r of rows) {
  const delta = r.o - r.n;
  const mark = delta > 0 ? 'better now' : delta < 0 ? 'worse now' : 'same';
  console.log(`    ${String(r.o).padStart(3)} -> ${String(r.n).padStart(3)}  ${r.rid}  (${mark})`);
}
if (!rows.length) console.log('    (no rule fired in either arm)');

console.log('');
console.log('  THE CAVEAT, STATED ONCE: a historical pack may state rules the');
console.log('  current one does not, or word them differently, so a check written');
console.log('  against the current wording can miss a historical violation. That');
console.log('  biases toward "no difference", which is the SAFE direction for a');
console.log('  claim of improvement, but it must be stated rather than discovered');
console.log('  later.');
console.log('');
console.log('  Also: this compares the pack TEXT, on a 13-prompt sample, against a');
console.log('  32B model. It is a measurement of guidance, not of prose quality.');
console.log('  No human has read these outputs and decided whether they are good.');
