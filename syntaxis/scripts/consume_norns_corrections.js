#!/usr/bin/env node
'use strict';

/**
 * Consume the norns specialist's corrections.
 *
 * WHY THIS EXISTS
 *
 * MEASURED 2026-11-05: the norns inbox held 11 OPEN corrections and
 * nothing consumed them. The fold-back triage was the wrong consumer:
 * it asks "does this correction restate a rule the pack already
 * states?", and the answer for all 11 was "no" -- so all 11 came back
 * `wait`, and the inbox stayed where it was.
 *
 * THE REASON THE TRIAGE SAID `wait` IS THE POINT.
 *
 * The norns specialist's corrections are not craft-rule violations.
 * They are FIXES TO ITS OWN CODE, and it reports them because it has
 * the device feedback and the judgement:
 *
 *   "Removed engine.release(0.1) inside the else branch of play_pattern"
 *   "Moved get_random_note above play_pattern to ensure it is visible"
 *   "Deleted calls to clock.transport.start() and clock.transport.stop()"
 *
 * The first two are fixes to one script. There is no craft rule to
 * write -- the script was wrong and the script is now right. The third
 * is different: it reveals that the model did something the pack
 * FORBIDS, and the pack's rules already say so.
 *
 * So a correction in this inbox can be one of FOUR things, and the
 * consumer has to tell them apart:
 *
 *   ALREADY-STATED   the correction shows the model doing something a
 *                    pack rule already forbids. The pack does not need
 *                    a new rule -- but the rule needed a CHECK, because
 *                    the model did it anyway.
 *
 *   CANDIDATE-RULE   the correction shows a PATTERN of mistake that the
 *                    pack does not address at all. This is the case
 *                    worth a rule.
 *
 *   ONE-OFF-FIX      the correction is a fix to a single script. No
 *                    rule. It is CLOSED, and saying so is the useful
 *                    thing -- an inbox of 11 open entries that are all
 *                    already fixed is noise, not work.
 *
 *   UNVERIFIED       the specialist flagged it as unverified. It needs
 *                    a human, not a rule.
 *
 * The distinction between ALREADY-STATED and CANDIDATE-RULE is the one
 * that needs judgement, and this script makes it MECHANICALLY WHERE IT
 * CAN and says plainly where it cannot.
 *
 * WHAT IT WRITES
 *
 * Nothing in the pack. It produces a REPORT -- what each correction
 * is, what should happen to it, and what the inbox still owes -- and it
 * updates the inbox's STATUS so that resolved corrections stop
 * looking like work. A correction that is closed should say it is
 * closed; leaving it OPEN forever is how an inbox fills with entries
 * nobody reads.
 *
 * Usage:
 *   node scripts/consume_norns_corrections.js \
 *     --pack <pack-dir> --inbox <path> [--out <path>] [--apply] [--dry-run]
 *
 * Exit codes: 0 = report produced, 1 = error.
 */

const fs = require('fs');
const path = require('path');

function parseArgs(argv) {
  const out = { apply: false, dryRun: false };
  for (let i = 2; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--pack') out.pack = argv[++i];
    else if (a === '--inbox') out.inbox = argv[++i];
    else if (a === '--out') out.out = argv[++i];
    else if (a === '--apply') out.apply = true;
    else if (a === '--dry-run') out.dryRun = true;
  }
  return out;
}

/**
 * THE FOUR CLASSES, and how each is decided.
 *
 * The order matters: the cheapest and most certain test runs first.
 */
const CLASSES = {
  'already-stated': 'The correction shows the model doing something a pack rule already forbids. The pack needs a CHECK, not a rule.',
  'candidate-rule': 'The correction shows a pattern of mistake the pack does not address. This is worth a rule.',
  'one-off-fix': 'A fix to a single script. No craft rule applies; it is already fixed.',
  'unverified': 'The specialist flagged it as unverified. It needs a human, not a rule.',
};

