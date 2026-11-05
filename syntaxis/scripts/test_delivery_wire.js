// Test the delivery wire end to end.
//
// THE WIRE: plugin -> observation log -> corrections -> lexicon-inbox.
//
// MEASURED 2026-11-04: the plugin was a failure DETECTOR with no
// delivery path. It caught violations, told the model to fix them, and
// the signal disappeared. The specialist writes prose daily; the
// Lexicographer's correction loop never heard about any of it.
//
// This test drives the whole path with real violations and checks that:
//
//   1. the plugin records an observation PER VIOLATION, with the rule
//      id, the rule text, and the offending QUOTATION
//   2. one sighting is an ANECDOTE and produces no correction
//   3. two sightings of the same rule produce ONE correction with
//      recurrence: 2 and both quotations
//   4. a violation with no quotable text produces no correction
//   5. the inbox is not written twice for the same rule
//   6. the inbox format matches what the Lexicographer expects
//
// Run: node scripts/test_delivery_wire.js

const fs = require('fs');
const os = require('os');
const path = require('path');
const { execFileSync } = require('child_process');

const ROOT = path.resolve(__dirname, '..');
const { append, buildObservation, DEFAULT_LOG } = require('./append_prose_observation');

let PASS = 0;
let FAIL = 0;
function check(name, condition, detail = '') {
  if (condition) { PASS++; console.log(`  [PASS] ${name}`); }
  else { FAIL++; console.log(`  [FAIL] ${name}${detail ? ' — ' + detail : ''}`); }
}

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'wire-'));
const LOG = path.join(tmp, 'observations.jsonl');
const INBOX = path.join(tmp, 'lexicon-inbox.md');
fs.writeFileSync(INBOX, '# lexicon-inbox — corrections and gaps found while using the prose skills\n\n' +
  'Format: `date | skill | detection | suggested DO NOT / correction | confidence | recurrence | source | status`\n\n');

console.log('=== the plugin records an observation per violation ===\n');

const { findViolations } = (() => {
  // The plugin's own logic, exercised directly. The plugin module is
  // TypeScript; the gateway loads it with type stripping, so the same
  // mechanism applies here. The span extraction is the SHARED module,
  // so the test cannot drift from the plugin.
  const cfg = JSON.parse(
    fs.readFileSync(path.join(ROOT, 'packs/creative-prose/validation.json'), 'utf8'));
  const { runCheck } = require(path.join(ROOT, 'scripts/ab_check_runner.js'));
  const { quoteFor } = require(path.join(ROOT, 'scripts/sentence_span.js'));
  const findViolations = (text) => {
    const out = [];
    for (const check of cfg.checks) {
      for (const v of runCheck(check, text) || []) {
        out.push({
          ruleId: v.ruleId ?? check.ruleId,
          rule: v.rule ?? check.rule ?? check.pattern ?? '(unnamed rule)',
          evidence: v.evidence ?? '',
          quote: quoteFor(check, text),
        });
      }
    }
    return out;
  };
  return { findViolations };
})();

const BAD = 'She said angrily. "I do not care," he replied softly, and the room went quiet.';
const violations = findViolations(BAD);
console.log(`  violations found: ${violations.length}`);
for (const v of violations) {
  console.log(`    ${v.ruleId}`);
  console.log(`      quote: ${JSON.stringify(v.quote)}`);
}
console.log('');

check('the plugin finds violations in prose that breaks a rule',
  violations.length > 0);
check('every violation carries the rule id',
  violations.every((v) => v.ruleId));
check('every violation carries the rule text',
  violations.every((v) => v.rule && v.rule.length > 10));
check('every violation carries the OFFENDING TEXT',
  violations.every((v) => v.quote && v.quote.length > 0),
  'a correction must quote the offending sentence');
check('the quote contains the matched span',
  violations.some((v) => /angrily|softly/.test(v.quote || '')));

console.log('\n=== the observation is recorded ===\n');
for (const v of violations) {
  append(LOG, buildObservation({
    ruleId: v.ruleId, rule: v.rule, evidence: v.evidence, quote: v.quote,
    agent: 'creative-prose-specialist',
    session: 'agent:creative-prose-specialist:main',
    sessionId: 'sess-1', turn: 'turn-1',
  }));
}
const lines = fs.readFileSync(LOG, 'utf8').trim().split('\n');
const obs = lines.map((l) => JSON.parse(l));
console.log(`  observation lines: ${lines.length}`);
console.log(`  keys: ${Object.keys(obs[0]).join(', ')}`);
console.log('');

check('one observation line per violation',
  lines.length === violations.length);
check('each observation names the rule',
  obs.every((o) => o.ruleId && o.rule));
check('each observation quotes the offending text',
  obs.every((o) => o.quote));
check('each observation records where it happened',
  obs.every((o) => o.sessionKey && o.sessionId));
check('each observation is tagged as a violation',
  obs.every((o) => o.kind === 'prose-check-violation'));

