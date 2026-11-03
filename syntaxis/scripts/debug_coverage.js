#!/usr/bin/env node
'use strict';
const fs = require('fs');
const path = require('path');
const SYN = '/Users/brettgershon/.openclaw/workspace/projects/syntaxis';
const PACK_DIR = path.join(SYN, 'packs', 'creative-prose');
const { SyntaxisRuntime } = require(path.join(SYN, 'runtime', 'js', 'syntaxis-runtime'));
const injected = new SyntaxisRuntime(PACK_DIR).load().inject();

const doNots = [];
for (const line of injected.split('\n')) {
  if (/DO NOT\s+/i.test(line)) doNots.push(line.trim().replace(/^[-\s]+/, ''));
}
const checks = JSON.parse(fs.readFileSync(path.join(PACK_DIR, 'validation.json'), 'utf8')).checks;

console.log('  EXACT DIFF for the 4 misses:');
console.log('');
for (const c of checks) {
  const cr = (c.rule || '').trim();
  if (doNots.some((d) => d.startsWith(cr) || d === cr)) continue;
  console.log(`  CHECK: ${JSON.stringify(cr)}`);
  // find best fuzzy match by first 40 chars
  let best = null, bestN = 0;
  for (const d of doNots) {
    let n = 0;
    while (n < Math.min(d.length, cr.length) && d[n] === cr[n]) n++;
    if (n > bestN) { bestN = n; best = d; }
  }
  console.log(`  PACK : ${JSON.stringify(best)}`);
  console.log(`  common prefix: ${bestN} chars`);
  if (best && bestN >= 25) {
    console.log(`  check-tail: ${JSON.stringify(cr.slice(bestN, bestN + 30))}`);
    console.log(`  pack-tail : ${JSON.stringify(best.slice(bestN, bestN + 30))}`);
  }
  console.log('');
}
