// Does the pack's own text trip the pack's own check?
//
// MEASURED 2026-11-04: the pack's self-consistency check already
// flagged R-character-interiority-thought-tags-thought as "TEACHES IT",
// with one affirmative hit:
//
//   "I can't believe he said that," she thought. (A QUOTED thought needs
//   its tag. The rule against thought tags applies to unquoted "she
//   thought," narration ...)
//
// The pack's own example text is matched by the pack's own check. And
// the plugin ENFORCES that check at runtime, so a draft that follows
// the pack's guidance gets told it broke a rule.
//
// This script measures that directly: run each declared check over the
// pack's own injected text, and report the hits that fall inside the
// pack's OWN EXAMPLES -- i.e. the places the pack teaches good
// practice. Those are false positives by definition, because the model
// is being shown the pattern to imitate.
//
// Usage: node scripts/audit_pack_text_self_trip.js

const fs = require('fs');
const path = require('path');
const ROOT = '/Users/brettgershon/.openclaw/workspace/projects/syntaxis';

const cfg = JSON.parse(
  fs.readFileSync(path.join(ROOT, 'packs/creative-prose/validation.json'), 'utf8'));
const { runCheck } = require(path.join(ROOT, 'scripts/ab_check_runner.js'));
const { SyntaxisRuntime } = require(path.join(ROOT, 'runtime/js/syntaxis-runtime.js'));

const injected = new SyntaxisRuntime(path.join(ROOT, 'packs/creative-prose')).load().inject();
console.log(`  injected pack text: ${injected.length} chars`);

const PATTERNS = ['prose-style', 'dialogue-craft', 'narrative-voice', 'pacing-tension',
  'scene-construction', 'thematic-resonance', 'character-interiority'];

let totalHits = 0;
for (const c of cfg.checks) {
  const v = runCheck(c, injected) || [];
  if (!v.length) continue;
  totalHits += v.length;
  console.log(`\n  ${c.ruleId}: ${v.length} hit(s) IN THE PACK'S OWN TEXT`);
  // Show the context of each hit.
  let re;
  try {
    const flags = c.flags || 'g';
    re = new RegExp(c.pattern, flags.includes('g') ? flags : flags + 'g');
  } catch (e) { re = null; }
  if (re) {
    let shown = 0;
    while (shown < 3) {
      const m = re.exec(injected);
      if (!m) break;
      const start = Math.max(0, m.index - 130);
      const ctx = injected.slice(start, m.index + m[0].length + 130).replace(/\s+/g, ' ');
      console.log(`     ...${ctx}...`);
      shown++;
      if (m.index === re.lastIndex) re.lastIndex++;
    }
  }
}

console.log(`\n  total hits of the pack's checks against the pack's own text: ${totalHits}`);
console.log('');
console.log('  A hit here is not automatically a bug: the pack NAMES what to');
console.log('  avoid, so a prohibition sentence will contain the pattern. The');
console.log('  bug is a hit inside an EXAMPLE the pack offers as good practice');
console.log('  -- there the model is being shown the pattern to imitate.');
