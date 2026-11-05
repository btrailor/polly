#!/usr/bin/env node
'use strict';

/**
 * Test the NORNS delivery wire.
 *
 * THE GAP (measured 2026-11-04): the norns specialist's AGENTS.md says
 * to add a CORRECTIONS section to its delivery note and "the caller
 * appends it to the lexicon inbox". Both halves existed and NOTHING
 * CONNECTED THEM. Ten transcripts contained CORRECTIONS sections that
 * reached nobody, and the norns inbox's last auto-extracted scan was
 * 2026-08-13.
 *
 * This asserts:
 *   1. the exporter reads the transcript store and recovers the
 *      MULTI-LINE CORRECTIONS sections (the first attempt shredded them,
 *      because sqlite3 terminates rows with a newline)
 *   2. the parser finds the CORRECTIONS section
 *   3. a bullet with no skill name INHERITS the previous bullet's skill
 *   4. a bullet reporting something that was DONE CORRECTLY is skipped
 *      (it is the fix, not a failure -- delivering it would teach the
 *      pack a rule that was never violated)
 *   5. a correction naming a SCRIPT maps to the skill whose rule it
 *      breaks (probabilistic-arpeggiator is a user script, not a skill)
 *   6. the corrections become inbox entries in the documented format
 *
 * Run: node scripts/test_norns_wire.js
 */

const fs = require('fs');
const os = require('os');
const path = require('path');
const { execFileSync } = require('child_process');

const ROOT = path.resolve(__dirname, '..');

let PASS = 0;
let FAIL = 0;
function check(name, condition, detail = '') {
  if (condition) { PASS++; console.log(`  [PASS] ${name}`); }
  else { FAIL++; console.log(`  [FAIL] ${name}${detail ? ' — ' + detail : ''}`); }
}

// The real delivery note, verbatim from the norns specialist's
// transcript store (session 83ccf729).
const REAL_NOTE = [
  '```lua',
  '-- probabilistic-arpeggiator',
  '```',
  '',
  'DELIVERY NOTE',
  '',
  'CORRECTIONS:',
  '- Probabilistic-arpeggiator.lua: Attempted to compare number with nil at line 69 due to using `clock.transport.tuning`, which does not exist.',
  '- Removed invalid calls to undefined functions (`clock.transport.toggle()`) and replaced them with valid control of the playback flag.',
  '- Correctly set up playback pattern in a coroutine that checks the `playing` flag to trigger notes while playing.',
].join('\n');

// A second shape: the skill name is only on the FIRST bullet.
const SECOND_NOTE = [
  'CORRECTIONS:',
  '- norns-clock: Fixed the timing bug by changing `clock.sync(clock.get_tempo()/2)` to `clock.sync(1/2)`.',
  '- Added the missing `get_random_note` function, ensuring it picks a note from the sequence table.',
].join('\n');

console.log('=== the parser ===\n');

const parser = require(path.join(ROOT, 'scripts/append_norns_corrections.js'));
// The module runs main() on require, so the functions are exercised
// through the CLI instead. What is asserted here is the BEHAVIOUR,
// through the real entry point.

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'nornswire-'));
const INBOX = path.join(tmp, 'lexicon-inbox.md');
fs.writeFileSync(INBOX, '# lexicon-inbox — corrections and gaps found while using the norns skills\n\n' +
  'Format: `date | skill | detection | suggested DO NOT / correction | confidence | recurrence | source | status`\n\n');

function makeTranscript(name, text) {
  const dir = path.join(tmp, name);
  fs.mkdirSync(dir, { recursive: true });
  fs.writeFileSync(path.join(dir, 'sess-1.jsonl'), JSON.stringify({
    type: 'message',
    id: 'm1',
    timestamp: '2026-07-17T14:58:40.044Z',
    message: { role: 'assistant', content: text },
  }) + '\n');
  return dir;
}

function run(dir, extra = []) {
  return execFileSync('node', [
    path.join(ROOT, 'scripts/append_norns_corrections.js'),
    '--transcripts', dir, '--inbox', INBOX, '--dry-run', ...extra,
  ], { encoding: 'utf8' });
}

console.log('  1. the CORRECTIONS section is found');
const out1 = run(makeTranscript('a', REAL_NOTE));
check('the section is found', out1.includes('CORRECTIONS sections found: 1'),
  out1.split('\n').slice(0, 3).join(' | '));
console.log('');

console.log('  2. the skill name is inherited by later bullets');
// Bullet 1 names Probabilistic-arpeggiator.lua (a script, not a
// skill). Bullet 2 has no name of its own -- it must NOT become a
// bogus skill called "Removed invalid calls to undefined functions".
const delivered1 = out1.split('\n').filter((l) => l.trim().startsWith('- 20'));
console.log('    ' + (delivered1[0] || '').slice(0, 130));
check('the skill is a real skill, not the bullet text',
  !delivered1.some((l) => /\| Removed invalid calls/.test(l) && /\|\s*[^|]*invalid calls[^|]*\|/.test(l)),
  'a bullet without a skill name became its own skill');
check('every delivered entry names a real norns skill',
  delivered1.every((l) => /\| norns-[a-z-]+ \|/.test(l)),
  delivered1.find((l) => !/\| norns-[a-z-]+ \|/.test(l))?.slice(0, 100));

console.log('');
console.log('  3. a bullet reporting what was DONE CORRECTLY is skipped');
check('the "Correctly set up playback pattern" bullet is NOT delivered',
  !out1.includes('Correctly set up playback pattern'),
  'it was delivered as a correction, but it reports a fix, not a failure');

console.log('');
console.log('  4. a script name maps to the governing skill');
const withScript = delivered1.find((l) => /naming Probabilistic-arpeggiator\.lua/.test(l));
check('the entry records the original name it was reported against',
  !!withScript,
  'no entry named the script');
