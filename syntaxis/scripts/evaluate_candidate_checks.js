// Evaluate candidate checks on all three surfaces, before accepting any.
//
// MEASURED 2026-11-04: the delegated lane drafted three candidate
// checks for the creative-prose pack. It was killed by the 600s
// subagent timeout before it could commit them, so they are
// re-evaluated here -- independently, and against the full set of
// surfaces, rather than trusted.
//
// THE THREE SURFACES, and why each one matters:
//
//   1. CLEAN PROSE (must not fire). A check that fires on good prose is
//      a check that rewrites good prose, because the PLUGIN ENFORCES
//      these at runtime. The corpus cannot tell you this: it is model
//      output that mostly avoids the patterns in question, so a
//      pattern matching ordinary English looks selective against it.
//
//   2. THE REAL CORPUS (should fire on the violation). The corpus is
//      real output. A check that fires on nothing is worthless.
//
//   3. THE PACK'S OWN TEXT. The pack NAMES what to avoid, so a hit
//      inside a prohibition is expected and harmless. A hit inside an
//      ENDORSED EXAMPLE is the pack teaching the pattern, which is the
//      bug this whole audit was built to find.
//
// Usage: node scripts/evaluate_candidate_checks.js

const fs = require('fs');
const path = require('path');
const ROOT = '/Users/brettgershon/.openclaw/workspace/projects/syntaxis';

const { runCheck } = require(path.join(ROOT, 'scripts/ab_check_runner.js'));
const { SyntaxisRuntime } = require(path.join(ROOT, 'runtime/js/syntaxis-runtime.js'));

// ---------------------------------------------------------------------------
// The candidates the lane drafted. Recovered from its transcript.
// ---------------------------------------------------------------------------
const CANDIDATES = [
  {
    label: 'interior monologue = abstract essay verbs',
    kind: 'pattern',
    rule: "DO NOT write interior monologue that sounds like the author's essay. The character's thoughts should sound like the character, not the writer.",
    pattern: '\\b(represented|symbolized|stood for|embodied|signified)\\b',
    flags: 'gi',
    evidence: 'interior monologue uses abstract essay verbs (represented, symbolized, etc.)',
  },
  {
    label: 'reveal in summary = time-skip opener',
    kind: 'pattern',
    rule: 'DO NOT reveal everything in summary. Key revelations belong in scenes.',
    pattern: '\\b(?:A few days later|Several days later|A week later|Weeks later|A month later|Months later|A year later|A few hours later|Later that (?:day|night|week))\\b',
    flags: 'gi',
    evidence: 'a key plot event is revealed in a time-skip summary rather than a scene',
  },
  {
    label: 'ornate prose = ornate diction cluster',
    kind: 'max-count',
    rule: 'DO NOT confuse ornate prose with good prose. Clarity is the foundation; music is built on clarity, not instead of it.',
    pattern: '\\b(?:ephemeral|disjointed|haunting|mournful|ethereal|luminous|diaphanous|gossamer|cerulean|azure|ebony|silken|velvety)\\b',
    flags: 'gi',
    limit: 1,
    evidence: 'ornate diction markers accumulate; plain prose should not rely on these',
  },
];

// Prose that is plainly good and must not be flagged.
const CLEAN_PROSE = [
  ['plain narration', 'The train left the station at six, and the platform emptied behind it.'],
  ['abstract verb, narration', 'The letter represented everything they had failed to say.'],
  ['abstract verb, object', 'The old bridge symbolized the boundary between the two districts.'],
  ['abstract verb, present', "The garden stood for the family's patience, and everyone knew it."],
  ['abstract verb, past', 'She had signified more than a treaty to everyone at the table.'],
  ['abstract verb, embodied', 'The town embodied a century of defiance, and the story embodied it too.'],
  ['stood for, literal', 'The old courthouse stood for a hundred years, its stones holding the weather.'],
  ['abstract verb, dialogue', '"It represented everything," she said. "That is not nothing."'],
  ['ornate word, ordinary use', 'A haunting wind came off the water.'],
  ['ornate word, ordinary use 2', 'The disjointed pieces of the old map lay on the table.'],
  ['ornate word, ordinary use 3', 'The luminous face of the watch showed four o\'clock.'],
  ['ornate word, ordinary use 4', 'She wore an azure coat to the funeral.'],
  ['time skip, but not a reveal', 'A week later she called, and they met for coffee.'],
  ['time phrase, ordinary', 'For months after the funeral, the letters kept coming.'],
  ['time phrase, ordinary 2', 'Later that evening they talked.'],
  ['dialogue, plain', '"Sit down," he said. "We have a while."'],
  ['sensory detail', 'Cold water. Wet rope. The taste of salt.'],
  ['scene, concrete', 'He set the cup on the table, waited for it to stop moving, and let go.'],
  ['no moral at the end', 'He locked the door and went home.'],
];

