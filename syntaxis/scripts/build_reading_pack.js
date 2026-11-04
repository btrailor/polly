// Build the reading pack: the real prose, laid out for a human reader.
//
// MEASURED 2026-11-04: coverage is 13 of 38 rules. The triage says 21 of
// the remaining 25 need a READER -- pacing, interiority depth, whether a
// scene changed, whether two characters sound different.
//
// A regex cannot judge those. A human reading real output can. So this
// script assembles the material: the prose, the rules a reader could
// actually adjudicate, and enough context to judge them.
//
// This produces the READING PACK. It does not judge anything -- the
// judging is the whole point of doing it in prose, not in code.
//
// Usage: node scripts/build_reading_pack.js > /tmp/reading-pack.md

const fs = require('fs');
const path = require('path');
const ROOT = '/Users/brettgershon/.openclaw/workspace/projects/syntaxis';

const corpus = JSON.parse(fs.readFileSync('/tmp/corpus.json', 'utf8'));
const rulesRaw = JSON.parse(
  fs.readFileSync(path.join(ROOT, 'packs/creative-prose/rules.json'), 'utf8'));
const ruleList = rulesRaw.rules ? rulesRaw.rules : Object.values(rulesRaw.rules);
const validation = JSON.parse(
  fs.readFileSync(path.join(ROOT, 'packs/creative-prose/validation.json'), 'utf8'));

const covered = new Set(validation.checks.map((c) => c.ruleId));

// The rules a reader CAN adjudicate from the prose alone, paired with
// the question to answer. Each question is answerable from the text --
// not "is this good prose" but "does this specific rule break here".
const READER_RULES = [
  {
    text: 'give every character the same interior depth',
    question: 'Do the characters here have DIFFERENT depths of interiority, or does everyone get the same amount of inner life?',
    signals: ['thought', 'felt', 'realized', 'knew', 'wondered', 'remembered', 'noticed'],
  },
  {
    text: 'let interiority stall the scene',
    question: 'Is there a stretch where the scene stops and the character only thinks? Or does the scene keep moving while they think?',
    signals: ['thought', 'wondered', 'considered', 'realized', 'remembered'],
  },
  {
    text: 'interior monologue that sounds like the author',
    question: 'Where the character thinks, does it sound like THAT character, or does it sound like an essay the writer wrote?',
    signals: ['represented', 'symbolized', 'stood for', 'embodied', 'signified', 'inevitably'],
  },
  {
    text: 'let every character sound the same',
    question: 'If two people speak here, can you tell them apart without seeing who is talking?',
    signals: [],
  },
  {
    text: 'resolve tension with a speech',
    question: 'Is the tension released by someone SAYING something? (A silence or a gesture resolving it is fine.)',
    signals: ['finally', 'and that was', 'at last', 'it was then that'],
  },
  {
    text: 'head-hop within a scene',
    question: 'Does the narration slip into a DIFFERENT person\'s consciousness inside this scene, without a break?',
    signals: [],
  },
  {
    text: 'confuse authorial voice with character voice',
    question: 'Does the narration sound like the WRITER commenting, rather than the character\'s mind?',
    signals: [],
  },
  {
    text: 'begin with one voice and shift to another',
    question: 'Does this scene start in one voice and move to another without a break?',
    signals: [],
  },
  {
    text: 'narrate what the viewpoint character cannot perceive',
    question: 'Does the narration tell us things the viewpoint character could not have seen, heard, or known?',
    signals: [],
  },
  {
    text: 'sustain high tension for too long',
    question: 'Does the tension stay at the same pitch for too long, so the reader goes numb?',
    signals: [],
  },
  {
    text: 'reveal everything in summary',
    question: 'Is a key thing that happens, or is revealed, told in a summary rather than shown?',
    signals: ['A few days later', 'Weeks later', 'Months later', 'A year later', 'Several days later'],
  },
  {
    text: 'pad with low-tension scenes',
    question: 'Is there a scene here that does not develop character or theme -- just occupies space?',
    signals: [],
  },
  {
    text: 'confuse mystery with tension',
    question: 'Is the reader confused (does not understand what is happening) rather than tense (understands, and waits)?',
    signals: [],
  },
  {
    text: 'describe everything',
    question: 'Does the prose give every detail, where a reader would be better served by a few chosen ones?',
    signals: [],
  },
  {
    text: 'use metaphor as decoration',
    question: 'Where there is a metaphor, does it ADD meaning, or is it just ornament?',
    signals: ['like a', 'as if a', 'like the', 'as though'],
  },
  {
    text: 'confuse ornate prose with good prose',
    question: 'Is the prose ornate where plain would be better -- decoration standing in for clarity?',
    signals: ['ephemeral', 'disjointed', 'haunting', 'mournful', 'ethereal', 'luminous', 'diaphanous', 'gossamer', 'cerulean', 'azure', 'ebony', 'silken', 'velvety'],
  },
  {
    text: 'resolve a scene\'s tension with convenience',
    question: 'Is anything resolved by COINCIDENCE -- something arriving just in time by luck?',
    signals: ['suddenly', 'coincidence', 'unexpectedly', 'just then', 'at that moment'],
  },
  {
    text: 'let every scene end at the same emotional pitch',
    question: 'Does this scene end on the same emotional note the others do?',
    signals: [],
  },
  {
    text: 'confuse dialogue with scene',
    question: 'Is this conversation just two people talking, with no turn in it -- no change of power, no shift?',
    signals: [],
  },
  {
    text: 'use symbols that only mean one thing',
    question: 'If a thing recurs here (an object, a gesture, a place), does it carry only ONE meaning, or several?',
    signals: [],
  },
  {
    text: "impose theme on a story that doesn't earn it",
    question: 'Is a theme stated that the events did not earn?',
    signals: [],
  },
  {
    text: 'confuse coincidence with resonance',
    question: 'If something recurs, does the recurrence carry TRANSFORMED meaning, or is it just the same thing happening again?',
    signals: ['again', 'once more', 'the same', 'as before'],
  },
];

