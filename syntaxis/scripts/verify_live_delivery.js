// Verify the DELIVERY WIRE against the live plugin, not a simulation.
//
// MEASURED 2026-11-04: the live plugin produced observations for real
// violations. But every violation in the live sample was one the
// specialist had ALREADY been told about -- so the observation log
// proved the write path works, and the correction path was never
// exercised on a genuinely new signal.
//
// This drives the LIVE plugin module (the same file the gateway loads,
// through the same TypeScript-stripping loader) with prose that breaks
// a rule, and asserts that:
//
//   1. the plugin finds the violation
//   2. the plugin records exactly ONE observation
//   3. the observation carries the rule id, the rule text, the quote,
//      and the turn identity
//   4. a SECOND identical observation is NOT written (the dedupe)
//   5. the observation survives the round trip into the inbox script
//
// Usage: node --experimental-strip-types scripts/verify_live_delivery.js
//
// The body is wrapped in an async function rather than using top-level
// await: this file uses require(), and Node cannot mix require() with
// top-level await (ERR_AMBIGUOUS_MODULE_SYNTAX).

async function main() {

const fs = require('fs');
const os = require('os');
const path = require('path');
const { execFileSync } = require('child_process');

const ROOT = path.resolve(__dirname, '..');
const PLUGIN = path.join(ROOT, 'plugins/prose-self-check/index.ts');

let PASS = 0;
let FAIL = 0;
function check(name, condition, detail = '') {
  if (condition) { PASS++; console.log(`  [PASS] ${name}`); }
  else { FAIL++; console.log(`  [FAIL] ${name}${detail ? ' — ' + detail : ''}`); }
}

// The plugin resolves the observation log from the environment, so the
// test points it at a scratch file. That is the SAME mechanism the
// operator would use to redirect it.
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'livewire-'));
const LOG = path.join(tmp, 'observations.jsonl');

console.log('=== the live plugin module loads and registers ===\n');

process.env.PROSE_SELF_CHECK_OBSERVATIONS = LOG;

const mod = require(PLUGIN);
const entry = mod.default || mod;
check('the plugin module loads', !!entry);
check('it exports a plugin entry with an id',
  entry && entry.id === 'prose-self-check', `id=${entry && entry.id}`);

// Register it with a stub API, capturing the handler.
let handler = null;
const logs = [];
entry.register({
  on: (name, fn) => { if (name === 'before_agent_finalize') handler = fn; },
  logger: { info: (m) => logs.push(m), debug: () => {}, warn: () => {}, error: () => {} },
});
check('register() attaches a before_agent_finalize handler', !!handler);

if (!handler) {
  console.log('\n  passed ' + PASS + ', failed ' + (FAIL + 1));
  process.exit(1);
}

console.log('\n=== prose that breaks a rule ===\n');
const BAD = 'She said angrily. "I do not care," he replied softly, and the room went quiet.';

const ctx = {
  agentId: 'creative-prose-specialist',
  sessionKey: 'agent:creative-prose-specialist:main',
  sessionId: 'sess-live-1',
  runId: 'run-live-1',
};
const event = {
  sessionId: 'sess-live-1',
  sessionKey: 'agent:creative-prose-specialist:main',
  runId: 'run-live-1',
  turnId: 'turn-live-1',
  lastAssistantMessage: BAD,
  messages: [{ role: 'user', content: 'write a scene (about 130 words)' }],
};

const result = await handler(event, ctx);
console.log('  the plugin says: ' + JSON.stringify(result?.action));
console.log('');

check('the plugin asks for a revision', result?.action === 'revise');
check('the revision names the violated rule',
  /adverbs to carry emotional weight/.test(result?.reason || ''));

console.log('\n=== the observation was recorded ===\n');
const raw = fs.existsSync(LOG) ? fs.readFileSync(LOG, 'utf8').trim() : '';
const rows = raw ? raw.split('\n').map((l) => JSON.parse(l)) : [];
console.log('  observation lines: ' + rows.length);
for (const o of rows) {
  console.log(`    ruleId: ${o.ruleId}`);
  console.log(`    quote:  ${JSON.stringify(o.quote)}`);
  console.log(`    turn:   ${o.turnId}  session: ${o.sessionId}`);
}
console.log('');

