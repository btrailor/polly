// Reproduce the runaway loop in show_pattern_spans.js, BOUNDED.
//
// MEASURED 2026-11-03: running that script against the 36-block corpus
// wrote 1.3 GB to disk before it was killed, repeating one identical
// match forever. The guard in the script is:
//
//     if (m.index === re.lastIndex) re.lastIndex++;
//
// which is supposed to stop a zero-width match from matching at the
// same index forever. It evidently did not.
//
// This script runs the same loop with a hard iteration cap and reports
// WHICH check and WHICH text triggers it, so the root cause can be
// identified rather than guessed at.
//
// Usage: node scripts/diagnose_runaway_loop.js

const fs = require('fs');
const path = require('path');
const ROOT = '/Users/brettgershon/.openclaw/workspace/projects/syntaxis';

const corpus = JSON.parse(fs.readFileSync('/tmp/corpus.json', 'utf8'));
const cfg = JSON.parse(
  fs.readFileSync(path.join(ROOT, 'packs/creative-prose/validation.json'), 'utf8'));

const CAP = 200;

console.log(`  corpus: ${corpus.length} blocks, cap ${CAP} iterations per (block, check)\n`);

for (let i = 0; i < corpus.length; i++) {
  const text = corpus[i];
  for (const c of cfg.checks) {
    if (!c.pattern) continue;
    let re;
    try {
      re = new RegExp(c.pattern, (c.flags || 'g').includes('g') ? c.flags : c.flags + 'g');
    } catch (e) {
      console.log(`  [${c.ruleId}] INVALID PATTERN: ${e.message}`);
      continue;
    }
    let m;
    let n = 0;
    let lastIndexTrace = [];
    while ((m = re.exec(text)) !== null) {
      n++;
      if (n <= 3) lastIndexTrace.push(`[i=${m.index} len=${m[0].length} lastIndex=${re.lastIndex}]`);
      if (n >= CAP) {
        console.log(`  RUNAWAY: block ${i} check ${c.ruleId}`);
        console.log(`    pattern: ${c.pattern}`);
        console.log(`    flags:   ${c.flags || 'g'}`);
        console.log(`    first matches: ${lastIndexTrace.join(' ')}`);
        console.log(`    match[0] at cap: ${JSON.stringify(m[0].slice(0, 60))}`);
        console.log(`    m.index=${m.index} re.lastIndex=${re.lastIndex} equal=${m.index === re.lastIndex}`);
        console.log(`    zero-width match: ${m[0].length === 0}`);
        // Does the guard fire?
        const guardWouldFire = m.index === re.lastIndex;
        console.log(`    guard (m.index === re.lastIndex) would fire: ${guardWouldFire}`);
        // Does the match stay at the same index?
        const before = re.lastIndex;
        const m2 = re.exec(text);
        if (m2) {
          console.log(`    next match index: ${m2.index} (prev lastIndex ${before}) -> ` +
            `${m2.index === m.index ? 'SAME INDEX (infinite)' : 'advanced'}`);
        }
        process.exit(0);
      }
      if (m.index === re.lastIndex) re.lastIndex++;
    }
  }
}
console.log('  no runaway found under the cap');
