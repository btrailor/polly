#!/usr/bin/env node
'use strict';

/**
 * Regression test: the pack must not teach, by EXAMPLE, the patterns it
 * forbids by RULE.
 *
 * The pack was caught twice.
 *
 * First (2026-11-03): its dialogue-craft guidance said "use 'said' as the
 * default attribution" while prose-style said "Whispered over 'said
 * quietly'" and "do not use adverbs to carry emotional weight" -- three
 * INSTRUCTIONS pointing the model at a mannered dialogue tag. Fixed.
 *
 * Second (2026-11-03, later the same day): the fix changed the
 * instructions but never the EXAMPLES, and the examples still taught it:
 *   - "she said quietly" -- volume matters to the scene.   (as GOOD advice)
 *   - "Whispered" over "said quietly" -- but only when ... (as GOOD advice)
 * Measured consequence: with the A/B's checks corrected, the with-pack arm
 * violated the adverb rule on 3 of 3 prompts while the bare arm -- never
 * told the rule at all -- violated it on 1 of 3.
 *
 * A rule is abstract. An example is concrete. The model copies the
 * example. So the regression to pin is: the specific example phrases that
 * taught the violation must not come back.
 *
 * The general property (no example anywhere in the pack teaches a
 * violation) is checked by check_pack_self_consistency.js, which is a
 * screen rather than a proof -- it needs a human read. This test pins the
 * specific known offenders, which is what a regression test can do
 * reliably.
 */

const fs = require('fs');
const path = require('path');

let PASS = 0;
let FAIL = 0;
function check(name, condition, detail = '') {
  if (condition) { PASS++; console.log(`  [PASS] ${name}`); }
  else { FAIL++; console.log(`  [FAIL] ${name}${detail ? ' — ' + detail : ''}`); }
}

const PACK_DIR = path.join(__dirname, '..', 'packs', 'creative-prose');
const { SyntaxisRuntime } = require(path.join(__dirname, '..', 'runtime', 'js', 'syntaxis-runtime'));

const injected = new SyntaxisRuntime(PACK_DIR).load().inject();
const cfg = JSON.parse(fs.readFileSync(path.join(PACK_DIR, 'validation.json'), 'utf8'));

console.log('=== the pack does not offer a manner adverb as a GOOD example ===');
{
  // Work on NORMALISED sentences, not lines. The pack's markdown wraps,
  // so a line can start with the tail of a prohibition ("the adverb: if
  // you are reaching for ...") while the negation marker sits on the
  // previous line. A line-based test wrongly flags those -- the same
  // wrap artifact that made rule IDs necessary in the first place.
  const flat = injected.replace(/\s+/g, ' ');
  const sentences = flat.split(/(?<=[.!?:])\s+/);
  const teaching = sentences.filter((s) => {
    const t = s.toLowerCase();
    if (!/said quietly|said angrily/.test(t)) return false;
    // A sentence that prohibits, names, or contrasts is fine.
    if (/do not|don't|never|instead of|is exactly what|no manner adverb|reaching for|alternative to the adverb|forbid/.test(t)) return false;
    return true;
  });
  check('no sentence offers "said quietly"/"said angrily" as good advice',
    teaching.length === 0,
    teaching.slice(0, 2).join(' || '));
}

console.log('');
console.log('=== the pack does not recommend the adverb form over the bare form ===');
{
  const bad = injected.split('\n').filter((line) => {
    const t = line.toLowerCase();
    // "whispered over said quietly" -- recommending one over the other.
    return /whispered"?\s+over\s+"?said quietly/.test(t);
  });
  check('no "Whispered over said quietly" recommendation',
    bad.length === 0, bad.join(' || '));
}

console.log('');
console.log('=== the pack does not offer a thought tag as a model to copy ===');
{
  // The character-interiority pack showed:
  //   Direct thought: She thought, "I can't believe he said that."
  // as a model to copy. It now shows a QUOTED thought.
  const bad = injected.split('\n').filter((line) => {
    const t = line.toLowerCase();
    if (!/direct thought/.test(t)) return false;
    // "She thought," with an unquoted thought tag.
    return /she thought,\s*"/.test(t) || /he thought,\s*"/.test(t);
  });
  check('the Direct thought example is not an unquoted thought tag',
    bad.length === 0, bad.join(' || '));
}

console.log('');
console.log('=== the pack states the action-beat alternative ===');
{
  check('the pack tells the model to use an action beat',
    /action beat/i.test(injected));
  check('the pack shows the action-beat example',
    /jaw tight|set the cup down too hard/i.test(injected));
  check('the pack prohibits the manner adverb on a tag',
    /never put a manner adverb|manner adverb on the tag/i.test(injected));
}

console.log('');
console.log('=== every check names the rule it verifies ===');
{
  const rules = JSON.parse(fs.readFileSync(path.join(PACK_DIR, 'rules.json'), 'utf8')).rules;
  const ids = new Set(rules.map((r) => r.id));  check('every check has a ruleId',
    cfg.checks.every((c) => c.ruleId), 'a check is missing ruleId');
  check('every ruleId exists in the sidecar',
    cfg.checks.every((c) => ids.has(c.ruleId)),
    cfg.checks.filter((c) => !ids.has(c.ruleId)).map((c) => c.ruleId).join(', '));
  check('no two checks target the same rule',
    new Set(cfg.checks.map((c) => c.ruleId)).size === cfg.checks.length,
    'duplicate rule coverage');
  const sidecarJson = JSON.parse(fs.readFileSync(path.join(PACK_DIR, 'rules.json'), 'utf8'));
  check('the sidecar lists every rule',
    rules.length === sidecarJson.ruleCount,
    `sidecar has ${rules.length}, ruleCount says ${sidecarJson.ruleCount}`);
  const runnerCount = injected.split('\n').filter((l) => /DO NOT\s+/i.test(l)).length;
  check('the sidecar agrees with the runner\'s own extraction',
    rules.length === runnerCount,
    `sidecar ${rules.length}, runner ${runnerCount}`);
}

console.log('');
console.log('=== no check verifies a rule the pack does not state ===');
{
  const rules = JSON.parse(fs.readFileSync(path.join(PACK_DIR, 'rules.json'), 'utf8')).rules;
  const texts = rules.map((r) => r.text.toLowerCase());
  const phantoms = cfg.checks.filter((c) => {
    // A check whose rule text shares no distinctive phrase with any
    // pack rule is suspect.
    const cr = c.rule.toLowerCase();
    const key = cr.match(/[a-z']{5,}/g) || [];
    const distinctive = key.filter((w) => !['there', 'which', 'their', 'would', 'could', 'where', 'should'].includes(w));
    return distinctive.length >= 3 && !texts.some((t) => distinctive.slice(0, 3).every((w) => t.includes(w)));
  });
  check('every check maps to a rule the pack states',
    phantoms.length === 0,
    phantoms.map((c) => c.rule.slice(0, 50)).join(' || '));
}

console.log('');
console.log(`passed ${PASS}, failed ${FAIL}`);
if (FAIL > 0) process.exit(1);
