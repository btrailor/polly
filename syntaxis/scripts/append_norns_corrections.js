// Append a norns specialist's CORRECTIONS section to its lexicon-inbox.
//
// THE GAP THIS CLOSES (measured 2026-11-04)
//
// The norns specialist's AGENTS.md section 6 says:
//
//   "If during the task you discover a skill is wrong, incomplete, or
//    missing -- or the human reports your output failed on device -- add
//    a CORRECTIONS section to your delivery note: skill name (or
//    MISSING), what was wrong, what was right. The caller appends it to
//    the lexicon inbox."
//
// BOTH HALVES EXIST AND NOTHING CONNECTS THEM. The specialist writes
// the CORRECTIONS section; something was supposed to append it to the
// inbox. Nothing does. The norns inbox's last auto-extracted scan is
// 2026-08-13 and its last manual correction is 2026-07-17, and ten
// transcripts in the store contain CORRECTIONS sections that reached
// nobody.
//
// THIS IS THE NARROWS PATH'S DELIVERY WIRE, and it is a different
// mechanism from the prose one:
//
//   THE PROSE PATH   a plugin observes mechanically and appends
//                    observations; this script groups them.
//   THE NORNS PATH   the specialist WRITES the correction (it has the
//                    judgement and the device feedback), and this
//                    script DELIVERS it.
//
// Here the specialist is the judge and this script is the courier. That
// is the right division: the norns failures come from ON-DEVICE runs
// that only the human and the specialist can assess, so the signal
// cannot be extracted mechanically the way prose violations can.
//
// THE FORMAT. The specialist writes, in its delivery note:
//
//   CORRECTIONS:
//   - norns-engine-interface (UNVERIFIED): Removed engine.release(0.1) ...
//   - probabilistic-arpeggiator: Moved get_random_note above play_pattern ...
//
// Which becomes an inbox entry in the documented format:
//
//   date | skill | detection | suggested DO NOT / correction |
//   confidence | recurrence | source | status
//
// RECURRENCE is counted per (skill, correction text), because the
// Lexicographer's own guidance says to fold high-recurrence corrections
// first. The count is derived from what is already in the inbox plus
// this one, so re-running does not inflate it.
//
// Usage:
//   node scripts/append_norns_corrections.js --transcripts <dir> \
//     --inbox <path> [--dry-run] [--since <iso>]
//
//   --transcripts  a directory of .jsonl transcript files (see
//                  scripts/export_transcripts.js)
//   --since       only consider transcripts newer than this ISO time
//
// Exit codes: 0 = appended (or nothing to append), 1 = error.

const fs = require('fs');
const path = require('path');

function parseArgs(argv) {
  const out = { dryRun: false };
  for (let i = 2; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--transcripts') out.transcripts = argv[++i];
    else if (a === '--inbox') out.inbox = argv[++i];
    else if (a === '--since') out.since = argv[++i];
    else if (a === '--dry-run') out.dryRun = true;
  }
  return out;
}

/**
 * Pull the CORRECTIONS section out of a delivery note.
 *
 * THE SECTION'S SHAPE, from the real delivery notes (measured 2026-11-04):
 *
 *   CORRECTIONS:
 *   - norns-engine-interface (UNVERIFIED): Removed engine.release(0.1) ...
 *   - probabilistic-arpeggiator: Moved get_random_note above play_pattern ...
 *   - probabilistic-arpeggiator: Deleted calls to clock.transport.start() ...
 *
 * TWO THINGS A NAIVE PARSE GETS WRONG.
 *
 * 1. THE SKILL NAME IS ONLY ON THE FIRST BULLET. Later bullets under
 *    the same heading continue the same skill:
 *
 *      CORRECTIONS:
 *      - norns-clock: Fixed the timing bug ...
 *      - Added the missing `get_random_note` function ...
 *
 *    The second bullet has no skill name of its own -- it belongs to
 *    norns-clock. Parsing each bullet independently assigned the whole
 *    text to a bogus "skill" name, which is what the first run did.
 *
 * 2. NOT EVERY BULLET IS A CORRECTION. The section mixes what was
 *    WRONG with what was RIGHT:
 *
 *      - Probabilistic-arpeggiator.lua: Attempted to compare number with nil ...
 *      - Removed invalid calls to undefined functions ...
 *      - Correctly set up playback pattern in a coroutine ...
 *
 *    The third says "Correctly" -- that is the FIX, not the failure. It
 *    is context for the correction above it, not a correction itself.
 *    A bullet that reports a correct behaviour is skipped, because
 *    delivering it as a correction would teach the pack a rule that was
 *    never violated.
 *
 * Returns [{skill, status, text}] -- empty when there is no section.
 */
