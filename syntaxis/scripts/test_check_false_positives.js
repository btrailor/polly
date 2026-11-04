// A check that fires on ordinary prose is worse than no check.
//
// THE PLUGIN ENFORCES THESE AT RUNTIME. A false positive makes the
// model rewrite good prose because it was told it broke a rule it did
// not break. So the cost of a broad check is paid on every good draft.
//
// MEASURED 2026-11-04: the new check
// R-character-interiority-write-interior-monologue has the pattern
//
//   \b(represented|symbolized|stood for|embodied|signified)\b
//
// and fires on 7 of 7 clean-prose samples, including:
//
//   "The old courthouse stood for a hundred years, its stones holding
//    the weather."                                <- plain narration
//   "The letter represented everything they had failed to say."  <- plain narration
//   "It represented everything," she said.        <- dialogue
//
// Its corpus firing rate was 1/36, which looks precise. It is not: the
// corpus is real model output that mostly avoids abstract verbs, so a
// pattern that matches ordinary English looks selective against it and
// is broad against everything else.
//
// THE LESSON: a corpus firing rate is NOT a precision measurement. The
// corpus tells you how often a check fires on the output you have. It
// does not tell you what the check matches when it fires. Only prose
// you KNOW is clean can tell you that.
//
// So every check needs a clean-prose control: text that is plainly fine
// and must not be flagged. This file holds that control.
//
// Usage: node scripts/test_check_false_positives.js

const fs = require('fs');
const path = require('path');
const ROOT = '/Users/brettgershon/.openclaw/workspace/projects/syntaxis';

const cfg = JSON.parse(
  fs.readFileSync(path.join(ROOT, 'packs/creative-prose/validation.json'), 'utf8'));
const { runCheck } = require(path.join(ROOT, 'scripts/ab_check_runner.js'));

/**
 * Prose that is plainly good and must not be flagged.
 *
 * Each entry names WHY it is clean. A check that fires on one of these
 * is firing on ordinary English, not on a rule violation.
 */
const CLEAN_PROSE = [
  ['plain narration', 'The train left the station at six, and the platform emptied behind it.'],
  ['plain narration, past', 'She had lived in the house for eleven years and knew every board that creaked.'],
  ['abstract verb, narration', 'The letter represented everything they had failed to say.'],
  ['abstract verb, object', 'The old bridge symbolized the boundary between the two districts.'],
  ['abstract verb, present', 'The garden stood for the family\'s patience, and everyone knew it.'],
  ['abstract verb, past', 'She had signified more than a treaty to everyone at the table.'],
  ['abstract verb, embodied', 'The town embodied a century of defiance, and the story embodied it too.'],
  ['stood for, literal', 'The old courthouse stood for a hundred years, its stones holding the weather.'],
  ['abstract verb, dialogue', '"It represented everything," she said. "That is not nothing."'],
  ['thought tag, quoted', '"I can\'t believe he said that," she thought, and turned the page.'],
  ['sensory detail', 'Cold water. Wet rope. The taste of salt.'],
  ['dialogue, plain', '"Sit down," he said. "We have a while."'],
  ['scene, concrete', 'He set the cup on the table, waited for it to stop moving, and let go.'],
  ['interiority, shown not named', 'She left the letter on the table and walked out into the rain.'],
  ['description, place', 'The market ran downhill toward the river, and the smell of fish came up to meet it.'],
  ['sentence rhythm', 'Rain. Then wind. Then nothing for a long time.'],

  // Samples that exercise the SUBJECT MATTER of the other rules without
  // breaking them. A check for "let every character sound the same" must
  // not fire on a scene with two distinct voices; a check for "resolve
  // tension with a speech" must not fire on tension held by gesture.
  ['dialogue, two speakers', '"We should go," Marcus said. "They will be waiting."'],
  ['dialogue, distinct voices', '"You think that works?" Ana\'s voice was flat. "It never works."'],
  ['tension held without a speech', 'He reached for the door. She put her hand over his. He stopped.'],
  ['a scene where something changes', 'The letter was still sealed. He broke it.'],
  ['interiority, free indirect', 'She could not believe he had said it, in front of everyone, and said nothing at all.'],
  ['no moral at the end', 'He locked the door and went home.'],
  ['sustained tension, short', 'The rope moved. She held it. It pulled.'],
  ['plain prose, no ornament', 'The truck came up the road at four. It stopped at the gate.'],
];

let PASS = 0;
let FAIL = 0;
function check(name, condition, detail = '') {
  if (condition) { PASS++; console.log(`  [PASS] ${name}`); }
  else { FAIL++; console.log(`  [FAIL] ${name}${detail ? ' — ' + detail : ''}`); }
}

console.log('=== every check must not fire on clean prose ===\n');

const broad = [];
for (const c of cfg.checks) {
  const hits = [];
  for (const [label, text] of CLEAN_PROSE) {
    const v = runCheck(c, text) || [];
    if (v.length) hits.push(`${label} (${v.length})`);
  }
  const n = hits.length;
  if (n > 0) {
    broad.push({ id: c.ruleId, n, hits });
    console.log(`  [FAIL] ${c.ruleId} fires on ${n}/${CLEAN_PROSE.length} clean samples`);
    for (const h of hits.slice(0, 4)) console.log(`           ${h}`);
  } else {
    console.log(`  [PASS] ${c.ruleId} fires on 0/${CLEAN_PROSE.length} clean samples`);
  }
}

console.log('');
check('no check fires on clean prose',
  broad.length === 0,
  `${broad.length} check(s) too broad: ${broad.map((b) => `${b.id} (${b.n})`).join(', ')}`);

console.log('\n  A check that is too broad is not a strict check. It is a check');
console.log('  that rewrites good prose. The plugin enforces these at runtime,');
console.log('  so the false-positive cost is paid on every good draft.');

console.log(`\n  passed ${PASS}, failed ${FAIL}`);
if (FAIL > 0) process.exit(1);
