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
// The vocabulary lists are the salient terms from each rule. A hit is
// CANDIDATE MATERIAL, not a confirmed violation -- a human still reads
// it. But a rule with zero hits has no material at all.
//
// Usage: node scripts/triage_uncovered_rules.js

const fs = require('fs');
const path = require('path');
const ROOT = '/Users/brettgershon/.openclaw/workspace/projects/syntaxis';

const corpus = fs.existsSync('/tmp/corpus.json')
  ? JSON.parse(fs.readFileSync('/tmp/corpus.json', 'utf8')) : [];

/**
 * For each uncovered rule:
 *   vocab    - salient terms; a hit is candidate material, not a violation
 *   judged   - can a regex see it at all? 'mechanical' | 'reader' | 'mixed'
 *   why      - the reason for the judgement
 */
const RULES = [
  {
    id: 'R-character-interiority-give-every-character',
    vocab: ['thought', 'felt', 'realized', 'knew'],
    judged: 'reader',
    why: 'compares the INTERIOR DEPTH of two characters. A regex cannot measure depth, only the presence of an interiority marker. Needs a reader.',
  },
  {
    id: 'R-character-interiority-interiority-stall-scene',
    vocab: ['thought', 'wondered', 'considered'],
    judged: 'reader',
    why: 'about a RATIO: how much of the scene is interiority vs action. Needs a reader.',
  },
  {
    id: 'R-character-interiority-write-interior-monologue',
    vocab: ['represented', 'symbolized', 'stood for', 'embodied', 'signified'],
    judged: 'reader',
    why: 'MEASURED: a candidate pattern fired on 7/19 clean-prose samples -- ordinary narration. The rule is about whether the monologue sounds like the author, which is a judgement about register.',
  },
  {
    id: 'R-dialogue-craft-every-character-sound',
    vocab: ['said', 'asked', 'replied'],
    judged: 'reader',
    why: 'compares TWO speakers across a scene. Needs a reader.',
  },
  {
    id: 'R-dialogue-craft-resolve-tension-with',
    vocab: ['and that was', 'finally', 'at last'],
    judged: 'mixed',
    why: 'has a weak signal -- a resolution phrase. But the rule is about a SPEECH resolving tension, and speeches are open-ended. A check would fire on innocent finality.',
  },
  {
    id: 'R-narrative-voice-head-within-scene',
    vocab: ['she', 'he'],
    judged: 'reader',
    why: 'head-hopping is detectable only by tracking whose consciousness a sentence is in. Needs a reader.',
  },
  {
    id: 'R-narrative-voice-confuse-authorial-voice',
    vocab: ['she', 'he'],
    judged: 'reader',
    why: 'about WHOSE VOICE the narration wears. Needs a reader.',
  },
  {
    id: 'R-narrative-voice-begin-with-voice',
    vocab: ['she', 'he'],
    judged: 'reader',
    why: 'a shift BETWEEN two voices within a scene. Needs a reader.',
  },
  {
    id: 'R-narrative-voice-narrate-what-viewpoint',
    vocab: ['she', 'he'],
    judged: 'reader',
    why: 'about what the POV character cannot perceive. Needs a reader.',
  },
  {
    id: 'R-pacing-tension-sustain-high-tension',
    vocab: [],
    judged: 'reader',
    why: 'about DURATION of tension across a scene. Needs a reader.',
  },
  {
    id: 'R-pacing-tension-reveal-everything-summary',
    vocab: ['A few days later', 'Weeks later', 'Months later', 'A year later'],
    judged: 'mixed',
    why: 'MEASURED: a candidate fired on 1/19 clean samples -- a time-skip that was not a reveal. The rule is about whether the SKIP reveals something. Needs a reader for the reveal part.',
  },
  {
    id: 'R-pacing-tension-with-tension-scenes',
    vocab: [],
    judged: 'reader',
    why: 'about whether a scene develops anything. Needs a reader.',
  },
  {
    id: 'R-pacing-tension-chapters-resolution-unless',
    vocab: [],
    judged: 'reader',
    why: 'depends on CHAPTER boundaries, which the corpus does not carry.',
  },
  {
    id: 'R-pacing-tension-confuse-mystery-with',
    vocab: ['suddenly', 'mysterious'],
    judged: 'reader',
    why: 'about whether the reader UNDERSTANDS. Needs a reader.',
  },
  {
    id: 'R-prose-style-describe-everything',
    vocab: ['the', 'a', 'of'],
    judged: 'reader',
    why: 'about SELECTION -- too much detail is a judgement about what matters. Needs a reader.',
  },
  {
    id: 'R-prose-style-metaphor-decoration',
    vocab: ['like', 'as if', 'as though'],
    judged: 'mixed',
    why: 'a metaphor is detectable by shape ("like a", "as if a"), but whether it ILLUMINATES is a judgement. A check can find candidates, not decide.',
  },
  {
    id: 'R-prose-style-confuse-ornate-prose',
    vocab: ['ephemeral', 'disjointed', 'haunting', 'mournful', 'ethereal', 'luminous'],
    judged: 'mechanical',
    why: 'ADDED 2026-11-04 as a CLUSTER (max-count, limit 1). 0/19 clean-prose false positives, 2/36 corpus blocks, 0 hits in the pack\'s own text.',
  },
  {
    id: 'R-scene-construction-vary-your-opening',
    vocab: [],
    judged: 'reader',
    why: 'compares openings ACROSS scenes. Needs a reader.',
  },
  {
    id: 'R-scene-construction-repeat-same-closing',
    vocab: ['silence', 'watching', 'waiting'],
    judged: 'reader',
    why: 'compares closings ACROSS scenes. Needs a reader.',
  },
  {
    id: 'R-scene-construction-write-scene-where',
    vocab: [],
    judged: 'reader',
    why: 'about whether anything CHANGED. Needs a reader.',
  },
  {
    id: "R-scene-construction-resolve-scene's-tension",
    vocab: ['coincidence', 'suddenly', 'unexpectedly'],
    judged: 'mixed',
    why: 'a convenience-resolution has surface markers, but whether a resolution is a COINCIDENCE is a judgement about intent.',
  },
  {
    id: 'R-scene-construction-every-scene-same',
    vocab: [],
    judged: 'reader',
    why: 'about emotional PITCH across scenes. Needs a reader.',
  },
  {
    id: 'R-scene-construction-confuse-dialogue-with',
    vocab: ['said', 'asked'],
    judged: 'reader',
    why: 'about whether a conversation has a TURN. Needs a reader.',
  },
  {
    id: 'R-thematic-resonance-symbols-that-only',
    vocab: [],
    judged: 'reader',
    why: 'about whether a symbol has ONE meaning or SEVERAL. Needs a reader.',
  },
  {
    id: 'R-thematic-resonance-impose-theme-story',
    vocab: [],
    judged: 'reader',
    why: 'about whether the theme is EARNED by the plot. Needs a reader.',
  },
  {
    id: 'R-thematic-resonance-confuse-coincidence-with',
    vocab: ['again', 'once more', 'the same'],
    judged: 'reader',
    why: 'recurrence is detectable; whether the recurrence carries TRANSFORMED MEANING is a judgement. Needs a reader.',
  },
];