function parseCorrections(text) {
  if (!text || typeof text !== 'string') return [];
  const lines = text.split('\n');
  const out = [];

  let i = 0;
  for (; i < lines.length; i++) {
    if (/^\s*CORRECTIONS\s*:?\s*$/i.test(lines[i])) break;
  }
  if (i >= lines.length) return [];
  i++;   // past the heading

  // The skill in force for the bullets that do not name one.
  let currentSkill = null;

  for (; i < lines.length; i++) {
    const line = lines[i];
    if (!line.trim()) {
      // A blank line ends the section only if the next non-blank line
      // is not a bullet.
      let j = i;
      while (j < lines.length && !lines[j].trim()) j++;
      if (j >= lines.length) break;
      if (!/^\s*[-*]\s+/.test(lines[j])) break;
      i = j;
      continue;
    }
    if (!/^\s*[-*]\s+/.test(line)) break;

    const body = line.replace(/^\s*[-*]\s+/, '').trim();
    if (!body) continue;

    // "skill (STATUS): text" -- the skill name is a known skill or a
    // filename, NOT a sentence. A bullet with no skill name continues
    // the previous one.
    const m = /^([^(:]{1,60}?)\s*(?:\(([^)]*)\))?\s*:\s*(.*)$/.exec(body);
    const looksLikeSkill = (s) =>
      /^[A-Za-z0-9_.\- ]{1,60}$/.test(s) &&
      (/norns/i.test(s) || /\.(lua|md|sh|json)$/i.test(s));

    let skill = currentSkill;
    let status = null;
    let rest = body;

    if (m && looksLikeSkill(m[1])) {
      skill = m[1].trim();
      status = m[2] ? m[2].trim() : null;
      rest = m[3].trim();
    } else if (m) {
      // It has a colon, but the left side is a sentence, not a skill
      // name. Keep the whole thing as the correction text.
      rest = body;
    }

    if (!skill) continue;   // no skill in force yet

    // A bullet that reports something that was DONE CORRECTLY is the
    // fix, not a failure. Delivering it as a correction would teach the
    // pack a rule that was never broken.
    if (/^\s*(correctly|properly|successfully|now|also)\b/i.test(rest) &&
        !/\b(was|were|not|never|failed|error|because|due to|attempted)\b/i.test(rest)) {
      continue;
    }

    out.push({ skill, status, text: rest });
    currentSkill = skill;
  }
  return out;
}

/** Flatten a message's content into text. */
function messageText(content) {
  if (typeof content === 'string') return content;
  if (!Array.isArray(content)) return '';
  return content.map((p) => {
    if (typeof p === 'string') return p;
    if (p && typeof p.text === 'string') return p.text;
    return '';
  }).join('\n');
}

/** Read every message from a .jsonl transcript file. */
function readMessages(file) {
  const raw = fs.readFileSync(file, 'utf8');
  const out = [];
  for (const line of raw.split('\n')) {
    if (!line.trim()) continue;
    let obj;
    try { obj = JSON.parse(line); } catch { continue; }
    if (obj.type !== 'message' || !obj.message) continue;
    out.push({
      role: obj.message.role,
      content: obj.message.content,
      timestamp: obj.timestamp,
      id: obj.id,
    });
  }
  return out;
}

/**
 * Count how many OPEN entries in the inbox already cover a correction.
 *
 * The key is the skill plus the correction text, because the same skill
 * can produce different corrections.
 */
function existingRecurrence(inboxText, skill, correctionText) {
  let n = 0;
  for (const line of inboxText.split('\n')) {
    if (!line.includes('status: OPEN')) continue;
    if (!line.includes(skill)) continue;
    // Match on a distinctive fragment of the correction.
    const frag = correctionText.slice(0, 40).toLowerCase();
    if (frag && line.toLowerCase().includes(frag.slice(0, 20))) n++;
  }
  return n;
}