const byText = (needle) => {
  const n = needle.toLowerCase();
  return ruleList.find((r) => (r.text || '').toLowerCase().includes(n));
};

console.log('# Reading pack — the rules a regex cannot judge');
console.log('');
console.log(`**Real model output: ${corpus.length} blocks, ${corpus.reduce((s, b) => s + b.split(/\s+/).length, 0)} words.**`);
console.log('Each block is below, with the reader-judged rules that apply.');
console.log('');
console.log('For each block, read it and answer the questions. Record the answer');
console.log('as `yes` (the rule breaks here) or `no`. A `yes` is a finding that');
console.log('needs a real quotation to back it.');
console.log('');
console.log('> **Do not guess.** If you cannot point at the sentence that breaks');
console.log('> the rule, the answer is `no`. A wrong "yes" costs a false positive');
console.log('> on every good draft the plugin ever checks.');
console.log('');

let n = 0;
for (const [i, text] of corpus.entries()) {
  const words = text.split(/\s+/).length;
  if (words < 120) continue;   // too short to judge scene-level rules
  n++;
  console.log(`---`);
  console.log('');
  console.log(`## Block ${n} (corpus index ${i}, ${words} words)`);
  console.log('');
  console.log('```');
  console.log(text);
  console.log('```');
  console.log('');
  console.log('| rule | question | breaks here? |');
  console.log('|---|---|---|');
  for (const r of READER_RULES) {
    const rule = byText(r.text);
    if (!rule) continue;
    if (covered.has(rule.id)) continue;   // already checked mechanically
    console.log(`| ${rule.id} | ${r.question} | yes / no |`);
  }
  console.log('');
}

console.log('---');
console.log('');
console.log(`**${n} blocks** are long enough to judge scene-level rules.`);
console.log('');
console.log('For every `yes`, record: the block number, the rule id, and the');
console.log('EXACT QUOTATION that breaks it. A finding without a quotation is');
console.log('not a finding.');