// The rule id is resolved BY TEXT, not hardcoded.
//
// The repo's convention (enforced by scripts/test_rule_id_references.js)
// is that no script may compare a rule id as a string literal: ids are
// derived from rule text and can be regenerated, so a hardcoded id in a
// script silently rots when the rule is reworded.
const cfg = JSON.parse(
  fs.readFileSync(path.join(ROOT, 'packs/creative-prose/validation.json'), 'utf8'));
const adverbCheck = cfg.checks.find((c) => /adverbs to carry emotional weight/.test(c.rule || ''));
const ADVERB_RULE_ID = adverbCheck ? adverbCheck.ruleId : null;

check('exactly ONE observation was written', rows.length === 1, `wrote ${rows.length}`);
check('it names the rule', rows[0]?.ruleId === ADVERB_RULE_ID,
  `expected ${ADVERB_RULE_ID}, got ${rows[0]?.ruleId}`);
check('it carries the rule text', (rows[0]?.rule || '').length > 20);
check('it QUOTES the offending sentence',
  rows[0]?.quote === 'She said angrily.',
  `quote=${JSON.stringify(rows[0]?.quote)}`);
check('it records the turn identity',
  rows[0]?.turnId === 'turn-live-1' && rows[0]?.sessionId === 'sess-live-1');
check('it records the agent', rows[0]?.agent === 'creative-prose-specialist');

console.log('\n=== a second identical observation is NOT written ===\n');
// The live run showed THREE observations for one violation, because the
// gateway applied the plugin lifecycle twice and more than one handler
// was registered. The write-side dedupe must catch that.
await handler(event, ctx);
await handler(event, ctx);
const raw2 = fs.existsSync(LOG) ? fs.readFileSync(LOG, 'utf8').trim() : '';
const rows2 = raw2 ? raw2.split('\n').map((l) => JSON.parse(l)) : [];
console.log('  observation lines after three handler calls: ' + rows2.length);
check('three identical calls write ONE observation', rows2.length === 1, `wrote ${rows2.length}`);

console.log('\n=== a DIFFERENT turn is a different occurrence ===\n');
await handler({ ...event, turnId: 'turn-live-2' }, ctx);
const raw3 = fs.existsSync(LOG) ? fs.readFileSync(LOG, 'utf8').trim() : '';
const rows3 = raw3 ? raw3.split('\n').map((l) => JSON.parse(l)) : [];
console.log('  observation lines after a second turn: ' + rows3.length);
check('a different turn records a separate observation', rows3.length === 2, `wrote ${rows3.length}`);

console.log('\n=== the observation becomes a correction ===\n');
const INBOX = path.join(tmp, 'lexicon-inbox.md');
fs.writeFileSync(INBOX, '# lexicon-inbox — corrections and gaps found while using the prose skills\n\n');
const out = execFileSync('node', [path.join(ROOT, 'scripts/observations_to_inbox.js'),
  '--log', LOG, '--inbox', INBOX], { encoding: 'utf8' });
const inbox = fs.readFileSync(INBOX, 'utf8');
const entryLine = inbox.split('\n').find((l) => l.includes('status: OPEN')) || '';
console.log('  ' + entryLine.slice(0, 190));
console.log('');
check('two occurrences of one rule become ONE correction', entryLine.length > 0);
check('the correction records the recurrence', entryLine.includes('recurrence: 2'));
check('the correction quotes the offending text', /Offending text: "She said angrily\."/.test(entryLine));
check('the correction names the rule', entryLine.includes(ADVERB_RULE_ID));
check('the correction is OPEN for the Lexicographer', entryLine.includes('status: OPEN'));

fs.rmSync(tmp, { recursive: true, force: true });
console.log(`\n  passed ${PASS}, failed ${FAIL}`);
if (FAIL > 0) process.exit(1);
}

main().catch((e) => {
  console.error('  ERROR:', e && e.message ? e.message : e);
  process.exit(1);
});