/**
 * Parse the norns inbox.
 *
 * The norns format differs from the prose one in three ways that
 * matter:
 *
 *   - entries may carry a STATUS in brackets after the date
 *     ("2026-07-17 [FOLDED 2026-07-17] | skill | ...")
 *   - the detection text says "Correction from the specialist: ..."
 *   - the header block's definition lines start with a dash
 *
 * The header lines are the trap. The first version of a norns parser
 * read them as skill names and produced nine sections named after
 * markdown bold.
 */
function parseInbox(text) {
  const entries = [];
  for (const line of text.split('\n')) {
    const t = line.trim();
    if (!t.startsWith('-')) continue;
    if (/^-\s*\*\*/.test(t)) continue;           // a header definition line
    if (!/^-\s*\d{4}-\d{2}-\d{2}\b/.test(t)) continue;  // not an entry

    const dateM = /^-\s*(\d{4}-\d{2}-\d{2})/.exec(t);
    if (!dateM) continue;
    const date = dateM[1];

    const rest = t.slice(dateM[0].length);
    const statusM = /^\s*(\[[^\]]*\])/.exec(rest);
    const bracketStatus = statusM ? statusM[1] : null;
    const afterStatus = statusM ? rest.slice(statusM[0].length) : rest;

    const fields = afterStatus.split('|').map((f) => f.trim());
    const skill = fields.find((f) => f && !/^\[.*\]$/.test(f)) || '';
    if (!skill) continue;

    const tail = fields.slice(1).join(' | ');
    const confM = /\bconfidence:\s*(low|medium|high)\b/i.exec(tail);
    const recM = /\brecurrence:\s*(\d+)/i.exec(tail);
    const openM = /\bstatus:\s*(\[[^\]]*\]|OPEN)\b/i.exec(tail);
    const unverified = /\bUNVERIFIED\b/.test(tail);

    // The correction itself.
    const corrM = /Correction from the specialist:\s*(.+?)(?=\s*(?:\||\bconfidence:|\brecurrence:|\bstatus:|\bsource:))/i.exec(tail);

    entries.push({
      line: t,
      date,
      skill,
      status: openM ? openM[1] : bracketStatus,
      open: openM ? /OPEN/i.test(openM[1]) : false,
      confidence: confM ? confM[1].toLowerCase() : null,
      recurrence: recM ? Number(recM[1]) : null,
      unverified,
      correction: corrM ? corrM[1].trim() : tail,
    });
  }
  return entries;
}

const contentWords = (s) => new Set((String(s || '').toLowerCase().match(/[a-z_]{4,}/g) || []));

/**
 * Does the correction show the model doing something a pack rule
 * already forbids?
 *
 * The word-overlap is a WEAK signal on its own -- it matched a
 * date-stamp rule against a rule about shifting voices, on the words
 * "begin" and "time". So it is only trusted above a high threshold,
 * and the RESULT says how confident it is.
 *
 * The stronger signal is a TOKEN MATCH on a code identifier. The norns
 * corrections name real API calls ("engine.release", "clock.transport.
 * start") and real function names, and the pack's rules name the same
 * ones. When the identifiers match, the correction is restating a rule
 * the pack states -- and that is EXACT, not a guess.
 */
function againstPack(correction, rules) {
  const identifiers = new Set(
    (String(correction).match(/[a-z_]+\.[a-z_]+/g) || []).map((s) => s.toLowerCase()));
  const cw = contentWords(correction);

  let best = null;
  let bestScore = 0;

  for (const rule of rules) {
    // Signal 1: a code identifier appears in both.
    let identifierHit = null;
    for (const id of identifiers) {
      if (rule.text.toLowerCase().includes(id)) { identifierHit = id; break; }
    }
    // Signal 2: content-word overlap.
    const pw = contentWords(rule.text);
    let shared = 0;
    for (const w of cw) if (pw.has(w)) shared++;
    const overlap = shared / Math.max(cw.size, 1);

    // A rule that PROHIBITS is the one a correction restates. A rule
    // that is a CODE EXAMPLE is not -- an example shows the API, and a
    // correction that names the API is not restating the example.
    //
    // Measured 2026-11-05: every one of the four "already-stated"
    // corrections named `clock.transport`, and BOTH a prohibition and a
    // code example contain that string. The first match won, and it was
    // the example -- so the consumer said "the pack needs a check for
    // R-norns-clock-function-clock-transport", which is a snippet of
    // Lua, not a rule.
    //
    // So a prohibition OUTRANKS an example. A prohibition is a rule;
    // an example is documentation.
    const isProhibition = /\bDO NOT\b/i.test(rule.text);
    const score = identifierHit ? (isProhibition ? 2 : 1) : overlap * 0.5;
    if (score > bestScore) { bestScore = score; best = { rule, identifierHit, overlap, isProhibition }; }
  }
  return best;
}

