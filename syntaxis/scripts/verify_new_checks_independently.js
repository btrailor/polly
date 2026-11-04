// INDEPENDENT verification of newly added checks.
//
// This is deliberately NOT the lane's own measurement script. The point
// is to measure the same thing by a different route, so a bug in the
// lane's tooling cannot make a bad check look good.
//
// For each new check, over the 36-block real corpus:
//   - how many blocks does it fire on
//   - the matched spans, so each one can be adjudicated by reading
//
// A check that fires on nothing is worthless. A check that fires on
// almost everything is wrong -- and the plugin ENFORCES these at
// runtime, so a false positive makes the model rewrite good prose.
//
// Usage: node scripts/verify_new_checks_independently.js [ruleId ...]

const fs = require('fs');
const path = require('path');
const ROOT = '/Users/brettgershon/.openclaw/workspace/projects/syntaxis';

const corpus = JSON.parse(fs.readFileSync('/tmp/corpus.json', 'utf8'));
const cfg = JSON.parse(
  fs.readFileSync(path.join(ROOT, 'packs/creative-prose/validation.json'), 'utf8'));
const { runCheck } = require(path.join(ROOT, 'scripts/ab_check_runner.js'));

const want = process.argv.slice(2);
const targets = cfg.checks.filter((c) => !want.length || want.includes(c.ruleId));

console.log(`  corpus: ${corpus.length} blocks | checking ${targets.length} check(s)\n`);

let totalHits = 0;
let totalBlocks = 0;

for (const c of targets) {
  const blocks = new Set();
  const spans = [];
  for (let i = 0; i < corpus.length; i++) {
    const v = runCheck(c, corpus[i]) || [];
    if (!v.length) continue;
    blocks.add(i);
    for (const x of v) spans.push({ i, ev: (x.evidence || '').slice(0, 80) });
  }
  totalHits += spans.length;
  totalBlocks += blocks.size;

  const pct = ((100 * blocks.size) / corpus.length).toFixed(0);
  console.log(`  ${c.ruleId}`);
  console.log(`     ${blocks.size}/${corpus.length} blocks (${pct}%), ${spans.length} hits`);

  // Show the matched text for each hit, so it can be adjudicated.
  let re = null;
  try {
    const flags = c.flags || 'g';
    re = new RegExp(c.pattern, flags.includes('g') ? flags : flags + 'g');
  } catch (e) { re = null; }
  if (re) {
    for (const s of spans.slice(0, 6)) {
      const text = corpus[s.i];
      re.lastIndex = 0;
      let m = re.exec(text);
      let shown = null;
      while (m !== null) {
        if (m[0].length > 0) { shown = m[0]; break; }
        if (m.index === re.lastIndex) re.lastIndex++;
        m = re.exec(text);
      }
      console.log(`       block ${s.i}: ${shown ? JSON.stringify(shown.slice(0, 70)) : '(no span found)'}`);
    }
  }
  if (spans.length > 6) console.log(`       ... and ${spans.length - 6} more`);
  console.log();
}

console.log(`  TOTAL: ${totalBlocks} block-hits, ${totalHits} violations across ${targets.length} check(s)`);