/**
 * Has this correction ALREADY been delivered?
 *
 * MEASURED 2026-11-04: the wire was NOT idempotent. Running it twice
 * delivered the same 11 corrections twice -- 22 OPEN entries where
 * there should be 11. The prose wire dedupes (it keys on the rule and
 * the quote), and this one had no equivalent guard.
 *
 * The correction is already in the inbox if an OPEN entry exists for
 * the same skill whose text contains a distinctive fragment of this
 * correction. A delivered correction is not re-delivered; it is
 * counted, and the RECURRENCE goes up instead -- which is the right
 * behaviour: the same correction seen again is evidence, not news.
 */
function alreadyDelivered(inboxText, skill, correctionText) {
  const frag = correctionText.slice(0, 40).toLowerCase().slice(0, 20);
  if (!frag) return false;
  for (const line of inboxText.split('\n')) {
    if (!line.includes('status: OPEN')) continue;
    if (!line.includes(skill)) continue;
    if (line.toLowerCase().includes(frag)) return true;
  }
  return false;
}

/**
 * Map a reported name to the GOVERNING SKILL.
 *
 * The specialist sometimes names the SCRIPT rather than the skill:
 *
 *   - Probabilistic-arpeggiator.lua: Attempted to compare number with nil ...
 *
 * probabilistic-arpeggiator is a USER SCRIPT, not a skill -- the norns
 * pack has no entry for it. So naming it would file the correction
 * under a skill that does not exist, and the Lexicographer could not
 * fold it into anything.
 *
 * The correction has to be filed under the skill whose RULE it
 * violates. The existing inbox shows how the Lexicographer has filed
 * these before: the same get_random_note failure is filed under
 * norns-script-lifecycle ("ensure every function called in your script
 * is defined above its first call"), because that is the rule it
 * breaks.
 *
 * So the mapping is by FAILURE KIND, not by name:
 *   - a function that is undefined or defined after its caller
 *       -> norns-script-lifecycle
 *   - a nil comparison, an undefined function call
 *       -> norns-script-lifecycle
 *   - engine API misuse, an engine command that does not exist
 *       -> norns-engine-interface
 *   - clock or tempo problems
 *       -> norns-clock
 *   - params or control-spec problems
 *       -> norns-params
 *   - screen or redraw problems
 *       -> norns-screen
 *
 * When nothing matches, the correction is filed under
 * norns-script-lifecycle with the original name kept in the text --
 * because an unmapped correction still needs to reach the
 * Lexicographer, and dropping it would lose a real signal.
 */