console.log(`  corpus: ${corpus.length} real prose blocks`);
console.log(`  uncovered rules being triaged: ${RULES.length}\n`);

let mechanical = 0;
let mixed = 0;
let reader = 0;
let withMaterial = 0;

for (const r of RULES) {
  const lower = corpus.map((t) => t.toLowerCase());
  const hits = [];
  for (const v of r.vocab) {
    let n = 0;
    const blocks = new Set();
    for (let i = 0; i < lower.length; i++) {
      if (lower[i].includes(v.toLowerCase())) { n++; blocks.add(i); }
    }
    if (n) hits.push(`${v}(${n})`);
  }
  if (hits.length) withMaterial++;

  if (r.judged === 'mechanical') mechanical++;
  else if (r.judged === 'mixed') mixed++;
  else reader++;

  console.log(`  ${r.id}`);
  console.log(`     material in corpus: ${hits.length ? hits.join(' ') : '(none)'}`);
  console.log(`     judged: ${r.judged} — ${r.why}`);
  console.log('');
}

console.log('  SUMMARY\n');
console.log(`     mechanically checkable:        ${mechanical}`);
console.log(`     mixed (candidates only):       ${mixed}`);
console.log(`     needs a reader:                ${reader}`);
console.log(`     rules with corpus material:     ${withMaterial}/${RULES.length}`);
console.log('');
console.log('  THE HONEST CEILING. A rule that is "reader" cannot be checked by');
console.log('  a regex, and no amount of rule coverage will make it so. The');
console.log('  remaining blind spot is not a gap in the tooling -- it is the');
console.log('  part of the pack that only a reader can judge.');
