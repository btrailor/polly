// Feasibility: can the A/B compare a historical pack against the current one?
//
// THE GAP THIS ADDRESSES (from the 2026-11-03 audit, section 7):
//   "The bare arm is not a control for everything. It never sees the rules,
//    so it measures only what a model does unprompted. A stricter comparison
//    would be pack-vs-pack: the pre-fix pack against the post-fix pack."
//
// A pack-vs-pack comparison needs, for each historical pack version:
//   - the pack's own injected text (from its patterns)
//   - the CURRENT prompts and checks (so both arms answer the same question
//     and are scored by the same ruler)
//
// The historical versions have no validation.json - the prompts only arrived
// with 7662acd ("Make the A/B runner pack-agnostic"). So the harness copies
// the current validation.json into each historical pack dir. That is exactly
// right for this comparison: the ARM is the pack text; the PROMPTS and the
// CHECKS must be identical across arms.
//
// This script measures the injected text only. No model, no GPU.
//
// Usage: node scripts/pack_vs_pack_feasibility.js

const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');

const ROOT = '/Users/brettgershon/.openclaw/workspace/projects/syntaxis';
const REPO = '/Users/brettgershon/.openclaw/workspace/projects';
const { SyntaxisRuntime } = require(path.join(ROOT, 'runtime/js/syntaxis-runtime.js'));

const VERSIONS = [
  ['868a55d', 'baseline (pack onboarded)'],
  ['44cdb89', 'after the adverb regression fix'],
  ['fef4015', 'after the guidance fix'],
  ['a71d2a8', 'after the entry rename'],
];

const CURRENT = path.join(ROOT, 'packs/creative-prose');

function injectedText(packDir) {
  const rt = new SyntaxisRuntime(packDir).load();
  return rt.inject();
}

console.log('  injected text per pack version (the ARM that would differ)\n');

const rows = [];
for (const [sha, label] of VERSIONS) {
  const dir = `/tmp/packver/${sha}/syntaxis/packs/creative-prose`;
  if (!fs.existsSync(path.join(dir, 'pack.json'))) {
    console.log(`  ${sha}: NOT EXTRACTED - skipping`);
    continue;
  }
  // Give it the current prompts + checks, so both arms answer the same
  // question and are scored by the same ruler.
  fs.copyFileSync(path.join(CURRENT, 'validation.json'), path.join(dir, 'validation.json'));
  let text;
  try {
    text = injectedText(dir);
  } catch (e) {
    console.log(`  ${sha}: INJECT FAILED - ${e.message}`);
    continue;
  }
  rows.push({ sha, label, chars: text.length, dir, text });
  console.log(`  ${sha}  ${String(text.length).padStart(6)} chars  ${label}`);
}

// The current pack, for the diff.
const curText = injectedText(CURRENT);
console.log(`  HEAD    ${String(curText.length).padStart(6)} chars  current pack`);

console.log('\n  can a historical pack be loaded by the A/B runner as-is?');
for (const r of rows) {
  const hasVal = fs.existsSync(path.join(r.dir, 'validation.json'));
  const hasRules = fs.existsSync(path.join(r.dir, 'rules.json'));
  console.log(`  ${r.sha}: validation.json ${hasVal ? 'yes' : 'NO'}   rules.json ${hasRules ? 'yes' : 'NO (copied? see note)'}`);
}

console.log('\n  the rules.json question matters:');
console.log('    the pack-vs-pack arms differ in INJECTED TEXT. The rule ids and');
console.log('    the checks come from the CURRENT pack, so the same ruler scores');
console.log('    both arms. But a historical pack may state rules the current one');
console.log('    does not, or word them differently, so a check written against');
console.log('    the current wording may miss a historical violation.');
const curRules = JSON.parse(fs.readFileSync(path.join(CURRENT, 'rules.json'), 'utf8'));
const curList = curRules.rules ? curRules.rules : Object.values(curRules.rules || {});
console.log(`    current pack declares ${curList.length} rules; a historical pack may declare a different set.`);

console.log('\n  what a pack-vs-pack run would cost:');
console.log(`    13 prompts x 2 arms x ~${Math.round(1400 / 13)}s/prompt ≈ ${Math.round((13 * 2 * 1400 / 13) / 60)} minutes per comparison,`);
console.log('    on the same local GPU the A/B already uses.');

console.log('\n  NEXT STEP (not run here - it needs the GPU, which the coverage');
console.log('  lane is using):');
console.log(`    node scripts/run-ab-validation.js --pack ${rows[0] ? rows[0].dir : CURRENT} --report /tmp/packvs/<sha>.md`);
console.log('    then score both arms with the SAME current checks.');
