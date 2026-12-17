#!/usr/bin/env node
"use strict";

/**
 * Test the norns correction consumer.
 *
 * WHY THIS IS PROTECTED
 *
 * MEASURED 2026-11-05: the norns inbox held 11 OPEN corrections and
 * NOTHING consumed them. The fold-back triage was the wrong consumer
 * for them -- it asks "does this restate a pack rule?", and the answer
 * for all 11 was "no", so all 11 came back `wait` and the inbox stayed
 * where it was.
 *
 * The consumer exists to tell FOUR things apart, and each class has a
 * different consequence:
 *
 *   already-stated   the pack needs a CHECK for a rule it already has
 *   candidate-rule   the pack may need a NEW rule -- a person must judge
 *   one-off-fix      it is fixed already; it can be CLOSED
 *   unverified       it needs a HUMAN
 *
 * The tests here hold the classification honest, and they hold the
 * inbox parser honest -- the norns inbox's header block is the trap.
 *
 * Run: node scripts/test_consume_norns_corrections.js
 */

/* global __dirname */
const fs = require("fs");
const os = require("os");
const path = require("path");
const { execFileSync } = require("child_process");

const ROOT = path.resolve(__dirname, "..");
const SCRIPT = path.join(ROOT, "scripts", "consume_norns_corrections.js");
const NORNS_PACK = path.join(ROOT, "packs", "norns-lua");

/**
 * Resolve a rule id by a fragment of the rule's own TEXT.
 *
 * This test used to hard-code the ids it expected:
 *   'R-norns-clock-call-read-clock'
 *   'R-norns-clock-function-clock-transport'
 *
 * That is exactly what the rule-id audit forbids -- a hard-coded id is
 * a silent breakage point, because an id that still EXISTS can mean a
 * DIFFERENT rule after the sidecar is rebuilt. The test's whole point
 * is that the consumer names the prohibition rather than the code
 * example; asserting that by id weakens it into asserting that a
 * particular string appears.
 *
 * So the ids are resolved from the sidecar by text, and the fragment
 * must match exactly one rule. If the pack changes, the test fails
 * loudly instead of quietly asserting the wrong thing.
 */
function ruleIdByTextFragment(fragment) {
  const sidecar = JSON.parse(
    fs.readFileSync(path.join(NORNS_PACK, "rules.json"), "utf8"),
  );
  const norm = (s) =>
    String(s || "")
      .replace(/\s+/g, " ")
      .trim()
      .toLowerCase();
  const hits = sidecar.rules.filter((r) =>
    norm(r.text).includes(norm(fragment)),
  );
  if (hits.length !== 1) {
    throw new Error(
      `fragment ${JSON.stringify(fragment)} matched ${hits.length} rules ` +
        `(expected 1): ${hits.map((h) => h.id).join(", ")}`,
    );
  }
  return hits[0].id;
}

const PROHIBITION_RULE_ID = ruleIdByTextFragment(
  "call or read clock.transport",
);
const EXAMPLE_RULE_ID = ruleIdByTextFragment("function clock.transport.start");

let PASS = 0;
let FAIL = 0;
function check(name, condition, detail = "") {
  if (condition) {
    PASS++;
    console.log(`  [PASS] ${name}`);
  } else {
    FAIL++;
    console.log(`  [FAIL] ${name}${detail ? " — " + detail : ""}`);
  }
}

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "norns-consume-"));
const INBOX = path.join(tmp, "lexicon-inbox.md");

function writeInbox(entries, header = true) {
  const head = header
    ? [
        "# lexicon-inbox — corrections and gaps found while using the norns skills",
        "",
        "Format: `date | skill | detection | suggested DO NOT / correction | confidence | recurrence | source | status`",
        "",
        "- **confidence**: low | medium | high — how established the pattern is",
        "- **recurrence**: integer count of independent observations.",
        "- **source**: where the correction was observed.",
        "- **status**: OPEN (pending review), [FOLDED YYYY-MM-DD]",
        "",
        "---",
        "",
      ]
    : [];
  fs.writeFileSync(INBOX, head.concat(entries).join("\n") + "\n");
}

function consume(pack = "packs/norns-lua", extra = []) {
  const out = execFileSync(
    "node",
    [
      SCRIPT,
      "--pack",
      path.join(ROOT, pack),
      "--inbox",
      INBOX,
      "--dry-run",
      ...extra,
    ],
    { encoding: "utf8" },
  );
  return out;
}

