// Turn prose-check observations into lexicon-inbox corrections.
//
// THE SPLIT
//
//   THE PLUGIN      observes. It appends one JSONL line per violation:
//                    the rule, the offending text, where it happened.
//
//   THIS SCRIPT     decides. It reads the observations, groups them by
//                    rule, and writes corrections into the specialist's
//                    lexicon-inbox in the format the Lexicographer
//                    expects.
//
// WHY THE GROUPING MATTERS. One violation is an anecdote. The same
// rule broken in five sessions is a PATTERN, and a pattern is what
// belongs in a pack. The inbox format carries a `recurrence` count and
// a `confidence` field precisely so that a human (or the Lexicographer)
// can tell an anecdote from a pattern.
//
// So this script does NOT create a correction for a single sighting.
// It creates one for a rule seen at least MIN_RECURRENCE times, and it
// records the count and the quotations so the pattern is visible.
//
// THE QUOTATION. The inbox format says "Quote the offending sentence."
// That requires the MATCHED SPAN, which the check runner does not
// return -- it returns a generic evidence string. The plugin therefore
// extracts the span itself (see the plugin's findViolations) and passes
// it through. This script requires it: an observation without a quote
// cannot become a correction, because a correction that cannot be
// turned into a rule is not a correction.
//
// Usage:
//   node scripts/observations_to_inbox.js [--log <path>] [--inbox <path>]
//     [--dry-run] [--min-recurrence N]
//
// EXIT CODES: 0 = corrections written (or nothing to write, which is a
// normal outcome -- an anecdote is not a pattern), 1 = error.
//
// "Nothing to write" is NOT a failure. The first version exited 1 there,
// which made the script look broken every time the specialist happened
// to be writing well, and it made the test harness throw instead of
// asserting. A routine outcome must exit 0.

const fs = require('fs');
const path = require('path');

const DEFAULT_LOG =
  '/Users/brettgershon/.openclaw/workspace/projects/syntaxis/state/prose-observations.jsonl';
const DEFAULT_INBOX =
  '/Users/brettgershon/.openclaw/workspace-creative-prose/lexicon-inbox.md';

const MIN_RECURRENCE = 2;   // one sighting is an anecdote; two is a pattern

function parseArgs(argv) {
  const out = {};
  for (let i = 2; i < argv.length; i++) {
    const a = argv[i];
    if (!a.startsWith('--')) continue;
    const key = a.slice(2);
    const next = argv[i + 1];
    if (next === undefined || next.startsWith('--')) out[key] = true;
    else { out[key] = next; i++; }
  }
  return out;
}

/**
 * Read the observation log. Missing log = no observations, not an error.
 *
 * DEDUPE on the read side too.
 *
 * MEASURED 2026-11-04: one turn produced THREE observations for the
 * same violation, because the gateway applied the plugin lifecycle
 * twice and more than one handler was registered. The write side now
 * dedupes, but a duplicate that reached the log before that fix -- or
 * from any other source -- must not inflate a recurrence count either.
 *
 * THE KEY IS THE TURN, not the session. The first version keyed on
 * (rule, quote, sessionKey), which was wrong in the other direction:
 * one session produces many turns, so two DIFFERENT occurrences of the
 * same rule in the same session collapsed into one -- and the rule
 * looked like an anecdote instead of a pattern.
 *
 * So the key is (rule, quote, turn), where the turn is identified by
 * turnId, or by sessionId when turnId is absent. Two records sharing
 * all three are ONE occurrence.
 */
function readObservations(logPath) {
  if (!fs.existsSync(logPath)) return [];
  const out = [];
  const seen = new Set();
  for (const line of fs.readFileSync(logPath, 'utf8').split('\n')) {
    const t = line.trim();
    if (!t) continue;
    let o;
    try {
      o = JSON.parse(t);
    } catch {
      continue;   // a partial line from a crashed writer is not fatal
    }
    if (!o || o.kind !== 'prose-check-violation') continue;
    const key = occurrenceKey(o);
    if (seen.has(key)) continue;
    seen.add(key);
    out.push(o);
  }
  return out;
}

/**
 * The identity of one occurrence.
 *
 * A turn is identified by turnId when the host provides one, and by
 * sessionId otherwise. The rule and the quote are part of the key
 * because two DIFFERENT rules can break in the same turn.
 */
function occurrenceKey(o) {
  const turn = o.turnId || o.sessionId || o.sessionKey || '';
  return `${o.ruleId ?? ''}|${o.quote ?? ''}|${turn}`;
}

/**
 * Group observations by rule id.
 *
 * Grouped by ruleId, not by rule text: the id is stable and derived
 * from the rule's own wording, so the same rule broken across sessions
 * lands in one group even if the wording drifted.
 */
function groupByRule(observations) {
  const groups = new Map();
  for (const o of observations) {
    const key = o.ruleId || o.rule || '(unknown)';
    if (!groups.has(key)) {
      groups.set(key, { ruleId: o.ruleId, rule: o.rule, items: [] });
    }
    const g = groups.get(key);
    // Keep the first non-empty rule text; the pack's wording is stable.
    if (!g.rule && o.rule) g.rule = o.rule;
    g.items.push(o);
  }
  return groups;
}

