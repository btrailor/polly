// Export an agent's transcripts from the SQLite store as .jsonl files.
//
// WHY THIS EXISTS
//
// The norns correction loop already has a working extractor:
// scripts/scan-do-not-violations.js. It scans specialist transcripts for
// code that violates DO NOT rules and appends the findings to the
// agent's lexicon-inbox, recurrence-aware, in exactly the format the
// Lexicographer expects.
//
// It stopped working because the transcripts MOVED. The scan reads
// .jsonl files from an agent's sessions/ directory. Transcripts now live
// in the agent's SQLite store (transcript_events.event_json), and the
// sessions/ directory holds only a deleted archive.
//
// MEASURED 2026-11-04: the norns inbox's last auto-extracted scan is
// 2026-08-13, and the sessions directory has 1 deleted .jsonl and
// nothing else. Meanwhile the store holds 55 message events across 15
// sessions. The extractor was not broken -- it was pointed at an empty
// directory.
//
// So rather than rewrite the extractor, this exports the store into the
// shape it already reads. The event JSON is the SAME shape the old
// .jsonl files held:
//
//   { "type": "message", "message": { "role", "content" }, "id", "timestamp" }
//
// so the extractor needs no change at all.
//
// Usage:
//   node scripts/export_transcripts.js --agent norns-specialist --out <dir>
//   node scripts/export_transcripts.js --agent norns-specialist --out <dir> --dry-run

const fs = require('fs');
const os = require('os');
const path = require('path');
const { execFileSync } = require('child_process');

const AGENT_DB = (agent) =>
  path.join(os.homedir(), '.openclaw', 'agents', agent, 'agent', 'openclaw-agent.sqlite');

function parseArgs(argv) {
  const out = { dryRun: false };
  for (let i = 2; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--agent') out.agent = argv[++i];
    else if (a === '--out') out.out = argv[++i];
    else if (a === '--dry-run') out.dryRun = true;
  }
  return out;
}

/**
 * Read the messages for an agent, in order.
 *
 * THE SOURCE IS THE FTS TABLE, not transcript_events.
 *
 * MEASURED 2026-11-04: reading transcript_events gave 55 message
 * events across 13 sessions, but the CORRECTIONS sections -- the thing
 * the norns wire exists to deliver -- were in NEITHER. The
 * session_transcript_fts table has 41 rows across 15 sessions and
 * contains all 5 CORRECTIONS sections, in assistant messages.
 *
 * The two tables are not the same set: the FTS table is the indexed
 * transcript, and it is what the memory and search layers read, so it is
 * the right source for "what did the agent say".
 *
 * The FTS row shape is (text, session_id, message_id, role, timestamp),
 * which maps cleanly onto the .jsonl event shape the extractor reads.
 */
function readEvents(agent) {
  const db = AGENT_DB(agent);
  if (!fs.existsSync(db)) {
    console.error(`  no transcript store for agent ${agent} at ${db}`);
    return [];
  }
  // sqlite3 is read through the CLI: it keeps this script
  // dependency-free, which matters because it runs from a cron.
  //
  // NEWLINES IN THE TEXT are replaced with a placeholder before the row
  // is emitted, because sqlite3 terminates rows with a newline and the
  // CORRECTIONS sections are MULTI-LINE. Without this the sections
  // arrive shredded across rows and the parser finds nothing -- which
  // is exactly what happened on the first run.
  const NL = '␤';   // a placeholder that will not appear in the text
  const sql = `SELECT session_id, message_id, role, timestamp,
                      replace(replace(text, char(10), '${NL}'), char(13), '')
               FROM session_transcript_fts
               ORDER BY session_id, timestamp;`;
  const out = execFileSync('/usr/bin/sqlite3', [
    '-readonly', '-separator', '\x1f', db, sql,
  ], { encoding: 'utf8', maxBuffer: 64 * 1024 * 1024 });

  const rows = [];
  const seen = new Set();
  for (const line of out.split('\n')) {
    if (!line.trim()) continue;
    const parts = line.split('\x1f');
    if (parts.length < 5) continue;
    const [sessionId, messageId, role, timestamp, rawText] = parts;
    const text = (rawText || '').split(NL).join('\n');
    const key = `${sessionId}|${messageId}`;
    if (seen.has(key)) continue;
    seen.add(key);
    rows.push({
      sessionId,
      event: {
        type: 'message',
        id: messageId,
        timestamp: String(timestamp),
        message: { role, content: text },
      },
    });
  }
  return rows;
}

function main() {
  const args = parseArgs(process.argv);
  if (!args.agent || !args.out) {
    console.error('usage: --agent <id> --out <dir> [--dry-run]');
    process.exit(1);
  }

  const events = readEvents(args.agent);
  console.log(`  agent: ${args.agent}`);
  console.log(`  message events: ${events.length}`);

  // Group by session.
  const bySession = new Map();
  for (const e of events) {
    if (!bySession.has(e.sessionId)) bySession.set(e.sessionId, []);
    bySession.get(e.sessionId).push(e.event);
  }
  console.log(`  sessions: ${bySession.size}`);

  if (args.dryRun) {
    for (const [sid, evs] of bySession) {
      const roles = {};
      for (const e of evs) {
        const r = e.message?.role || '?';
        roles[r] = (roles[r] || 0) + 1;
      }
      console.log(`    ${sid}: ${evs.length} messages ${JSON.stringify(roles)}`);
    }
    console.log('\n  (dry run -- nothing written)');
    return;
  }

  fs.mkdirSync(args.out, { recursive: true });
  let written = 0;
  for (const [sessionId, evs] of bySession) {
    const body = evs.map((e) => JSON.stringify(e)).join('\n') + '\n';
    const file = path.join(args.out, `${sessionId}.jsonl`);
    fs.writeFileSync(file, body, 'utf8');
    written++;
  }
  console.log(`  wrote ${written} transcript file(s) to ${args.out}`);
}

if (require.main === module) main();