console.log("=== the header block is not an entry ===\n");

{
  writeInbox([
    "- 2026-11-05 | norns-clock | A failure. | Correction from the specialist: Fixed the thing. | confidence: low | recurrence: 1 | source: s | status: OPEN",
  ]);
  const out = consume();
  check(
    "it counts one OPEN correction, not the header lines",
    /inbox: 1 entries, 1 OPEN/.test(out),
    out.split("\n").slice(0, 3).join(" | "),
  );
  check(
    "no section is named after a markdown header",
    !out
      .split("\n")
      .some((l) => /^\s*\[.*\]\s+\*\*|^\s*\[.*\]\s+\w+\*\*:/.test(l)),
    "a header line became a section name",
  );
  check(
    "the only skill named is the one in the entry",
    (out.match(/^\s*\[[a-z-]+\]\s+\S+/gm) || []).every((l) =>
      /norns-clock/.test(l),
    ),
    "a section name came from the header block",
  );
  check("the skill is read from the entry", /\[.*\] norns-clock/.test(out));
}

console.log("\n=== the four classes ===\n");

{
  writeInbox([
    // ALREADY-STATED: names clock.transport, which a pack rule forbids.
    "- 2026-11-05 | norns-clock | A failure. | Correction from the specialist: Deleted calls to clock.transport.start() and clock.transport.stop(). | confidence: low | recurrence: 2 | source: s | status: OPEN",
    // ONE-OFF-FIX: fixed ONE named function.
    "- 2026-11-05 | norns-engine-interface | A failure. | Correction from the specialist: Added the missing `get_random_note` function, ensuring it picks a note from the sequence table. | confidence: low | recurrence: 1 | source: s | status: OPEN",
    // UNVERIFIED: the specialist flagged it.
    "- 2026-11-05 | norns-engine-interface | A failure (UNVERIFIED). | Correction from the specialist: Removed engine.release(0.1) inside the else branch of play_pattern. Status: UNVERIFIED. | confidence: low | recurrence: 1 | source: s | status: OPEN",
    // RECURRING, but naming something the pack FORBIDS. This is the
    // important distinction: the pack already says "DO NOT call or read
    // clock.transport.* yourself", and the model did it AGAIN. So the
    // pack does not need a new rule -- it needs a CHECK. The recurrence
    // makes the detection gap WORSE, not the rule missing.
    "- 2026-11-05 | norns-clock | A failure. | Correction from the specialist: Transport confusion RECURRED in the correction cycle; the model used clock.transport.start() again. | confidence: medium | recurrence: 3 | source: s | status: OPEN",
    // RECURRING, naming something the pack does NOT address. No
    // identifier matches a rule, and the word "RECURRED" marks it as a
    // pattern rather than a one-off fix.
    "- 2026-11-05 | norns-params | A failure. | Correction from the specialist: The parameter group name was RECURRED wrongly again; it should match the eng_ prefix. | confidence: medium | recurrence: 3 | source: s | status: OPEN",
  ]);
  const out = consume();

  check(
    "an already-stated correction is classified as already-stated",
    /\[already-stated\]/.test(out),
    out
      .split("\n")
      .filter((l) => l.includes("["))
      .slice(0, 5)
      .join(" | "),
  );
  check(
    "a one-off fix is classified as one-off-fix",
    /\[one-off-fix\]/.test(out),
  );
  check(
    "an unverified correction is classified as unverified",
    /\[unverified\]/.test(out),
  );
  check(
    "a recurring correction about something the pack does not forbid is candidate-rule",
    /\[candidate-rule\]/.test(out),
    "a recurring mistake with no matching rule is worth a rule",
  );

  check(
    "it reports what the inbox still owes",
    /need a CHECK/.test(out) &&
      /need a NEW rule/.test(out) &&
      /need a HUMAN/.test(out) &&
      /can be CLOSED/.test(out),
    "the summary must account for all four classes",
  );
}

console.log("\n=== a prohibition outranks a code example ===\n");

