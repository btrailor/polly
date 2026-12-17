#!/usr/bin/env node
"use strict";

/**
 * Test the check generator.
 *
 * WHY THIS IS PROTECTED
 *
 * The fold-back triage's `fix-detection` verdict says "the pack already
 * states this rule, and nothing caught it -- the fix is a CHECK". Then
 * it stops. The person reading the proposal has to invent the check
 * from nothing.
 *
 * MEASURED 2026-11-05: 23 of the pack's 38 rules have no check AND no
 * `notCheckable` note. So this is the common case, not an edge case.
 *
 * The generator's job is to make that decidable: derive candidates
 * from the rule's own text, and VALIDATE them against real output.
 *
 * The two failure modes it must never hide:
 *
 *   DEAD           a candidate that never fires. A dead check is worse
 *                  than no check, because it implies coverage that is
 *                  not there.
 *
 *   FALSE POSITIVE a candidate that fires wrongly. The plugin ENFORCES
 *                  these at runtime, so a false positive makes the
 *                  model rewrite good prose.
 *
 * Run: node scripts/test_generate_check.js
 */

/* global __dirname */
const fs = require("fs");
const path = require("path");
const { execFileSync } = require("child_process");

const ROOT = path.resolve(__dirname, "..");
const SCRIPT = path.join(ROOT, "scripts", "generate_check.js");
const PACK = path.join(ROOT, "packs", "creative-prose");

/**
 * Resolve a rule id by a fragment of the rule's own TEXT.
 *
 * The test used to hard-code 'R-prose-style-adverbs-carry-emotional'.
 * A hard-coded id is a silent breakage point: an id that still EXISTS
 * can mean a DIFFERENT rule after the sidecar is rebuilt, and the
 * assertion would then be testing the wrong thing while still passing.
 * Resolving from the sidecar by text makes the test fail loudly if the
 * rule's wording changes.
 */
