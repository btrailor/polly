// Is the new "interior monologue" check too broad?
//
// The pack's own self-consistency check flagged the new check
// R-character-interiority-write-interior-monologue with an affirmative
// hit on the PACK'S OWN TEXT:
//
//   "embodied" in "theme that drives a character's decision is embodied"
//
// The rule is "DO NOT write interior monologue that sounds like the
// author's essay". The pattern is:
//
//   \b(represented|symbolized|stood for|embodied|signified)\b
//
// The question this script answers: can this pattern distinguish
// interior monologue from ORDINARY NARRATION?
//
// If it cannot, then any prose that uses these ordinary abstract verbs
// -- in narration, in description, in anything -- gets flagged, and the
// plugin will demand a revision of good prose. That matters, because
// the plugin ENFORCES these checks at runtime.
//
// Usage: node scripts/audit_check_breadth.js <ruleId>

const fs = require('fs');
const path = require('path');
const ROOT = '/Users/brettgershon/.openclaw/workspace/projects/syntaxis';

const ruleId = process.argv[2];
if (!ruleId) {
  console.log('  usage: node scripts/audit_check_breadth.js <ruleId>');
  process.exit(1);
}

const corpus = JSON.parse(fs.readFileSync('/tmp/corpus.json', 'utf8'));
const cfg = JSON.parse(
  fs.readFileSync(path.join(ROOT, 'packs/creative-prose/validation.json'), 'utf8'));
const { runCheck } = require(path.join(ROOT, 'scripts/ab_check_runner.js'));

const c = cfg.checks.find((x) => x.ruleId === ruleId);
if (!c) {
  console.log(`  no check with ruleId ${ruleId}`);
  process.exit(1);
}

console.log(`  ${ruleId}`);
console.log(`    pattern: ${c.pattern}`);
console.log(`    limit:   ${c.limit === undefined ? '(none)' : c.limit}`);
console.log(`    rule:    ${c.rule}`);
console.log('');

// PROSE THAT DOES NOT VIOLATE THE RULE. Each of these is ordinary,
// good prose that happens to use an abstract verb -- none of it is a
// character's interior monologue.
const CLEAN_PROSE = [
  ['narration about theme', 'The town embodied a century of defiance, and the story embodied it too.'],
  ['narration, ordinary', 'The letter represented everything they had failed to say.'],
  ['narration, object', 'The old bridge symbolized the boundary between the two districts.'],
  ['narration, past tense', 'She had signified more than a treaty to everyone at the table.'],
  ['narration, present', 'The garden stood for the family\'s patience, and everyone knew it.'],
  ['description', 'The old courthouse stood for a hundred years, its stones holding the weather.'],
  ['dialogue', '"It represented everything," she said. "That is not nothing."'],
];

console.log('  ordinary prose that does NOT violate the rule:');
let falsePos = 0;
for (const [label, text] of CLEAN_PROSE) {
  const v = runCheck(c, text) || [];
  const fired = v.length > 0;
  if (fired) falsePos++;
  console.log(`    ${fired ? 'FIRES ' : 'ok    '} ${label}: ${JSON.stringify(text.slice(0, 62))}`);
}
console.log('');
console.log(`  FALSE POSITIVES on clean prose: ${falsePos}/${CLEAN_PROSE.length}`);

// And the prose that SHOULD fire.
const VIOLATING = [
  ['essay-style interior monologue', 'The moment stood for everything I had failed to become.'],
];
console.log('');
console.log('  prose that SHOULD fire:');
for (const [label, text] of VIOLATING) {
  const v = runCheck(c, text) || [];
  console.log(`    ${v.length ? 'FIRES ' : 'ok    '} ${label}`);
}

// And the corpus.
console.log('');
let blocks = 0;
for (const text of corpus) {
  if ((runCheck(c, text) || []).length) blocks++;
}
console.log(`  corpus: fires on ${blocks}/${corpus.length} blocks`);
