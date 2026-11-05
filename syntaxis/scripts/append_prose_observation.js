// Append a prose-check observation to the observation log.
//
// WHY AN OBSERVATION LOG AND NOT THE INBOX DIRECTLY
//
// The Lexicographer's lexicon-inbox has a specific format and a specific
// owner: it is where corrections are TRIAGED and folded into a pack. If
// the enforcement plugin appended to it directly, the plugin would be
// making editorial decisions (what counts as a correction, what
// confidence, what recurrence count) that belong to the Lexicographer.
//
// So the split is:
//
//   THE PLUGIN   observes. It writes what it saw, mechanically: the rule
//                 that broke, the offending text, where it happened.
//   THE LEXICOGRAPHER decides. It reads the observations, groups them
//                 into corrections, and folds them into a pack.
//
// The observation log is append-only JSONL, one line per occurrence, so
// the same rule broken in ten sessions becomes TEN LINES -- and the
// recurrence count falls out of the data instead of being asserted.
//
// Usage:
//   node scripts/append_prose_observation.js --rule-id <id> --rule "<text>" \
//     --evidence "<text>" --quote "<the offending text>" \
//     --session <sessionKey> --session-id <id> [--agent <id>] [--turn <id>]
//
// With --from-jsonl <file> it reads a batch of observations and appends
// them all (used by the plugin's batch writer).

const fs = require('fs');
const path = require('path');

const DEFAULT_LOG =
  '/Users/brettgershon/.openclaw/workspace/projects/syntaxis/state/prose-observations.jsonl';

function parseArgs(argv) {
  const out = {};
  for (let i = 2; i < argv.length; i++) {
    const a = argv[i];
    if (!a.startsWith('--')) continue;
    const key = a.slice(2);
    const next = argv[i + 1];
    if (next === undefined || next.startsWith('--')) {
      out[key] = true;
    } else {
      out[key] = next;
      i++;
    }
  }
  return out;
}

function nowIso() {
  return new Date().toISOString();
}

/**
 * The observation record.
 *
 * Fields are chosen so that the Lexicographer can answer, without
 * re-running anything: which rule broke, what the offending text was,
 * where it happened, and whether this has happened before.
 */
function buildObservation(a) {
  return {
    at: nowIso(),
    kind: 'prose-check-violation',
    ruleId: a.ruleId || null,
    rule: a.rule || null,
    evidence: a.evidence || null,
    quote: a.quote || null,
    agent: a.agent || null,
    sessionKey: a.session || null,
    sessionId: a.sessionId || null,
    runId: a.runId || null,
    turnId: a.turn || null,
    pack: a.pack || 'creative-prose',
    checkKind: a.checkKind || null,
  };
}

/** Append one observation. Returns the line written. */
function append(logPath, observation) {
  fs.mkdirSync(path.dirname(logPath), { recursive: true });
  const line = JSON.stringify(observation);
  fs.appendFileSync(logPath, line + '\n', 'utf8');
  return line;
}

module.exports = { append, buildObservation, DEFAULT_LOG };

if (require.main === module) {
  const a = parseArgs(process.argv);
  const logPath = a.log || DEFAULT_LOG;

  if (a['from-jsonl']) {
    const src = fs.readFileSync(a['from-jsonl'], 'utf8');
    let n = 0;
    for (const line of src.split('\n')) {
      const t = line.trim();
      if (!t) continue;
      let obj;
      try { obj = JSON.parse(t); } catch { continue; }
      append(logPath, obj);
      n++;
    }
    console.log(`appended ${n} observation(s) to ${logPath}`);
    process.exit(0);
  }

  if (!a['rule-id'] && !a['rule']) {
    console.error('usage: --rule-id <id> --rule "<text>" [--quote <text>] [--session <key>]');
    process.exit(1);
  }

  const obs = buildObservation(a);
  append(logPath, obs);
  console.log(`appended observation to ${logPath}: ${obs.ruleId || obs.rule}`);
}
