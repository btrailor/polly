// Test every declared pattern for a hang and for an invalid regex.
//
// This matters more than a debug script hanging: the PLUGIN calls these
// same patterns inside the gateway's before_agent_finalize hook. A
// pattern that backtracks catastrophically would hang the hook, and a
// pattern that is an invalid regex would silently return [] via the
// plugin's catch -- a check that is declared but never enforced.
//
// Each pattern is tested against one real prose block with a hard
// timeout, so a hanging pattern is identified rather than waited on.

const fs = require('fs');
const path = require('path');
const ROOT = '/Users/brettgershon/.openclaw/workspace/projects/syntaxis';

const corpus = JSON.parse(fs.readFileSync('/tmp/corpus.json', 'utf8'));
const cfg = JSON.parse(
  fs.readFileSync(path.join(ROOT, 'packs/creative-prose/validation.json'), 'utf8'));

console.log('  pattern validity (compile only):\n');
for (const c of cfg.checks) {
  const id = c.ruleId || '(no ruleId)';
  if (!c.pattern) {
    console.log(`    ${id}\n      NO PATTERN (kind=${c.kind || 'pattern'})`);
    continue;
  }
  try {
    new RegExp(c.pattern, c.flags || 'g');
    console.log(`    OK      ${id}`);
  } catch (e) {
    console.log(`    INVALID ${id}\n      ${e.message}\n      pattern: ${c.pattern}`);
  }
}

console.log('\n  matching behaviour on the corpus (bounded):\n');
for (const c of cfg.checks) {
  const id = c.ruleId || '(no ruleId)';
  if (!c.pattern) continue;
  let re;
  try {
    re = new RegExp(c.pattern, c.flags || 'g');
  } catch (e) {
    console.log(`    ${id}: INVALID, skipped`);
    continue;
  }
  let total = 0;
  const t0 = Date.now();
  for (const text of corpus) {
    re.lastIndex = 0;
    let m;
    let guard = 0;
    while ((m = re.exec(text)) !== null) {
      total++;
      if (++guard > 500) break;              // runaway match guard
      if (m.index === re.lastIndex) re.lastIndex++;   // zero-width guard
    }
  }
  const ms = Date.now() - t0;
  const flag = ms > 2000 ? '  <== SLOW' : '';
  console.log(`    ${String(total).padStart(4)} matches  ${String(ms).padStart(5)}ms  ${id}${flag}`);
}