/**
 * Is this a fix to ONE script, rather than a pattern?
 *
 * The norns corrections name a specific function or file: "inside the
 * else branch of play_pattern", "Moved get_random_note above
 * play_pattern". A correction about ONE named function is a fix to
 * that function.
 *
 * A correction that describes a GENERAL habit -- "the model used X
 * again", "RECURRED in correction cycle" -- is a pattern, and the pack
 * may need a rule for it.
 */
function isOneOff(correction) {
  const t = String(correction);
  // A named function or file, with an action that changed it.
  const namedThing = /\b(?:in|inside|above|below|during|from|to)\s+`?[a-z_][a-z0-9_.]*`?\b/i.test(t)
    || /`[a-z_][a-z0-9_.]*`/.test(t);
  const changed = /\b(removed|moved|deleted|added|renamed|fixed|replaced|changed|updated|swapped)\b/i.test(t);
  return namedThing && changed;
}

/**
 * The general-habit marker: the correction describes a RECURRING
 * mistake rather than a single fix.
 */
function isPattern(correction) {
  return /\b(recurr|again|again and again|kept|every time|consistently|repeatedly|twice)\b/i
    .test(String(correction));
}

function classify(entry, rules) {
  if (entry.unverified) {
    return { klass: 'unverified', rule: null, confidence: 'certain',
      why: 'the specialist flagged it as UNVERIFIED -- it needs a human, not a rule.' };
  }
  const m = againstPack(entry.correction, rules);
  if (m && m.identifierHit) {
    return {
      klass: 'already-stated', rule: m.rule, confidence: 'certain',
      why: `the correction names \`${m.identifierHit}\`, which the pack's rule "${m.rule.id}" already forbids. The pack needs a CHECK for that rule, not a new rule.`,
    };
  }
  if (isPattern(entry.correction)) {
    return {
      klass: 'candidate-rule', rule: null, confidence: 'judgement',
      why: 'the correction describes a RECURRING mistake, so it may be a pattern the pack does not address.',
    };
  }
  if (isOneOff(entry.correction)) {
    return {
      klass: 'one-off-fix', rule: null, confidence: 'likely',
      why: 'the correction fixed ONE named function. A fix to one script is not a craft rule.',
    };
  }
  return {
    klass: 'candidate-rule', rule: null, confidence: 'judgement',
    why: 'the correction does not read as a single fix and does not restate a pack rule -- it needs a person to look at it.',
  };
}

