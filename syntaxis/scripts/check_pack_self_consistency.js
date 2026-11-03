#!/usr/bin/env node
'use strict';

/**
 * Does the pack teach, by EXAMPLE, the patterns it forbids by RULE?
 *
 * The pack was caught twice. First: its dialogue-craft guidance said
 * "use 'said' as the default attribution" while prose-style said
 * "Whispered over 'said quietly'" and "do not use adverbs to carry
 * emotional weight" -- three instructions pointing the model at a
 * mannered dialogue tag. The instructions were fixed.
 *
 * But the EXAMPLES were never checked, and they still taught it:
 *   - "she said quietly" — volume matters to the scene.     (as GOOD advice)
 *   - "Whispered" over "said quietly" — but only when ...   (as GOOD advice)
 * Measured consequence: the with-pack arm violated the adverb rule on
 * 3 of 3 prompts while the bare arm -- never told the rule at all --
 * violated it on 1 of 3.
 *
 * A rule is abstract. An example is concrete. The model copies the
 * example. So a hit inside a rule statement ("DO NOT use adverbs ...")
 * is FINE and expected; a hit inside an example offered as good
 * practice is the bug.
 *
 * This classifies every hit by its surrounding context:
 *   NEGATED  -- inside a rule, a prohibition, or a "use X instead of Y"
 *                comparison. Legitimate: the pack is naming what to avoid.
 *   AFFIRMATIVE -- presented as something to do. Harmful.
 *
 * Usage:
 *   node check_pack_self_consistency.js [pack-dir]
 */

const fs = require('fs');
const path = require('path');

const PACK_DIR = path.resolve(process.argv[2] || path.join(__dirname, '..', 'packs', 'creative-prose'));
const { SyntaxisRuntime } = require(path.join(__dirname, '..', 'runtime', 'js', 'syntaxis-runtime'));

const injected = new SyntaxisRuntime(PACK_DIR).load().inject();
const valFile = ['validation.json', path.join('validation', 'ab.json')]
  .map((f) => path.join(PACK_DIR, f))
  .find((f) => fs.existsSync(f));
const checks = JSON.parse(fs.readFileSync(valFile, 'utf8')).checks || [];

// Markers that put a hit in a prohibition or a "instead of" comparison.
const NEGATION = [
  'do not', 'don\'t', 'never', 'instead of', 'rather than',
  'is exactly what', 'forbid', 'avoid',
];

/**
 * Classify a hit by the BLOCK it sits in.
 *
 * The pack has a consistent structure: guidance is a bullet list or a
 * short paragraph, and a bullet's own opening decides whether it is a
 * prohibition ("- DO NOT ...") or something to do. So the unit to
 * classify is the bullet or paragraph, not an arbitrary character
 * window -- an earlier version used a fixed 220-char window and
 * mislabelled prohibitions ("NEVER put a manner adverb on the tag") as
 * affirmative examples.
 */
function contextVerdict(text, index) {
  // Find the start of the line holding the hit.
  const lineStart = text.lastIndexOf('\n', index) + 1;

  // If the line is a bullet, the block is the bullet plus its
  // continuation lines (indented, non-bullet lines).
  const line = text.slice(lineStart, index);
  const bulletMatch = line.match(/^\s*[-*]\s+/);
  if (bulletMatch) {
    let end = text.indexOf('\n', lineStart);
    if (end === -1) end = text.length;
    let block = text.slice(lineStart, end);
    // Extend over continuation lines.
    let cursor = end;
    while (cursor < text.length) {
      const nextEnd = text.indexOf('\n', cursor + 1);
      const next = text.slice(cursor + 1, nextEnd === -1 ? text.length : nextEnd);
      if (!next.trim() || /^\s*[-*#]/.test(next)) break;
      block += ' ' + next.trim();
      cursor = nextEnd === -1 ? text.length : nextEnd;
    }
    const lower = block.toLowerCase();
    // A bullet that OPENS with a prohibition negates the whole block.
    if (/^\s*[-*]\s*(\*\*)?do not\b/.test(block.toLowerCase())) {
      return { negated: true, marker: 'bullet opens with DO NOT' };
    }
    for (const marker of NEGATION) {
      if (lower.includes(marker)) return { negated: true, marker };
    }
    return { negated: false, marker: null };
  }

  // Otherwise the block is the paragraph.
  let pStart = text.lastIndexOf('\n\n', index);
  pStart = pStart === -1 ? 0 : pStart + 2;
  let pEnd = text.indexOf('\n\n', index);
  pEnd = pEnd === -1 ? text.length : pEnd;
  const para = text.slice(pStart, pEnd);
  const lower = para.toLowerCase();
  for (const marker of NEGATION) {
    if (lower.includes(marker)) return { negated: true, marker };
  }
  return { negated: false, marker: null };
}

console.log(`  pack: ${path.basename(PACK_DIR)}`);
console.log(`  injected: ${injected.length} chars`);
console.log(`  declared checks: ${checks.length}`);
console.log('');

let affirmative = 0;
let negated = 0;

for (const c of checks) {
  if (!c.pattern) continue;
  let re;
  try {
    re = new RegExp(c.pattern, c.flags || 'gi');
  } catch (e) {
    console.log(`  [skip] ${c.ruleId || c.rule}: bad pattern`);
    continue;
  }
  const matches = [...injected.matchAll(re)];
  if (matches.length === 0) continue;

  const bad = [];
  for (const m of matches) {
    const v = contextVerdict(injected, m.index);
    if (v.negated) negated++;
    else bad.push({ m, v });
  }
  if (bad.length === 0) {
    console.log(`  [ok] ${c.ruleId || '(no id)'} — ${matches.length} hit(s), all inside a prohibition`);
    continue;
  }
  affirmative += bad.length;
  console.log(`  [TEACHES IT] ${c.ruleId || '(no id)'} — ${bad.length} affirmative hit(s) of ${matches.length}`);
  console.log(`      rule: ${(c.rule || '').slice(0, 86)}`);
  for (const { m } of bad.slice(0, 4)) {
    const start = Math.max(0, m.index - 130);
    const ctx = injected.slice(start, m.index + m[0].length + 90).split(/\s+/).join(' ');
    console.log(`      hit : ${JSON.stringify(m[0])}`);
    console.log(`      ctx : ...${ctx.slice(0, 150)}...`);
  }
  console.log('');
}

console.log('');
console.log(`  affirmative hits (examples teaching a violation): ${affirmative}`);
console.log(`  negated hits (rules naming what to avoid):      ${negated}`);
console.log('');
console.log('  REVIEW NOTE: an affirmative hit is a SCREEN, not a verdict.');
console.log('  Two known false-positive classes remain, both because the');
console.log('  pattern cannot tell a prohibition from ordinary prose:');
console.log('    - a check naming what to avoid ("Alternatives (declared,');
console.log('      opined, ejaculated) draw attention to themselves")');
console.log('    - a non-adjective comma list ("circle, deflect, interrupt,');
console.log('      and answer")');
console.log('  Each one still needs a human read. The pack-side check that');
console.log('  MATTERS is a hit inside an example offered as good practice.');
console.log(affirmative === 0
  ? '  => the pack no longer teaches what it forbids.'
  : '  => review the affirmative hits above against the note.');
