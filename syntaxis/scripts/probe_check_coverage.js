// Probe: does the runner actually exercise every declared check?
//
// The plugin reads packs/<pack>/validation.json and calls the runner's
// runCheck on each one. If a check throws, the plugin's catch returns []
// for it -- which means a check that crashes is a check that silently
// stops being enforced, while the plugin still logs "0 violations".
//
// That is the same failure class as the phantom check: the measurement
// looks fine and measures nothing.

const path = require('path');
const fs = require('fs');

const ROOT = '/Users/brettgershon/.openclaw/workspace/projects/syntaxis';
const PACK = process.argv[2] || 'creative-prose';

const cfg = JSON.parse(
  fs.readFileSync(path.join(ROOT, 'packs', PACK, 'validation.json'), 'utf8'));
const mod = require(path.join(ROOT, 'scripts', 'ab_check_runner.js'));

console.log(`  pack: ${PACK}`);
console.log(`  checks declared: ${cfg.checks.length}`);
console.log(`  runner exports runCheck: ${typeof mod.runCheck === 'function'}`);

// A sample with several rule-breaking things in it, so a working check
// has something to find.
const SAMPLE = [
  'She said angrily. He thought about it, little did he know.',
  'She chortled. She drawled the word.',
  'The rain fell. It was raining.',
].join(' ');

let ok = 0;
const broken = [];
const matched = [];
for (const c of cfg.checks) {
  try {
    const v = mod.runCheck(c, SAMPLE) || [];
    ok++;
    matched.push([c.ruleId, v.length]);
  } catch (e) {
    broken.push([c.ruleId, e.message]);
  }
}

console.log(`  runner handled without throwing: ${ok}/${cfg.checks.length}`);
if (broken.length) {
  console.log('  CHECKS THAT THROW (the plugin would silently skip these):');
  for (const [id, msg] of broken) console.log(`    ${id}: ${msg}`);
}
console.log('  per-check matches on the sample:');
for (const [id, n] of matched) console.log(`    ${n}  ${id}`);