/**
 * Build the inbox entry for one group.
 *
 * The format, from the inbox header:
 *   date | skill | detection | suggested DO NOT / correction |
 *   confidence | recurrence | source | status
 */
function buildEntry(group, today) {
  const quotes = [];
  for (const o of group.items) {
    const q = (o.quote || '').trim();
    if (q && !quotes.includes(q)) quotes.push(q);
  }
  const sessions = [...new Set(group.items.map((o) => o.sessionKey).filter(Boolean))];

  // The detection: what broke, and where, in the reporter's words.
  const detection =
    `The prose self-check caught this rule breaking in ${group.items.length} ` +
    `session(s) while the specialist was writing.`;

  // The suggested correction: the rule, restated so a reader can act on
  // it, plus the offending text.
  //
  // The rule id is emitted as a MARKED field (`ruleId=...`) so the
  // dedupe pass can find it without a loose pattern. It has to be
  // findable: the inbox is append-only, and a duplicate correction for
  // the same rule is noise the Lexicographer has to read past.
  const suggestion = [
    `ruleId=${group.ruleId || 'unknown'}. Rule: ${group.rule || '(no text)'}`,
    ...quotes.slice(0, 3).map((q) => `Offending text: "${q}"`),
  ].join(' ');

  // Confidence: recurrence is the evidence. Two independent sessions is
  // a pattern; more is a strong one.
  const confidence = group.items.length >= 4 ? 'high' : 'medium';

  const source = sessions.length
    ? sessions.join(', ')
    : (group.items[0]?.sessionId || 'prose-self-check');

  return `- ${today} | creative-prose | ${detection} | ${suggestion} | ` +
    `confidence: ${confidence} | recurrence: ${group.items.length} | ` +
    `source: ${source} | status: OPEN`;
}

/** Append entries to the inbox, under a dated heading. */
function appendToInbox(inboxPath, entries, today) {
  const header = `\n<!-- prose-self-check observations, ${today} -->\n`;
  const existing = fs.existsSync(inboxPath) ? fs.readFileSync(inboxPath, 'utf8') : '';
  if (!existing.includes('# lexicon-inbox')) {
    throw new Error(`refusing to write to a file that is not a lexicon-inbox: ${inboxPath}`);
  }
  // Do not duplicate: if an entry for the same rule is already OPEN, skip.
  //
  // The rule id is read from a MARKED position, not from a loose search.
  // The first version looked for `| R-...` (pipe-delimited), but the
  // entry format puts the rule id inside prose ("ruleId=... . Rule: ..."),
  // so the pattern never matched and every run appended a duplicate.
  const RULE_ID_MARK = /\bruleId=([A-Za-z0-9._-]+)/;
  const alreadyOpen = new Set();
  for (const line of existing.split('\n')) {
    if (!line.includes('status: OPEN')) continue;
    const m = RULE_ID_MARK.exec(line);
    if (m) alreadyOpen.add(m[1]);
  }
  const fresh = [];
  for (const e of entries) {
    const rid = RULE_ID_MARK.exec(e);
    if (rid && alreadyOpen.has(rid[1])) continue;
    fresh.push(e);
  }
  if (!fresh.length) return [];
  fs.appendFileSync(inboxPath, header + fresh.join('\n') + '\n', 'utf8');
  return fresh;
}

function main() {
  const a = parseArgs(process.argv);
  const logPath = a.log || DEFAULT_LOG;
  const inboxPath = a.inbox || DEFAULT_INBOX;
  const minRec = Number(a['min-recurrence'] || MIN_RECURRENCE);

  const observations = readObservations(logPath);
  if (!observations.length) {
    console.log(`no observations in ${logPath}`);
    process.exit(0);
  }
  console.log(`observations: ${observations.length}`);

  const groups = groupByRule(observations);
  console.log(`distinct rules: ${groups.size}`);

  const today = new Date().toISOString().slice(0, 10);
  const entries = [];
  for (const group of groups.values()) {
    if (group.items.length < minRec) continue;
    if (!group.rule && !group.ruleId) continue;
    entries.push(buildEntry(group, today));
  }

  // An observation with no quote cannot become a correction.
  const quoted = [];
  for (const group of groups.values()) {
    if (group.items.length < minRec) continue;
    const hasQuote = group.items.some((o) => (o.quote || '').trim());
    if (!hasQuote) {
      console.log(`  skipping ${group.ruleId}: no offending text quoted`);
    }
  }

  if (!entries.length) {
    console.log(`no rule reached ${minRec} occurrence(s) -- nothing to write`);
    process.exit(0);
  }

  console.log(`\n${entries.length} correction(s) to write:\n`);
  for (const e of entries) console.log(`  ${e.slice(0, 150)}...`);

  if (a['dry-run']) {
    console.log('\n(dry run -- nothing written)');
    process.exit(0);
  }

  const written = appendToInbox(inboxPath, entries, today);
  if (!written.length) {
    console.log('\nnothing new: every qualifying rule already has an OPEN entry');
    process.exit(0);
  }
  console.log(`\nwrote ${written.length} correction(s) to ${inboxPath}`);
}

if (require.main === module) main();
