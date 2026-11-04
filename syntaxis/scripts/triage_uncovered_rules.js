// Triage the uncovered rules: is there anything to write a check against?
//
// MEASURED 2026-11-04: coverage was raised from 12/38 to 13/38. The
// open question has always been the other 25 rules, and the standing
// assumption was that "most of them are not mechanically checkable".
//
// That assumption was never measured. So this measures the part that IS
// objective:
//
//   FOR EACH UNCOVERED RULE, DOES THE REAL CORPUS CONTAIN ANY MATERIAL
//   THAT LOOKS LIKE A VIOLATION OF IT?
//
// If a rule was never broken in 36 real prose blocks, then there is
// nothing to write a check against, and no check for it could ever be
// validated. That is not a judgement about the rule -- it is a fact
// about the evidence available.
//
// The judgement (is the rule mechanically checkable in principle?) is
// recorded alongside, and it IS a judgement. This script separates the
// two deliberately: the measured column and the judged column must not
// be confused.
//
// RESOLVING RULES BY TEXT, NOT BY ID. The repo's convention (enforced
// by scripts/test_rule_id_references.js) is that no script may compare
// a rule id as a string literal, because ids are derived from rule text
// and can be regenerated. So each entry below is keyed by a distinctive
// phrase of the rule's own text, and the id is resolved from
// packs/creative-prose/rules.json at runtime.
//
// Usage: node scripts/triage_uncovered_rules.js

const fs = require('fs');
const path = require('path');
const ROOT = '/Users/brettgershon/.openclaw/workspace/projects/syntaxis';

const corpus = fs.existsSync('/tmp/corpus.json')
  ? JSON.parse(fs.readFileSync('/tmp/corpus.json', 'utf8')) : [];

const rulesRaw = JSON.parse(
  fs.readFileSync(path.join(ROOT, 'packs/creative-prose/rules.json'), 'utf8'));
const ruleList = rulesRaw.rules ? rulesRaw.rules : Object.values(rulesRaw.rules);
const validation = JSON.parse(
  fs.readFileSync(path.join(ROOT, 'packs/creative-prose/validation.json'), 'utf8'));

/**
 * For each uncovered rule:
 *   textMatch - a distinctive phrase of the rule's own TEXT (not its id)
 *   vocab     - salient terms; a hit is candidate material, not a violation
 *   judged    - can a regex see it at all? 'mechanical' | 'mixed' | 'reader'
 *   why       - the reason for the judgement
 */
const RULES = [
  {
    textMatch: 'give every character the same interior depth',
    vocab: ['thought', 'felt', 'realized', 'knew'],
    judged: 'reader',
    why: 'compares the INTERIOR DEPTH of two characters. A regex cannot measure depth, only the presence of an interiority marker. Needs a reader.',
  },
  {
    textMatch: 'let interiority stall the scene',
    vocab: ['thought', 'wondered', 'considered'],
    judged: 'reader',
    why: 'about a RATIO: how much of the scene is interiority vs action. Needs a reader.',
  },
  {
    textMatch: 'interior monologue that sounds like the author',
    vocab: ['represented', 'symbolized', 'stood for', 'embodied', 'signified'],
    judged: 'reader',
    why: 'MEASURED: a candidate pattern fired on 7/19 clean-prose samples -- ordinary narration. The rule is about whether the monologue sounds like the author, which is a judgement about register.',
  },
  {
    textMatch: 'let every character sound the same',
    vocab: ['said', 'asked', 'replied'],
    judged: 'reader',
    why: 'compares TWO speakers across a scene. Needs a reader.',
  },
  {
    textMatch: 'resolve tension with a speech',
    vocab: ['and that was', 'finally', 'at last'],
    judged: 'mixed',
    why: 'has a weak signal -- a resolution phrase. But the rule is about a SPEECH resolving tension, and speeches are open-ended. A check would fire on innocent finality.',
  },
  {
    textMatch: 'head-hop within a scene',
    vocab: ['she', 'he'],
    judged: 'reader',
    why: 'head-hopping is detectable only by tracking whose consciousness a sentence is in. Needs a reader.',
  },
  {
    textMatch: 'confuse authorial voice with character voice',
    vocab: ['she', 'he'],
    judged: 'reader',
    why: 'about WHOSE VOICE the narration wears. Needs a reader.',
  },
  {
    textMatch: 'begin with one voice and shift to another',
    vocab: ['she', 'he'],
    judged: 'reader',
    why: 'a shift BETWEEN two voices within a scene. Needs a reader.',
  },
  {
    textMatch: 'narrate what the viewpoint character cannot perceive',
    vocab: ['she', 'he'],
    judged: 'reader',
    why: 'about what the POV character cannot perceive. Needs a reader.',
  },
  {
    textMatch: 'sustain high tension for too long',
    vocab: [],
    judged: 'reader',
    why: 'about DURATION of tension across a scene. Needs a reader.',
  },
  {
    textMatch: 'reveal everything in summary',
    vocab: ['A few days later', 'Weeks later', 'Months later', 'A year later'],
    judged: 'mixed',
    why: 'MEASURED: a candidate fired on 1/19 clean samples -- a time-skip that was not a reveal. The rule is about whether the SKIP reveals something. Needs a reader for the reveal part.',
  },
  {
    textMatch: 'pad with low-tension scenes',
    vocab: [],
    judged: 'reader',
    why: 'about whether a scene develops anything. Needs a reader.',
  },
  {
    textMatch: 'end chapters on resolution unless',
    vocab: [],
    judged: 'reader',
    why: 'depends on CHAPTER boundaries, which the corpus does not carry.',
  },
  {
    textMatch: 'confuse mystery with tension',
    vocab: ['suddenly', 'mysterious'],
    judged: 'reader',
    why: 'about whether the reader UNDERSTANDS. Needs a reader.',
  },
  {
    textMatch: 'describe everything',
    vocab: ['the', 'a', 'of'],
    judged: 'reader',
    why: 'about SELECTION -- too much detail is a judgement about what matters. Needs a reader.',
  },
  {
    textMatch: 'use metaphor as decoration',
    vocab: ['like', 'as if', 'as though'],
    judged: 'mixed',
    why: 'a metaphor is detectable by shape ("like a", "as if a"), but whether it ILLUMINATES is a judgement. A check can find candidates, not decide.',
  },
  {
    textMatch: 'confuse ornate prose with good prose',
    vocab: ['ephemeral', 'disjointed', 'haunting', 'mournful', 'ethereal', 'luminous'],
    judged: 'mechanical',
    why: 'ADDED 2026-11-04 as a CLUSTER (max-count, limit 1). 0/19 clean-prose false positives, 2/36 corpus blocks, 0 hits in the pack\'s own text.',
  },
  {
    textMatch: 'Vary your opening technique across scenes',
    vocab: [],
    judged: 'reader',
    why: 'compares openings ACROSS scenes. Needs a reader.',
  },
  {
    textMatch: 'repeat the same closing image pattern',
    vocab: ['silence', 'watching', 'waiting'],
    judged: 'reader',
    why: 'compares closings ACROSS scenes. Needs a reader.',
  },
  {
    textMatch: 'write a scene where nothing changes',
    vocab: [],
    judged: 'reader',
    why: 'about whether anything CHANGED. Needs a reader.',
  },
  {
    textMatch: "resolve a scene's tension with convenience",
    vocab: ['coincidence', 'suddenly', 'unexpectedly'],
    judged: 'mixed',
    why: 'a convenience-resolution has surface markers, but whether a resolution is a COINCIDENCE is a judgement about intent.',
  },
  {
    textMatch: 'let every scene end at the same emotional pitch',
    vocab: [],
    judged: 'reader',
    why: 'about emotional PITCH across scenes. Needs a reader.',
  },
  {
    textMatch: 'confuse dialogue with scene',
    vocab: ['said', 'asked'],
    judged: 'reader',
    why: 'about whether a conversation has a TURN. Needs a reader.',
  },
  {
    textMatch: 'use symbols that only mean one thing',
    vocab: [],
    judged: 'reader',
    why: 'about whether a symbol has ONE meaning or SEVERAL. Needs a reader.',
  },
  {
    textMatch: "impose theme on a story that doesn't earn it",
    vocab: [],
    judged: 'reader',
    why: 'about whether the theme is EARNED by the plot. Needs a reader.',
  },
  {
    textMatch: 'confuse coincidence with resonance',
    vocab: ['again', 'once more', 'the same'],
    judged: 'reader',
    why: 'recurrence is detectable; whether the recurrence carries TRANSFORMED MEANING is a judgement. Needs a reader.',
  },
];

