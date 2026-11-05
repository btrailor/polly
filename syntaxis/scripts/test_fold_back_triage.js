#!/usr/bin/env node
'use strict';

/**
 * Test the fold-back TRIAGE.
 *
 * WHAT THE TRIAGE IS FOR. The correction loop now has an input path --
 * the prose and norns wires deliver corrections to the specialist's
 * lexicon-inbox -- but turning a correction into a rule in a pack is
 * still a person reading and judging. The triage does the part that can
 * be decided mechanically, so the human's attention goes to the part
 * that cannot.
 *
 * The four recommendations, and why they matter:
 *
 *   propose-rule        the pack does not state the rule and does not
 *                       show the pattern -- a genuine gap
 *   fix-detection       the pack ALREADY states the rule -- the rule is
 *                       there and nothing caught it, so the fix is a
 *                       CHECK, not a new rule
 *   fix-pack-conflict   the pack does not state the rule but its own
 *                       text SHOWS the pattern -- adding the rule alone
 *                       would not help, because the pack is teaching
 *                       the thing it would forbid
 *   wait                the recurrence is too low -- one sighting is an
 *                       anecdote
 *
 * THIS MATTERS BECAUSE THE CREATIVE-PROSE PACK HAS BEEN CAUGHT
 * TEACHING ITS OWN RULE, TWICE -- once through instructions, once
 * through its examples. A triage that only asked "is this rule missing?"
 * would have recommended adding a rule the pack already had.
 *
 * Run: node scripts/test_fold_back_triage.js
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

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'triage-'));

function writeInbox(name, entries) {
  const p = path.join(tmp, name);
  fs.writeFileSync(p, '# lexicon-inbox — corrections and gaps found while using the prose skills\n\n' +
    entries.join('\n') + '\n');
  return p;
}

function triage(inbox, pack = 'packs/creative-prose') {
  const out = execFileSync('node', [
    path.join(ROOT, 'scripts/triage_fold_back.js'),
    '--pack', path.join(ROOT, pack),
    '--inbox', inbox, '--dry-run',
  ], { encoding: 'utf8' });
  return out;
}

console.log('=== the inbox is parsed ===\n');

// NO RULE ID IS HARDCODED IN THIS FILE.
//
// Rule ids are derived from a rule's own text, and they change when the
// text changes. A test that hardcoded one would break silently -- and
// the whole point of scripts/test_rule_id_references.js is that scripts
// find rules by a FRAGMENT OF THEIR TEXT, never by a literal id.
//
// So the ids this test needs are RESOLVED FROM THE PACK at runtime.
const PACK_DIR = path.join(ROOT, 'packs/creative-prose');
const PACK_RULES = JSON.parse(fs.readFileSync(path.join(PACK_DIR, 'rules.json'), 'utf8')).rules;

/** Find a rule's id by a fragment of its text. Throws if there is no match. */
function idOf(fragment) {
  const hits = PACK_RULES.filter((r) => r.text.includes(fragment));
  if (hits.length !== 1) {
    console.error(`  TEST SETUP ERROR: "${fragment}" matched ${hits.length} rules, expected exactly 1`);
    process.exit(1);
  }
  return hits[0].id;
}

const SUBTEXT_ID = idOf('DO NOT explain the subtext');
const ADJECTIVES_ID = idOf('DO NOT stack adjectives');

// The real entry, in the real format.
const REAL = `- 2026-11-05 | creative-prose | The prose self-check caught this rule breaking in 2 session(s). | ruleId=${SUBTEXT_ID}. Rule: DO NOT explain the subtext. If the reader needs it explained, the dialogue is not doing its job. Offending text: "It shimmered faintly under the dim light, a subtle disruption to what was otherwise perfectly familiar." | confidence: medium | recurrence: 2 | source: agent:creative-prose-specialist:main | status: OPEN`;

const out1 = triage(writeInbox('a.md', [REAL]));
console.log('  ' + out1.split('\n').filter((l) => l.includes('[fix-') || l.includes('[propose-') || l.includes('[wait')).join('\n  '));
console.log('');
check('the entry is parsed', out1.includes('inbox entries: 1 total, 1 OPEN'),
  out1.split('\n').slice(0, 3).join(' | '));
check('the rule id is extracted cleanly',
  out1.includes(SUBTEXT_ID) && !out1.includes(SUBTEXT_ID + '.'),
  'the rule id picked up a trailing period');
check('the rule text is extracted',
  /rule: DO NOT explain the subtext/i.test(out1),
  'the rule text is not in the output');
check('the evidence is extracted',
  /It shimmered faintly under the dim light/.test(out1));

console.log('\n=== the recommendation is the useful one ===\n');
// The pack ALREADY states this rule -- "DO NOT explain the subtext" is
// one of its rules -- so the correction is a DETECTION gap, not a
// missing rule.
check('a correction of a rule the pack already states is fix-detection',
  out1.includes('[fix-detection]'),
  out1.split('\n').filter((l) => l.includes('[')).slice(0, 3).join(' | '));
