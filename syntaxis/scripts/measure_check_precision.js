// Measure the PRECISION of the enforced checks against the real corpus.
//
// The old hardcoded checker had 28% precision (9 true vs 23 false
// positives across 32 flags). The pack-declared checks replaced it, but
// "replaced" is not "verified" -- and the plugin now ENFORCES these at
// runtime, so a false positive costs a needless rewrite of good prose.
//
// Precision here means: of the violations the checks report, how many
// did a human confirm? This script cannot adjudicate that. It CAN
// report the false-positive RATE of the noisiest checks by showing every
// match with its evidence, so a human can adjudicate the candidates.
//
// It also reports, per check, how often it fires -- a check that fires on
// 100% of real prose is almost certainly broken.

const fs = require('fs');
const path = require('path');
const ROOT = '/Users/brettgershon/.openclaw/workspace/projects/syntaxis';

const corpus = JSON.parse(fs.readFileSync('/tmp/corpus.json', 'utf8'));
const cfg = JSON.parse(
  fs.readFileSync(path.join(ROOT, 'packs/creative-prose/validation.json'), 'utf8'));
const { runCheck } = require(path.join(ROOT, 'scripts/ab_check_runner.js'));

const per = {};
let blocksWithAny = 0;

for (let i = 0; i < corpus.length; i++) {
  const text = corpus[i];
  let any = false;
  for (const c of cfg.checks) {
    const v = runCheck(c, text) || [];
    if (!v.length) continue;
    any = true;
    const id = c.ruleId || '(no ruleId)';
    per[id] = per[id] || { hits: 0, blocks: new Set(), samples: [] };
    per[id].hits += v.length;
    per[id].blocks.add(i);
    for (const x of v) {
      if (per[id].samples.length < 6) {
        const ev = (x.evidence || '').slice(0, 100);
        per[id].samples.push(`block ${i}: ${ev}`);
      }
    }
  }
  if (any) blocksWithAny++;
}

console.log(`  corpus blocks: ${corpus.length}`);
console.log(`  blocks flagged by at least one check: ${blocksWithAny} (${(100*blocksWithAny/corpus.length).toFixed(0)}%)`);
console.log('');
console.log('  per-check firing rate and evidence (a check that fires on nearly');
console.log('  every block is broken, not strict):');
const rows = Object.entries(per).sort((a,b) => b[1].blocks.size - a[1].blocks.size);
for (const [id, h] of rows) {
  const pct = (100*h.blocks.size/corpus.length).toFixed(0);
  console.log(`    ${String(h.blocks.size).padStart(2)}/${corpus.length} blocks (${pct.padStart(3)}%)  ${h.hits} hits  ${id}`);
  for (const s of h.samples.slice(0,3)) console.log(`            ${s}`);
}
if (!rows.length) console.log('    (no check fired on any block)');