// Resolve each entry to its rule by TEXT.
const byText = (needle) => {
  const n = needle.toLowerCase();
  return ruleList.find((r) => (r.text || '').toLowerCase().includes(n));
};

console.log(`  corpus: ${corpus.length} real prose blocks`);
console.log(`  rules in the pack: ${ruleList.length}`);
console.log(`  checks declared: ${validation.checks.length}\n`);

const covered = new Set(validation.checks.map((c) => c.ruleId));

let mechanical = 0;
let mixed = 0;
let reader = 0;
let withMaterial = 0;
let unresolved = 0;

for (const r of RULES) {
  const rule = byText(r.textMatch);
  if (!rule) {
    console.log(`  [UNRESOLVED] no rule whose text contains "${r.textMatch}"`);
    unresolved++;
    continue;
  }
  const isCovered = covered.has(rule.id);
  if (isCovered) {
    // Already covered -- the judgement column still applies, but the
    // "material" question does not.
    console.log(`  ${rule.id}  [ALREADY COVERED]`);
  }

  const lower = corpus.map((t) => t.toLowerCase());
  const hits = [];
  for (const v of r.vocab) {
    let n = 0;
    for (let i = 0; i < lower.length; i++) {
      if (lower[i].includes(v.toLowerCase())) n++;
    }
    if (n) hits.push(`${v}(${n})`);
  }
  if (hits.length) withMaterial++;

  if (r.judged === 'mechanical') mechanical++;
  else if (r.judged === 'mixed') mixed++;
  else reader++;

  console.log(`  ${rule.id}${isCovered ? '  [already covered]' : ''}`);
  console.log(`     material in corpus: ${hits.length ? hits.join(' ') : '(none)'}`);
  console.log(`     judged: ${r.judged} — ${r.why}`);
  console.log('');
}

console.log('  SUMMARY\n');
console.log(`     mechanically checkable:        ${mechanical}`);
console.log(`     mixed (candidates only):       ${mixed}`);
console.log(`     needs a reader:                ${reader}`);
console.log(`     rules with corpus material:     ${withMaterial}/${RULES.length}`);
if (unresolved) console.log(`     UNRESOLVED (no rule matched):    ${unresolved}`);
console.log('');
console.log('  THE HONEST CEILING. A rule that is "reader" cannot be checked by');
console.log('  a regex, and no amount of rule coverage will make it so. The');
console.log('  remaining blind spot is not a gap in the tooling -- it is the');
console.log('  part of the pack that only a reader can judge.');