check('and it says why',
  /ALREADY states this rule/.test(out1));

console.log('\n=== a recurrence below the threshold waits ===\n');
const LOW = '- 2026-11-05 | creative-prose | Seen once. | ruleId=R-x. Rule: DO NOT do the thing. Offending text: "something bad happened here" | confidence: low | recurrence: 1 | source: s | status: OPEN';
const out2 = triage(writeInbox('b.md', [LOW]));
check('a single sighting waits',
  out2.includes('[wait]'),
  out2.split('\n').filter((l) => l.includes('[')).slice(0, 3).join(' | '));
check('and it says why',
  /anecdote/.test(out2));

console.log('\n=== a genuine gap is proposed as a rule ===\n');
// A rule the pack does NOT state, and whose pattern the pack does not
// show. This is the case where adding a rule is the right answer.
//
// The topic has to be genuinely absent from the pack. An earlier
// version of this fixture used "DO NOT let a scene end on the same
// emotional note it began", and the triage was RIGHT to reject it as
// already-stated: the pack has "DO NOT let every scene end at the same
// emotional pitch." The fixture was wrong, not the code.
const GENUINE = '- 2026-11-05 | creative-prose | Seen twice. | ruleId=R-new. Rule: DO NOT begin a chapter with a date and time stamp. Offending text: "March 14, 1912. 6:40 a.m. The door opened." | confidence: medium | recurrence: 3 | source: s | status: OPEN';
const out3 = triage(writeInbox('c.md', [GENUINE]));
console.log('  ' + out3.split('\n').filter((l) => l.includes('[fix-') || l.includes('[propose-')).join('\n  '));
check('a genuine gap is propose-rule',
  out3.includes('[propose-rule]'),
  out3.split('\n').filter((l) => l.includes('[')).slice(0, 3).join(' | '));

console.log('\n=== the rule id is the strongest signal ===\n');
// A correction whose ruleId IS in the pack, even though its wording is
// almost nothing like the pack's rule text. The id is exact.
const BYID = `- 2026-11-05 | creative-prose | Seen twice. | ruleId=${ADJECTIVES_ID}. Rule: Keep modifier count low. Offending text: "a tall dark narrow winding ancient rotting wooden gate" | confidence: medium | recurrence: 2 | source: s | status: OPEN`;
const out3b = triage(writeInbox('c2.md', [BYID]));
check('a known ruleId is fix-detection even with different wording',
  out3b.includes('[fix-detection]'),
  out3b.split('\n').filter((l) => l.includes('[')).slice(0, 3).join(' | '));

console.log('\n=== an unknown ruleId does not by itself mean "stated" ===\n');
// ruleId=R-new is not in the pack, so the id signal does not fire and
// the fallback word overlap decides.
const UNKNOWNID = '- 2026-11-05 | creative-prose | Seen twice. | ruleId=R-does-not-exist-xyz. Rule: DO NOT begin a chapter with a date and time stamp. Offending text: "March 14, 1912. 6:40 a.m. The door opened." | confidence: medium | recurrence: 3 | source: s | status: OPEN';
const out3c = triage(writeInbox('c3.md', [UNKNOWNID]));
check('an unknown ruleId falls through to the word check',
  out3c.includes('[propose-rule]'),
  out3c.split('\n').filter((l) => l.includes('[')).slice(0, 3).join(' | '));

console.log('\n=== an entry the pack already has is not proposed again ===\n');
check('the pack already states "DO NOT explain the subtext"',
  (() => {
    const { SyntaxisRuntime } = require(path.join(ROOT, 'runtime/js/syntaxis-runtime.js'));
    const t = new SyntaxisRuntime(path.join(ROOT, 'packs/creative-prose')).load().inject();
    return /DO NOT explain the subtext/.test(t);
  })(),
  'the pack text does not contain the rule -- the test premise is wrong');

console.log('\n=== the triage is ordered by what a human should do first ===\n');
const out4 = triage(writeInbox('d.md', [LOW, GENUINE, REAL]));
const order = out4.split('\n')
  .map((l) => (l.match(/\[(propose-rule|fix-pack-conflict|fix-detection|wait)\]/) || [])[1])
  .filter(Boolean);
console.log('  order: ' + order.join(' -> '));
check('propose-rule comes before wait',
  order.indexOf('propose-rule') < order.indexOf('wait'),
  order.join(' -> '));

console.log('\n=== it never recommends a rule the pack already states ===\n');
check('the fix-detection entry is last or near-last',
  order.indexOf('fix-detection') >= order.indexOf('propose-rule'),
  order.join(' -> '));

fs.rmSync(tmp, { recursive: true, force: true });
console.log(`\n  passed ${PASS}, failed ${FAIL}`);
if (FAIL > 0) process.exit(1);
