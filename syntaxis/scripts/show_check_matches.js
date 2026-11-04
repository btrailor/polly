// Show the ACTUAL matched spans, so a human can adjudicate each one.
//
// The firing-rate script shows generic evidence ("emotional adverb
// attached to a dialogue tag"), which tells you a check fires but not
// whether it fires correctly. Precision is the ratio of true positives
// to reported violations, and only a human reading the matched text can
// supply the numerator.
//
// This prints each match with the text that triggered it, so the
// adjudication is possible without re-running anything.

const fs = require('fs');
const path = require('path');
const ROOT = '/Users/brettgershon/.openclaw/workspace/projects/syntaxis';

const corpus = JSON.parse(fs.readFileSync('/tmp/corpus.json', 'utf8'));
const cfg = JSON.parse(
  fs.readFileSync(path.join(ROOT, 'packs/creative-prose/validation.json'), 'utf8'));
const { runCheck } = require(path.join(ROOT, 'scripts/ab_check_runner.js'));

for (let i = 0; i < corpus.length; i++) {
  const text = corpus[i];
  const lines = [];
  for (const c of cfg.checks) {
    const v = runCheck(c, text) || [];
    if (!v.length) continue;
    const id = c.ruleId || '(no ruleId)';
    for (const x of v) {
      // The runner may include the matched text in the evidence or in a
      // separate field; print whichever it gives, plus the line of prose
      // the match sits in, so the surrounding context is visible.
      const ev = x.evidence || '';
      const m = /["“']([^"”']{3,120})["”']/.exec(ev);
      const shown = m ? m[1] : ev;
      let line = '';
      if (shown && text.includes(shown.replace(/….*$/, ''))) {
        const idx = text.indexOf(shown.replace(/….*$/, ''));
        line = text.slice(Math.max(0, idx - 60), idx + 90).replace(/\n/g, ' ');
      }
      lines.push(`      [${id}]`);
      lines.push(`        evidence: ${ev}`);
      if (line) lines.push(`        context:  ...${line}...`);
    }
  }
  if (lines.length) {
    console.log(`\n  --- block ${i} (${corpus[i].split(/\s+/).length} words) ---`);
    lines.forEach(l => console.log(l));
  }
}
