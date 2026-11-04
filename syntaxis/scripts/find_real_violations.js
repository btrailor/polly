// Find which pack rules actually broke in the real 13-prompt corpus.
//
// The method that works for raising coverage: produce real output, read
// it, write the check against what actually broke. A check written
// against imagined prose fires on nothing.
//
// This reads the real corpus, runs the declared checks, and reports
// which rules broke. It does NOT guess at new checks -- it reports
// what the corpus says, so the next check is written against evidence.

const fs = require('fs');
const path = require('path');
const ROOT = '/Users/brettgershon/.openclaw/workspace/projects/syntaxis';

const corpus = JSON.parse(fs.readFileSync('/tmp/corpus.json', 'utf8'));
const cfg = JSON.parse(
  fs.readFileSync(path.join(ROOT, 'packs/creative-prose/validation.json'), 'utf8'));
const { runCheck } = require(path.join(ROOT, 'scripts/ab_check_runner.js'));

console.log(`  corpus: ${corpus.length} real prose blocks`);

const hits = {};
for (const text of corpus) {
  for (const c of cfg.checks) {
    const v = runCheck(c, text) || [];
    if (v.length) {
      const id = c.ruleId || '(no ruleId)';
      hits[id] = hits[id] || { count: 0, evidence: [] };
      hits[id].count += v.length;
      for (const x of v.slice(0, 2)) {
        hits[id].evidence.push((x.evidence || '').slice(0, 90));
      }
    }
  }
}

console.log('  rules that broke in the real corpus:');
const rows = Object.entries(hits).sort((a, b) => b[1].count - a[1].count);
for (const [id, h] of rows) {
  console.log(`    ${String(h.count).padStart(3)}  ${id}`);
  for (const e of h.evidence.slice(0, 2)) console.log(`           ${e}`);
}
if (!rows.length) console.log('    (none)');
