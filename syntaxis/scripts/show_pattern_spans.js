// Extract the exact matched spans, so each violation can be adjudicated.
//
// The runner reports a generic evidence string, which tells you a check
// fired but not whether it fired CORRECTLY. The plugin now enforces
// these checks at runtime, so each false positive costs a rewrite of
// good prose. Adjudication requires seeing the matched text.
//
// This re-runs each check's own pattern against the corpus and prints
// the matched span with its surrounding line.

const fs = require('fs');
const path = require('path');
const ROOT = '/Users/brettgershon/.openclaw/workspace/projects/syntaxis';

const corpus = JSON.parse(fs.readFileSync('/tmp/corpus.json', 'utf8'));
const cfg = JSON.parse(
  fs.readFileSync(path.join(ROOT, 'packs/creative-prose/validation.json'), 'utf8'));

console.log('  the declared checks, with their patterns:\n');
for (const c of cfg.checks) {
  console.log(`  ${c.ruleId}`);
  console.log(`     kind:    ${c.kind || 'pattern'}`);
  console.log(`     pattern: ${c.pattern}`);
  console.log(`     flags:   ${c.flags || 'g'}`);
  if (c.limit !== undefined) console.log(`     limit:   ${c.limit}`);
  if (c.scope) console.log(`     scope:   ${c.scope}`);
  console.log('');
}

// Now the matched spans.
console.log('  ===== MATCHED SPANS IN THE REAL CORPUS =====');
for (let i = 0; i < corpus.length; i++) {
  const text = corpus[i];
  for (const c of cfg.checks) {
    if (!c.pattern) continue;
    let re;
    // THE FLAGS BUG.
    //
    // MEASURED 2026-11-03: this script wrote 1.3 GB to disk before it
    // was killed, repeating one identical match forever.
    //
    // The cause was this line:
    //
    //   new RegExp(c.pattern, (c.flags || 'g').includes('g') ? c.flags : c.flags + 'g')
    //
    // When a check has NO `flags` key (R-prose-style-stack-adjectives
    // does not), `c.flags` is undefined. The ternary's TEST is
    // `(c.flags || 'g').includes('g')` -> 'g'.includes('g') -> true,
    // so it takes the TRUE branch, which yields `c.flags` -- undefined.
    // So the regex was built with NO flags: NOT global.
    //
    // A non-global regex ignores `lastIndex` on every exec, so it
    // restarts from index 0 and returns the same match forever. The
    // existing guard could not catch it:
    //
    //   if (m.index === re.lastIndex) re.lastIndex++;
    //
    // because with a non-global regex `re.lastIndex` stays 0 while
    // `m.index` is 2361, so the guard never fires.
    //
    // The fix is to NORMALISE THE FLAGS ONCE and use the same value for
    // both the test and the construction. Plus a hard iteration cap, so
    // no future regex mistake can write gigabytes again.
    //
    // NOTE: scripts/ab_check_runner.js does NOT have this bug -- it uses
    // `check.flags || 'g'` directly as the flags value, so a check with
    // no flags key still gets a global regex. The runner is safe; only
    // this display script was affected.
    const flags = c.flags || 'g';
    try {
      re = new RegExp(c.pattern, flags.includes('g') ? flags : flags + 'g');
    } catch (e) {
      console.log(`  [${c.ruleId}] INVALID PATTERN: ${e.message}`);
      continue;
    }
    let m;
    let iterations = 0;
    const MAX_ITERATIONS = 5000;
    while ((m = re.exec(text)) !== null) {
      if (++iterations > MAX_ITERATIONS) {
        console.log(`  [${c.ruleId}] STOPPED at ${MAX_ITERATIONS} iterations (guard)`);
        break;
      }
      const span = m[0];
      const idx = m.index;
      const ctx = text.slice(Math.max(0, idx - 70), idx + span.length + 70).replace(/\n/g, ' ');
      console.log(`\n  block ${i}  [${c.ruleId}]`);
      console.log(`    matched: "${span}"`);
      console.log(`    context: ...${ctx}...`);
      if (m.index === re.lastIndex) re.lastIndex++;
    }
  }
}