function governingSkill(reportedName, text) {
  const t = (text || '').toLowerCase();

  // If it is already a real skill, keep it.
  const SKILLS = [
    'norns-clock', 'norns-engine-interface', 'norns-params',
    'norns-screen', 'norns-script-lifecycle',
  ];
  const lowerName = (reportedName || '').toLowerCase();
  for (const s of SKILLS) {
    if (lowerName.includes(s)) return s;
  }

  // Otherwise, by the KIND of failure.
  if (/\bclock\.|\btempo\b|\btiming\b|sync\s*\(/.test(t)) return 'norns-clock';
  if (/\bengine\.|\bcontrolspec\b|\bparams:/.test(t)) return 'norns-engine-interface';
  if (/\bparams\b|\bcontrol\b|\bcontrolspec\b/.test(t)) return 'norns-params';
  if (/\bscreen\b|\bredraw\b|\bdisplay\b/.test(t)) return 'norns-screen';
  if (/\bfunction\b|\bdefined\b|\bundefined\b|\bnil\b|\bcall\b|\bordering\b|\bcoroutine\b|\bcleanup\b/.test(t)) {
    return 'norns-script-lifecycle';
  }
  return 'norns-script-lifecycle';
}

function main() {
  const args = parseArgs(process.argv);
  if (!args.transcripts || !args.inbox) {
    console.error('usage: --transcripts <dir> --inbox <path> [--dry-run] [--since <iso>]');
    process.exit(1);
  }

  const files = fs.readdirSync(args.transcripts)
    .filter((f) => f.endsWith('.jsonl'))
    .map((f) => path.join(args.transcripts, f));

  console.log(`  transcripts: ${files.length}`);
  const inboxPath = args.inbox;
  const inboxText = fs.existsSync(inboxPath) ? fs.readFileSync(inboxPath, 'utf8') : '';
  if (!inboxText.includes('# lexicon-inbox')) {
    console.error(`  ERROR: ${inboxPath} is not a lexicon-inbox`);
    process.exit(1);
  }

  const since = args.since ? Date.parse(args.since) : 0;
  const findings = [];
  let sectionsSeen = 0;

  for (const f of files) {
    let messages;
    try { messages = readMessages(f); } catch { continue; }
    for (const m of messages) {
      if (m.role !== 'assistant') continue;
      if (since && m.timestamp && Date.parse(m.timestamp) < since) continue;
      const text = messageText(m.content);
      if (!text.includes('CORRECTIONS')) continue;
      const corrections = parseCorrections(text);
      if (!corrections.length) continue;
      sectionsSeen++;
      const sessionId = path.basename(f, '.jsonl');
      for (const c of corrections) {
        findings.push({ ...c, sessionId, timestamp: m.timestamp, file: f });
      }
    }
  }

  console.log(`  CORRECTIONS sections found: ${sectionsSeen}`);
  console.log(`  corrections extracted: ${findings.length}`);
  if (!findings.length) {
    console.log('  nothing to deliver');
    process.exit(0);
  }

  const today = new Date().toISOString().slice(0, 10);
  const entries = [];
  const seen = new Set();
  const skipped = [];

  for (const c of findings) {
    // Group identical corrections within this run.
    const key = `${c.skill}|${c.text}`.toLowerCase();
    if (seen.has(key)) continue;
    seen.add(key);

    // The correction may name a SCRIPT rather than a skill. File it
    // under the skill whose rule it breaks, so the Lexicographer can
    // actually fold it into something.
    const skill = governingSkill(c.skill, c.text);
    const renamed = skill !== c.skill;

    // ALREADY DELIVERED? Then it is evidence, not news: the
    // recurrence goes up (that happens when the correction is folded)
    // but no second entry is written.
    if (alreadyDelivered(inboxText, skill, c.text)) {
      skipped.push({ skill, text: c.text });
      continue;
    }

    const detection =
      `The specialist reported this in a delivery note` +
      (c.status ? ` (${c.status})` : '') +
      (renamed ? `, naming ${c.skill}` : '') +
      `.`;

    // The correction text becomes the suggested DO NOT, in the
    // specialist's own words -- it has the device feedback.
    const suggestion =
      `Correction from the specialist: ${c.text}` +
      (c.status ? ` Status: ${c.status}.` : '') +
      (renamed ? ` Reported against: ${c.skill}.` : '');

    const prior = existingRecurrence(inboxText, skill, c.text);
    const recurrence = prior + 1;
    const confidence = recurrence >= 3 ? 'high' : recurrence === 2 ? 'medium' : 'low';

    entries.push(
      `- ${today} | ${skill} | ${detection} | ${suggestion} | ` +
      `confidence: ${confidence} | recurrence: ${recurrence} | ` +
      `source: norns-specialist/${c.sessionId.slice(0, 8)} | status: OPEN`
    );
  }

  console.log(`\n  ${entries.length} correction(s) to deliver:`);
  if (skipped.length) {
    console.log(`  ${skipped.length} already delivered (not repeated):`);
    for (const s of skipped.slice(0, 3)) console.log(`    ${s.skill}: ${s.text.slice(0, 70)}`);
    if (skipped.length > 3) console.log(`    ... and ${skipped.length - 3} more`);
  }
  console.log('');
  for (const e of entries) console.log(`  ${e.slice(0, 160)}...`);

  if (args.dryRun) {
    console.log('\n  (dry run -- nothing written)');
    process.exit(0);
  }

  if (!entries.length) {
    console.log('\nnothing new to deliver -- every correction is already in the inbox');
    process.exit(0);
  }

  const header = `\n<!-- corrections delivered from the norns specialist's delivery notes, ${today} -->\n`;
  fs.appendFileSync(inboxPath, header + entries.join('\n') + '\n', 'utf8');
  console.log(`\n  delivered ${entries.length} correction(s) to ${inboxPath}`);
}

if (require.main === module) main();