{
  writeInbox([
    "- 2026-11-05 | norns-clock | A failure. | Correction from the specialist: Deleted calls to clock.transport.start() and clock.transport.stop(). | confidence: low | recurrence: 2 | source: s | status: OPEN",
  ]);
  const out = consume();

  // MEASURED 2026-11-05: BOTH a prohibition and a code example contain
  // "clock.transport". The first match won and it was the example, so
  // the consumer named a rule whose text is a snippet of Lua.
  check(
    "it names the PROHIBITION rule, not the code example",
    out.includes(PROHIBITION_RULE_ID),
    "the named rule was: " + (/R-norns-[a-z-]+/.exec(out) || ["(none)"])[0],
  );
  check(
    "it does not name the code-example rule",
    !out.includes(EXAMPLE_RULE_ID),
  );
  check(
    "the named rule reads as a prohibition",
    /DO NOT/i.test(out.split("\n").find((l) => l.includes("rule:")) || ""),
    "the rule line should quote a DO NOT",
  );
}

console.log("\n=== it closes one-off fixes only with --apply ===\n");

{
  writeInbox([
    "- 2026-11-05 | norns-engine-interface | A failure. | Correction from the specialist: Added the missing `get_random_note` function, ensuring it picks a note from the sequence table. | confidence: low | recurrence: 1 | source: s | status: OPEN",
    "- 2026-11-05 | norns-clock | A failure. | Correction from the specialist: Deleted calls to clock.transport.start() and clock.transport.stop(). | confidence: low | recurrence: 2 | source: s | status: OPEN",
  ]);

  const before = fs.readFileSync(INBOX, "utf8");
  consume();
  check(
    "without --apply the inbox is untouched",
    fs.readFileSync(INBOX, "utf8") === before,
  );
  check("it says the fixes could be closed", /could be closed/.test(consume()));

  // Now with --apply.
  execFileSync(
    "node",
    [
      SCRIPT,
      "--pack",
      path.join(ROOT, "packs/norns-lua"),
      "--inbox",
      INBOX,
      "--apply",
    ],
    { encoding: "utf8" },
  );
  const after = fs.readFileSync(INBOX, "utf8");
  // Per LINE, not across the whole file: a [\s\S]*? span matches the
  // NEXT entry's status, so the first version of this assertion
  // reported a failure that was not there.
  const lineOf = (needle) =>
    after.split("\n").find((l) => l.includes(needle)) || "";
  const oneOffLine = lineOf("Added the missing");
  const alreadyLine = lineOf("Deleted calls to clock.transport");

  check(
    "--apply closes the one-off fix",
    oneOffLine.includes("[FOLDED") && !oneOffLine.includes("status: OPEN"),
    `the one-off line is: ${oneOffLine.slice(-60)}`,
  );
  check(
    "--apply leaves the already-stated correction OPEN",
    alreadyLine.includes("status: OPEN"),
    `the already-stated line is: ${alreadyLine.slice(-60)}`,
  );
  check("the closed entry is marked FOLDED", /\[FOLDED/.test(after));
  check(
    "the closed entry keeps its date",
    /\[FOLDED 2026-11-05\]/.test(oneOffLine),
    `the one-off line is: ${oneOffLine.slice(-60)}`,
  );
}

console.log("\n=== it refuses a pack with no rules ===\n");

{
  writeInbox([
    "- 2026-11-05 | norns-clock | A failure. | Correction from the specialist: Fixed it. | confidence: low | recurrence: 1 | source: s | status: OPEN",
  ]);
  // A pack directory with no rules.json.
  const emptyPack = path.join(tmp, "empty-pack");
  fs.mkdirSync(emptyPack, { recursive: true });
  fs.writeFileSync(
    path.join(emptyPack, "validation.json"),
    JSON.stringify({ packId: "empty-pack", checks: [] }),
  );

  let failed = false;
  let msg = "";
  try {
    execFileSync(
      "node",
      [SCRIPT, "--pack", emptyPack, "--inbox", INBOX, "--dry-run"],
      { encoding: "utf8", stdio: "pipe" },
    );
  } catch (e) {
    failed = true;
    msg = (e.stdout || "") + (e.stderr || "");
  }
  check(
    "it refuses a pack with no rule sidecar",
    failed,
    "it should fail rather than classify against nothing",
  );
  check(
    "it says what to do about it",
    /build_rules_sidecar/.test(msg),
    msg.slice(0, 140),
  );
}

fs.rmSync(tmp, { recursive: true, force: true });
console.log(`\n  passed ${PASS}, failed ${FAIL}`);
if (FAIL > 0) process.exit(1);