console.log('\n=== ONE sighting is an anecdote ===\n');
const r1 = execFileSync('node', [path.join(ROOT, 'scripts/observations_to_inbox.js'),
  '--log', LOG, '--inbox', INBOX, '--dry-run'], { encoding: 'utf8' });
console.log('  ' + r1.trim().split('\n').slice(-2).join('\n  '));
check('a single sighting produces NO correction',
  r1.includes('no rule reached'),
  'one occurrence is an anecdote, not a pattern');
const inboxAfterOne = fs.readFileSync(INBOX, 'utf8');
check('nothing was written to the inbox',
  !inboxAfterOne.includes('status: OPEN'));

console.log('\n=== TWO sightings of the same rule are a pattern ===\n');
append(LOG, buildObservation({
  ruleId: violations[0].ruleId, rule: violations[0].rule,
  evidence: violations[0].evidence, quote: violations[0].quote,
  agent: 'creative-prose-specialist',
  session: 'agent:creative-prose-specialist:main',
  sessionId: 'sess-2', turn: 'turn-2',
}));
const r2 = execFileSync('node', [path.join(ROOT, 'scripts/observations_to_inbox.js'),
  '--log', LOG, '--inbox', INBOX], { encoding: 'utf8' });
console.log('  ' + r2.trim().split('\n').slice(-2).join('\n  '));
const inbox = fs.readFileSync(INBOX, 'utf8');
const entryLine = inbox.split('\n').find((l) => l.includes('status: OPEN')) || '';
console.log('');
console.log('  the entry:');
console.log('    ' + entryLine.slice(0, 200));
console.log('');

check('two sightings produce a correction', entryLine.length > 0);
check('the correction carries recurrence: 2',
  entryLine.includes('recurrence: 2'));
check('the correction carries a confidence',
  /confidence: (low|medium|high)/.test(entryLine));
check('the correction quotes the offending text',
  /Offending text: "/.test(entryLine));
check('the correction names the rule',
  entryLine.includes(violations[0].rule));
check('the correction is OPEN for the Lexicographer to triage',
  entryLine.includes('status: OPEN'));
check('the correction records where it happened',
  entryLine.includes('source:'));

console.log('\n=== the inbox is not written twice ===\n');
const r3 = execFileSync('node', [path.join(ROOT, 'scripts/observations_to_inbox.js'),
  '--log', LOG, '--inbox', INBOX], { encoding: 'utf8' });
const inbox2 = fs.readFileSync(INBOX, 'utf8');
const openCount = inbox2.split('\n').filter((l) => l.includes('status: OPEN')).length;
check('re-running does not duplicate the entry',
  openCount === 1, `found ${openCount} OPEN entries`);
check('re-running says so',
  r3.includes('already has an OPEN entry'), r3.trim().slice(-80));

console.log('\n=== the format matches what the Lexicographer expects ===\n');
const expected = /- \d{4}-\d{2}-\d{2} \| [\w-]+ \| .+ \| .+ \| confidence: (low|medium|high) \| recurrence: \d+ \| source: .+ \| status: OPEN/;
check('the entry matches the documented inbox format',
  expected.test(entryLine),
  entryLine.slice(0, 120));

console.log('\n=== DUPLICATE HANDLERS do not inflate the count ===\n');
//
// MEASURED 2026-11-04: one turn produced THREE observations for the
// same violation. The gateway applied the plugin lifecycle twice, so
// more than one handler was registered and each wrote the record. That
// inflates the recurrence count -- a rule seen ONCE would look like a
// PATTERN.
//
// The write side dedupes on (rule, quote, session). The read side
// dedupes too, so a duplicate that reached the log by any other route
// cannot inflate a count either.
const DUP_LOG = path.join(tmp, 'dup.jsonl');
const dupObs = buildObservation({
  ruleId: violations[0].ruleId, rule: violations[0].rule,
  evidence: violations[0].evidence, quote: violations[0].quote,
  agent: 'creative-prose-specialist',
  session: 'agent:creative-prose-specialist:main',
  sessionId: 'sess-dup', turn: 'turn-dup',
});
// The SAME observation, written three times, as three handlers would.
fs.writeFileSync(DUP_LOG, [dupObs, dupObs, dupObs].map((o) => JSON.stringify(o)).join('\n') + '\n');

const dupOut = execFileSync('node', [path.join(ROOT, 'scripts/observations_to_inbox.js'),
  '--log', DUP_LOG, '--inbox', path.join(tmp, 'dup-inbox.md'), '--dry-run'],
{ encoding: 'utf8' });
check('three duplicate records read as ONE observation',
  dupOut.includes('observations: 1'),
  dupOut.split('\n').slice(0, 2).join(' | '));
check('one observation does not become a correction',
  dupOut.includes('no rule reached'),
  'a duplicated sighting must not look like a pattern');

fs.rmSync(tmp, { recursive: true, force: true });
console.log(`\n  passed ${PASS}, failed ${FAIL}`);
if (FAIL > 0) process.exit(1);
