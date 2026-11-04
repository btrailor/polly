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
    try {
      re = new RegExp(c.pattern, (c.flags || 'g').includes('g') ? c.flags : c.flags + 'g');
    } catch (e) {
      console.log(`  [${c.ruleId}] INVALID PATTERN: ${e.message}`);
      continue;
    }
    let m;
    while ((m = re.exec(text)) !== null) {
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