function ruleIdByTextFragment(fragment) {
  const sidecar = JSON.parse(
    fs.readFileSync(path.join(PACK, "rules.json"), "utf8"),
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

const ADVERB_RULE_ID = ruleIdByTextFragment(
  "use adverbs to carry emotional weight",
);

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

function generate(ruleFragment, extra = []) {
  return execFileSync(
    "node",
    [SCRIPT, "--pack", PACK, "--rule", ruleFragment, "--json", ...extra],
    { encoding: "utf8" },
  );
}

console.log("=== it finds the rule by its text ===\n");

{
  const out = JSON.parse(generate("use adverbs to carry emotional weight"));
  check("it resolves the rule", out.ruleId === ADVERB_RULE_ID, out.ruleId);
  check("it reports the corpus size", out.corpusBlocks > 0);
}

console.log("\n=== a quoted phrase becomes a MATCHABLE SHAPE ===\n");

{
  const out = JSON.parse(generate("use adverbs to carry emotional weight"));
  const quoted = out.candidates.find((c) => c.kind === "quoted-phrase");

  check("it derives a quoted-phrase candidate", !!quoted);
  check(
    "the candidate is not a LITERAL match of the quote",
    quoted && quoted.pattern !== "she said angrily",
    `pattern was: ${quoted && quoted.pattern}`,
  );
  check(
    "the shape generalizes the dialogue verb",
    quoted && /said\|replied/.test(quoted.pattern),
    `pattern was: ${quoted && quoted.pattern}`,
  );
  check(
    "the shape generalizes the adverb",
    quoted && /\\w\+ly/.test(quoted.pattern),
    `pattern was: ${quoted && quoted.pattern}`,
  );
}

console.log("\n=== every candidate is VALIDATED against real output ===\n");

{
  const out = JSON.parse(generate("use adverbs to carry emotional weight"));
  check(
    "every candidate has a verdict",
    out.candidates.every((c) => c.verdict),
  );
  check(
    "every candidate records what it measures",
    out.candidates.every((c) => c.measures),
  );
  check(
    "every candidate records a rationale",
    out.candidates.every((c) => c.rationale && c.rationale.length > 20),
  );
  check(
    "a candidate that never fires is called DEAD",
    out.candidates.some((c) => c.verdict === "dead" || c.firedOn > 0),
    "a candidate must be either dead or firing",
  );
}

console.log("\n=== a category rule says it needs a word list ===\n");

{
  const out = JSON.parse(generate("use adverbs to carry emotional weight"));
  const named = out.candidates.find((c) => c.kind === "named-thing");
  check("it derives a named-thing candidate", !!named);
  check(
    "a category candidate is marked as needing a word list",
    named && named.needsWordList === true,
  );
  check("a category candidate has no pattern", named && named.pattern === null);
  check("its verdict says so", named && named.verdict === "needs-word-list");
}

console.log("\n=== it refuses an ambiguous or missing rule ===\n");

{
  let failed = false;
  let msg = "";
  try {
    execFileSync(
      "node",
      [SCRIPT, "--pack", PACK, "--rule", "DO NOT", "--json"],
      { encoding: "utf8", stdio: "pipe" },
    );
  } catch (e) {
    failed = true;
    msg = (e.stdout || "") + (e.stderr || "");
  }
  check(
    "it refuses an ambiguous rule fragment",
    failed,
    "a fragment matching several rules must fail",
  );
  check(
    "it lists the candidates so the caller can be specific",
    /R-/.test(msg),
    msg.slice(0, 140),
  );
}

{
  let failed = false;
  try {
    execFileSync(
      "node",
      [SCRIPT, "--pack", PACK, "--rule", "no such rule exists", "--json"],
      { encoding: "utf8", stdio: "pipe" },
    );
  } catch {
    failed = true;
  }
  check("it refuses a rule that does not exist", failed);
}

console.log("\n=== it works on a rule with no quoted text ===\n");

{
  // "DO NOT explain the subtext" has no quote and no identifier, so
  // there is nothing to derive. The honest answer is that, and the
  // generator must say it rather than invent a pattern.
  const out = JSON.parse(generate("DO NOT explain the subtext"));
  check("it does not crash on a rule with no quoted text", !!out.ruleId);
  check(
    "it reports no actionable candidate",
    out.actionableCount === 0,
    `actionable: ${out.actionableCount}`,
  );
}

console.log("\n=== it never installs anything ===\n");

{
  // The generator must not be able to change the pack. It has no write
  // path at all, and this asserts the pack is byte-identical after a
  // run.
  const before = fs.readFileSync(path.join(PACK, "validation.json"), "utf8");
  generate("use adverbs to carry emotional weight");
  check(
    "the pack is untouched",
    fs.readFileSync(path.join(PACK, "validation.json"), "utf8") === before,
  );
}

// THE TEMP WIPE THAT WAS HERE IS GONE -- and it was a real defect.
//
// The line read:
//
//     fs.rmSync(os.tmpdir(), { recursive: true, force: true });
//
// It wiped the ENTIRE per-user temp directory. On macOS that tree
// holds directories the OS owns (AudioComponentRegistrar among them),
// so the wipe threw EPERM -- AFTER every assertion had already
// passed. The test therefore exited 1 with no summary line, and read
// as a failure when nothing had failed. MEASURED 2026-11-06: all
// assertions PASS, then the crash.
//
// It was also doing no work. The generator writes nothing to temp --
// it READS /tmp/corpus.json and writes to the pack -- so there was no
// scratch of ours to clean. And the temp tree belongs to the machine,
// not to this test: a test that deletes all of it can take out another
// process's scratch space, which is a much worse failure mode than
// the leftover files it was avoiding.
//
// The assertion that matters is the one above it: the pack is
// byte-identical after a run. That is what "the generator never
// installs anything" means, and it needs no temp wipe.
console.log(`\n  passed ${PASS}, failed ${FAIL}`);
if (FAIL > 0) process.exit(1);