function main() {
  const args = parseArgs(process.argv);
  if (!args.pack || !args.inbox) {
    console.error('usage: --pack <pack-dir> --inbox <path> [--out <path>] [--apply] [--dry-run]');
    process.exit(1);
  }
  if (!fs.existsSync(args.inbox)) {
    console.error(`  ERROR: no inbox at ${args.inbox}`);
    process.exit(1);
  }

  const text = fs.readFileSync(args.inbox, 'utf8');
  const entries = parseInbox(text);
  const open = entries.filter((e) => e.open);

  const rulesFile = path.join(args.pack, 'rules.json');
  let rules = [];
  if (fs.existsSync(rulesFile)) {
    rules = JSON.parse(fs.readFileSync(rulesFile, 'utf8')).rules || [];
  }
  if (rules.length === 0) {
    console.error(`  ERROR: no rules in ${rulesFile}`);
    console.error('  The pack needs a rule sidecar before its corrections can be');
    console.error('  consumed. Build it: python3 scripts/build_rules_sidecar.py --pack <dir> --write');
    process.exit(1);
  }

  const classified = open.map((e) => ({ entry: e, ...classify(e, rules) }));

  const counts = {};
  for (const c of classified) counts[c.klass] = (counts[c.klass] || 0) + 1;

  console.log(`  inbox: ${entries.length} entries, ${open.length} OPEN`);
  console.log(`  pack:  ${rules.length} rules`);
  console.log('');
  console.log('=== THE OPEN CORRECTIONS ===');
  console.log('');
  for (const c of classified) {
    console.log(`  [${c.klass}] ${c.entry.skill} -- ${c.entry.date} (recurrence ${c.entry.recurrence}, confidence ${c.entry.confidence})`);
    console.log(`      ${c.entry.correction.slice(0, 105)}`);
    console.log(`      ${c.why}`);
    if (c.rule) console.log(`      rule: ${c.rule.text.slice(0, 100)}`);
    console.log('');
  }

  console.log('=== SUMMARY ===');
  for (const k of Object.keys(CLASSES)) {
    if (counts[k]) console.log(`  ${k}: ${counts[k]}`);
  }
  console.log('');

  // WHAT THE INBOX STILL OWES.
  const needsCheck = classified.filter((c) => c.klass === 'already-stated');
  const needsRule = classified.filter((c) => c.klass === 'candidate-rule');
  const needsHuman = classified.filter((c) => c.klass === 'unverified');
  const closed = classified.filter((c) => c.klass === 'one-off-fix');

  console.log('=== WHAT THE INBOX STILL OWES ===');
  console.log(`  ${needsCheck.length} need a CHECK for a rule the pack already states`);
  console.log(`  ${needsRule.length} may need a NEW rule (a person must judge)`);
  console.log(`  ${needsHuman.length} need a HUMAN (flagged unverified)`);
  console.log(`  ${closed.length} are one-off fixes and can be CLOSED`);
  console.log('');

  if (needsCheck.length) {
    console.log('  THE CHECKS THAT ARE MISSING:');
    for (const c of needsCheck) {
      console.log(`    ${c.rule.id}`);
      console.log(`      "${c.entry.correction.slice(0, 95)}"`);
    }
    console.log('');
  }

  // Closing a one-off fix means changing the inbox's status. That is a
  // WRITE to the specialist's file, so it is opt-in.
  if (args.apply && closed.length) {
    let updated = text;
    let changed = 0;
    for (const c of closed) {
      const stamp = c.entry.date;
      const marker = '| status: OPEN';
      // The parsed line is TRIMMED, but the file's line is not, so an
      // includes() on the trimmed text never matched and nothing was
      // ever closed. The first version of this silently closed 0.
      //
      // So the replacement is done on the parsed line and the ORIGINAL
      // is located by a stable prefix of it -- the date and skill, which
      // together identify the entry.
      const original = text.split('\n').find((l) => l.trim() === c.entry.line);
      if (!original) continue;
      if (!original.includes(marker)) continue;
      updated = updated.replace(original, original.replace(marker, `| status: [FOLDED ${stamp}]`));
      changed++;
    }
    if (!args.dryRun) {
      fs.writeFileSync(args.inbox, updated);
      console.log(`  closed ${changed} one-off fix(es) in ${args.inbox}`);
      if (changed !== closed.length) {
        console.log(`  NOTE: ${closed.length - changed} could not be located in the file.`);
      }
    } else {
      console.log(`  (dry run — would close ${changed} one-off fix(es))`);
    }
  } else if (closed.length) {
    console.log(`  ${closed.length} one-off fix(es) could be closed. Re-run with --apply to close them.`);
    console.log('');
  }

  const out = {
    inbox: args.inbox,
    pack: path.basename(args.pack),
    openCorrections: open.length,
    counts,
    corrections: classified.map((c) => ({
      date: c.entry.date,
      skill: c.entry.skill,
      correction: c.entry.correction,
      classification: c.klass,
      confidence: c.confidence,
      ruleId: c.rule ? c.rule.id : null,
      why: c.why,
    })),
  };
  if (args.out) {
    fs.writeFileSync(args.out, JSON.stringify(out, null, 2) + '\n');
    console.log(`  wrote ${args.out}`);
  }
}

if (require.main === module) main();