check('and it is filed under a real skill',
  !!withScript && /\| norns-[a-z-]+ \|/.test(withScript));

console.log('');
console.log('  5. the second note shape: skill on the first bullet only');
const out2 = run(makeTranscript('b', SECOND_NOTE));
const delivered2 = out2.split('\n').filter((l) => l.trim().startsWith('- 20'));
console.log('    ' + (delivered2[0] || '').slice(0, 130));
check('the skill is inherited by the second bullet',
  delivered2.length >= 2 && delivered2.every((l) => /\| norns-clock \|/.test(l)),
  delivered2.map((l) => l.slice(0, 40)).join(' | '));

console.log('');
console.log('  6. the corrections become inbox entries');
const real = run(makeTranscript('c', REAL_NOTE));
const wrote = execFileSync('node', [
  path.join(ROOT, 'scripts/append_norns_corrections.js'),
  '--transcripts', makeTranscript('d', REAL_NOTE),
  '--inbox', INBOX,
], { encoding: 'utf8' });
const inbox = fs.readFileSync(INBOX, 'utf8');
const entry = inbox.split('\n').find((l) => l.includes('status: OPEN')) || '';
console.log('    ' + entry.slice(0, 180));
console.log('');
const expected = /- \d{4}-\d{2}-\d{2} \| norns-[a-z-]+ \| .+ \| .+ \| confidence: (low|medium|high) \| recurrence: \d+ \| source: .+ \| status: OPEN/;
check('the entry matches the documented inbox format', expected.test(entry), entry.slice(0, 120));
check('the entry quotes the correction',
  /Attempted to compare number with nil/.test(entry));
check('the entry is OPEN for the Lexicographer to triage',
  entry.includes('status: OPEN'));
check('the entry records a recurrence', /recurrence: \d+/.test(entry));

console.log('');
console.log('  7. the exporter reads the live transcript store');
const agentDb = path.join(os.homedir(),
  '.openclaw/agents/norns-specialist/agent/openclaw-agent.sqlite');
if (fs.existsSync(agentDb)) {
  const dry = execFileSync('node', [
    path.join(ROOT, 'scripts/export_transcripts.js'),
    '--agent', 'norns-specialist', '--out', path.join(tmp, 'exported'), '--dry-run',
  ], { encoding: 'utf8' });
  check('the exporter finds sessions in the store',
    /sessions: \d+/.test(dry) && !/sessions: 0/.test(dry),
    dry.split('\n').slice(0, 3).join(' | '));
  const exported = path.join(tmp, 'exported');
  fs.mkdirSync(exported, { recursive: true });
  execFileSync('node', [
    path.join(ROOT, 'scripts/export_transcripts.js'),
    '--agent', 'norns-specialist', '--out', exported,
  ], { encoding: 'utf8' });
  const all = fs.readdirSync(exported)
    .map((f) => fs.readFileSync(path.join(exported, f), 'utf8'))
    .join('');
  // The exported files are JSONL, so a newline inside a message is
  // ESCAPED as \n in the file. The first version of this assertion
  // looked for a literal newline in the raw bytes and failed, while
  // the sections were in fact intact -- the assertion was checking the
  // wrong encoding, not a real defect.
  check('the exported transcripts keep the MULTI-LINE sections intact',
    all.includes('CORRECTIONS:\\n-') || all.includes('CORRECTIONS:\\r\\n-'),
    'the sections were shredded across rows');
  const liveOut = run(exported);
  check('the live store yields CORRECTIONS sections',
    /CORRECTIONS sections found: [1-9]/.test(liveOut),
    liveOut.split('\n').slice(0, 3).join(' | '));
} else {
  console.log('    (no norns transcript store present; skipping the live checks)');
}

console.log('');
console.log('  8. the wire is IDEMPOTENT');
//
// MEASURED 2026-11-04: the wire was not. Running it twice delivered the
// same 11 corrections twice -- 22 OPEN entries where there should be
// 11. The prose wire dedupes; this one had no equivalent guard, and a
// cron that re-delivers on every tick would bury the inbox.
//
// A delivered correction is EVIDENCE, not news: it is not written
// again, and its recurrence goes up instead.
const IDEM_INBOX = path.join(tmp, 'idem-inbox.md');
fs.writeFileSync(IDEM_INBOX, '# lexicon-inbox — corrections and gaps found while using the norns skills\n\n');
const idemDir = makeTranscript('idem', REAL_NOTE);
const runIdem = () => execFileSync('node', [
  path.join(ROOT, 'scripts/append_norns_corrections.js'),
  '--transcripts', idemDir, '--inbox', IDEM_INBOX,
], { encoding: 'utf8' });

const first = runIdem();
const afterFirst = (fs.readFileSync(IDEM_INBOX, 'utf8').match(/status: OPEN/g) || []).length;
const second = runIdem();
const afterSecond = (fs.readFileSync(IDEM_INBOX, 'utf8').match(/status: OPEN/g) || []).length;
console.log(`    after the first run: ${afterFirst} OPEN entries`);
console.log(`    after the second run: ${afterSecond} OPEN entries`);
check('the first run delivers corrections', afterFirst > 0, 'nothing was delivered');
check('the second run does NOT duplicate them',
  afterSecond === afterFirst,
  `${afterFirst} -> ${afterSecond}`);
check('the second run says so',
  second.includes('nothing new to deliver') || second.includes('already delivered'),
  second.trim().split('\n').slice(-2).join(' | '));

console.log('');
fs.rmSync(tmp, { recursive: true, force: true });
console.log(`\n  passed ${PASS}, failed ${FAIL}`);
if (FAIL > 0) process.exit(1);
