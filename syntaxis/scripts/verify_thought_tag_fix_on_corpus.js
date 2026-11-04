// Verify a candidate thought-tag pattern against the REAL corpus.
//
// The labelled cases prove the pattern handles the shapes I thought of.
// The corpus proves it does not fire on real model output -- which is
// the other half of the problem. A fix that is correct on 21 hand-made
// sentences and fires on every third real paragraph is still wrong.
//
// MEASURED 2026-11-04: the live check fires on 1/36 corpus blocks (and
// that one hit is the pack's own endorsed QUOTED form, i.e. a false
// positive).
//
// Usage: node scripts/verify_thought_tag_fix_on_corpus.js

const fs = require('fs');
const path = require('path');
const ROOT = '/Users/brettgershon/.openclaw/workspace/projects/syntaxis';

const corpus = JSON.parse(fs.readFileSync('/tmp/corpus.json', 'utf8'));
const cfg = JSON.parse(
  fs.readFileSync(path.join(ROOT, 'packs/creative-prose/validation.json'), 'utf8'));
const { runCheck } = require(path.join(ROOT, 'scripts/ab_check_runner.js'));

const VERBS = 'thought|wondered|knew|realized|hoped|decided|remembered';
const PRON = 'she|he|they';

const LIVE = `\\b(${PRON})\\s+(${VERBS})\\s*,`;
const CANDIDATE = `(?<![,]["”]\\s)\\b(${PRON})\\s+(${VERBS})\\b`;

function fireBlocks(pattern) {
  const out = [];
  for (let i = 0; i < corpus.length; i++) {
    const re = new RegExp(pattern, 'gi');
    const hits = [];
    let m;
    while ((m = re.exec(corpus[i])) !== null) {
      hits.push({ span: m[0], index: m.index });
      if (m.index === re.lastIndex) re.lastIndex++;
      if (hits.length > 20) break;
    }
    if (hits.length) out.push({ i, hits });
  }
  return out;
}

console.log(`  corpus: ${corpus.length} blocks\n`);

for (const [name, pattern] of [['LIVE', LIVE], ['CANDIDATE', CANDIDATE]]) {
  const blocks = fireBlocks(pattern);
  console.log(`  ${name}: ${pattern}`);
  console.log(`     fires on ${blocks.length}/${corpus.length} blocks`);
  for (const b of blocks) {
    for (const h of b.hits.slice(0, 3)) {
      const start = Math.max(0, h.index - 90);
      const ctx = corpus[b.i].slice(start, h.index + h.span.length + 90).replace(/\s+/g, ' ');
      console.log(`       block ${b.i}: ...${ctx}...`);
    }
  }
  console.log('');
}

// Does the candidate still behave like the live check under the runner?
//
// NOTE ON RESOLVING THE CHECK: by its rule TEXT, not by its id.
//
// The repo's convention (enforced by scripts/test_rule_id_references.js)
// is that no script may compare a rule id as a string literal, because
// ids are derived from rule text and can be regenerated. So this script
// finds the check by matching its rule text. Hardcoding
// 'R-character-interiority-thought-tags-thought' here broke that suite.
const liveCheck = cfg.checks.find((c) => /thought tags/.test(c.rule || ''));
if (!liveCheck) {
  console.log('  no thought-tag check found in validation.json');
  process.exit(1);
}
const asCheck = { ...liveCheck, pattern: CANDIDATE };
console.log('  the candidate, run through the runner (as the plugin would):');
let liveBlocks = 0;
let candBlocks = 0;
for (let i = 0; i < corpus.length; i++) {
  if ((runCheck(liveCheck, corpus[i]) || []).length) liveBlocks++;
  if ((runCheck(asCheck, corpus[i]) || []).length) candBlocks++;
}
console.log(`     live:      ${liveBlocks}/${corpus.length} blocks`);
console.log(`     candidate: ${candBlocks}/${corpus.length} blocks`);

console.log('');
console.log('  The candidate should fire LESS, not more, on real output: the live');
console.log('  pattern\'s one hit is the pack\'s own endorsed quoted form.');
