// Adjudicate new-check matches by showing the MATCHED TEXT IN CONTEXT.
//
// A firing rate is not precision. "haunting" and "disjointed" are
// ordinary words; a check that lists them as "ornate diction markers"
// will fire on prose that is not ornate at all. Only reading the
// surrounding sentence tells you whether a match is a real violation.
//
// This prints the sentence containing each match, so each one can be
// judged by eye.
//
// Usage: node scripts/adjudicate_check_matches.js [ruleId ...]

const fs = require('fs');
const path = require('path');
const ROOT = '/Users/brettgershon/.openclaw/workspace/projects/syntaxis';

const corpus = JSON.parse(fs.readFileSync('/tmp/corpus.json', 'utf8'));
const cfg = JSON.parse(
  fs.readFileSync(path.join(ROOT, 'packs/creative-prose/validation.json'), 'utf8'));

const want = process.argv.slice(2);
const targets = cfg.checks.filter((c) => !want.length || want.includes(c.ruleId));

// A sentence is the unit that matters: the rule is about prose, so the
// context that decides is the sentence the match sits in.
function sentenceAround(text, idx) {
  const before = text.slice(0, idx);
  const after = text.slice(idx);
  const sStart = Math.max(
    before.lastIndexOf('. '), before.lastIndexOf('? '), before.lastIndexOf('! '),
    before.lastIndexOf('\n'));
  const sEndRel = after.search(/[.!?](\s|$|\n)/);
  const sEnd = sEndRel === -1 ? after.length : sEndRel + 1;
  const start = sStart === -1 ? 0 : sStart + 1;
  return text.slice(start, idx + sEnd).replace(/\s+/g, ' ').trim();
}

for (const c of targets) {
  const flags = c.flags || 'g';
  let re;
  try {
    re = new RegExp(c.pattern, flags.includes('g') ? flags : flags + 'g');
  } catch (e) { continue; }

  console.log(`\n  === ${c.ruleId}`);
  console.log(`      rule: ${(c.rule || '').slice(0, 95)}`);
  let shown = 0;
  for (let i = 0; i < corpus.length && shown < 8; i++) {
    re.lastIndex = 0;
    let m;
    while ((m = re.exec(corpus[i])) !== null) {
      const sent = sentenceAround(corpus[i], m.index);
      console.log(`      block ${i}: ...${sent.slice(0, 200)}`);
      shown++;
      if (shown >= 8) break;
      if (m.index === re.lastIndex) re.lastIndex++;
    }
  }
  if (!shown) console.log('      (no matches in the corpus)');
}