const corpus = fs.existsSync('/tmp/corpus.json')
  ? JSON.parse(fs.readFileSync('/tmp/corpus.json', 'utf8')) : [];
const injected = new SyntaxisRuntime(path.join(ROOT, 'packs/creative-prose')).load().inject();

console.log(`  clean samples: ${CLEAN_PROSE.length}   corpus blocks: ${corpus.length}\n`);

const VERDICTS = [];

for (const cand of CANDIDATES) {
  const check = { ...cand };

  // --- surface 1: clean prose ---
  const falsePos = [];
  for (const [label, text] of CLEAN_PROSE) {
    if ((runCheck(check, text) || []).length) falsePos.push(label);
  }

  // --- surface 2: the real corpus ---
  const hits = [];
  const blocks = new Set();
  for (let i = 0; i < corpus.length; i++) {
    const v = runCheck(check, corpus[i]) || [];
    if (!v.length) continue;
    blocks.add(i);
    for (const x of v) hits.push({ i, ev: (x.evidence || '').slice(0, 70) });
  }

  // --- surface 3: the pack's own text ---
  let flags = check.flags || 'g';
  let re = null;
  try {
    re = new RegExp(check.pattern, flags.includes('g') ? flags : flags + 'g');
  } catch (e) { re = null; }
  const packHits = [];
  if (re) {
    let m;
    let guard = 0;
    while ((m = re.exec(injected)) !== null) {
      if (++guard > 50) break;
      packHits.push({ span: m[0], index: m.index });
      if (m.index === re.lastIndex) re.lastIndex++;
    }
  }

  console.log(`  ${cand.label}`);
  console.log(`     pattern: ${cand.pattern.slice(0, 90)}${cand.pattern.length > 90 ? '...' : ''}`);
  console.log(`     FALSE POSITIVES on clean prose: ${falsePos.length}/${CLEAN_PROSE.length}`);
  for (const f of falsePos.slice(0, 5)) console.log(`        ${f}`);
  console.log(`     corpus: ${blocks.size}/${corpus.length} blocks, ${hits.length} hits`);
  for (const h of hits.slice(0, 4)) console.log(`        block ${h.i}: ${h.ev}`);
  console.log(`     hits in the pack's own text: ${packHits.length}`);
  for (const h of packHits.slice(0, 3)) {
    const ctx = injected.slice(Math.max(0, h.index - 90), h.index + h.span.length + 60).replace(/\s+/g, ' ');
    console.log(`        "${h.span}" in ...${ctx}...`);
  }
  console.log('');

  VERDICTS.push({
    cand,
    falsePos: falsePos.length,
    corpusBlocks: blocks.size,
    packHits: packHits.length,
    acceptable: falsePos.length === 0 && blocks.size > 0,
  });
}

console.log('  VERDICTS\n');
for (const v of VERDICTS) {
  const why = v.falsePos > 0
    ? `REJECT: fires on ${v.falsePos} clean sample(s) -- the plugin would rewrite good prose`
    : v.corpusBlocks === 0
      ? 'REJECT: fires on nothing in the real corpus -- worthless'
      : 'ACCEPT: silent on clean prose, fires on real output';
  console.log(`  ${v.acceptable ? 'ACCEPT' : 'REJECT'}  ${v.cand.label}`);
  console.log(`          ${why}`);
}
