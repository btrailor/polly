#!/usr/bin/env node
"use strict";

/**
 * No script may reference a rule by a HARD-CODED id.
 *
 * Rule ids were positional once (R-<file>-<NN>) and are now derived from
 * the rule's own text. Every script that hardcoded an id broke silently
 * when they changed -- a stale id either resolved to nothing (a loud
 * failure, fine) or resolved to a DIFFERENT rule (a quiet failure, not
 * fine).
 *
 * The second case is the dangerous one, and it already happened: the
 * check for "DO NOT open a scene with exposition" came to point at the
 * cross-scene opening rule.
 *
 * So: a script that needs a rule must find it by a FRAGMENT OF ITS
 * TEXT, and this test enforces that. The only ids allowed in script
 * source are the ones that are genuinely dynamic.
 */

/* global __dirname */
const fs = require("fs");
const path = require("path");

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

const SYN = path.join(__dirname, "..");
const SCRIPTS = path.join(SYN, "scripts");

// The pack under test. This script used to hard-code creative-prose,
// which made it test a pack the caller did not ask about -- and it
// silently skipped every other pack in packs/. A pack-aware audit that
// only ever audits one pack is not pack-aware.
const PACK_ARG = (() => {
  const i = process.argv.indexOf("--pack");
  return i >= 0 && process.argv[i + 1] ? process.argv[i + 1] : null;
})();

function resolvePackDir(arg) {
  if (path.isAbsolute(arg)) return arg;
  const fromRoot = path.resolve(SYN, arg);
  if (fs.existsSync(fromRoot) && fs.statSync(fromRoot).isDirectory())
    return fromRoot;
  const fromPacks = path.resolve(SYN, "packs", path.basename(arg));
  if (fs.existsSync(fromPacks) && fs.statSync(fromPacks).isDirectory())
    return fromPacks;
  return null;
}

// When --pack is given, audit that pack. When it is not, audit EVERY
// pack that has both a sidecar and a validation file, so a newly added
// pack is covered by default rather than by remembering to pass a flag.
function packsUnderTest() {
  if (PACK_ARG) {
    const dir = resolvePackDir(PACK_ARG);
    if (!dir) {
      console.error(`ERROR: cannot resolve pack: ${PACK_ARG}`);
      process.exit(2);
    }
    return [dir];
  }
  const packsDir = path.join(SYN, "packs");
  return fs
    .readdirSync(packsDir)
    .map((n) => path.join(packsDir, n))
    .filter((d) => fs.statSync(d).isDirectory())
    .filter(
      (d) =>
        fs.existsSync(path.join(d, "rules.json")) &&
        fs.existsSync(path.join(d, "validation.json")),
    )
    .sort();
}

// A rule id in the current (text-derived) form: R-<file>-<slug words>.
// The file stem may contain digits -- `aleph-avr32-build` is a real
// pattern file -- so the stem part allows them. The SLUG part does
// not: slug words are lowercase words, never digits.
// NOTE: no /g flag. A global regex used with .test() keeps lastIndex
// between calls, so alternating ids would pass and fail spuriously.
const ID_PATTERN = /\bR-[a-z0-9]+(?:-[a-z0-9]+)*-[a-z']{4,}(?:-[a-z']{4,})*\b/;

// The id must be LONG enough to be text-derived. A positional id is
// R-<file>-<NN>; a text-derived id always has at least two slug words.
const POSITIONAL = /\bR-[a-z0-9]+(?:-[a-z0-9]+)*-\d{2}\b/;
// A global copy for .match(), which reports EVERY occurrence.
const POSITIONAL_G = new RegExp(POSITIONAL.source, "g");

console.log("=== no script hardcodes a positional rule id ===");
{
  const files = fs
    .readdirSync(SCRIPTS)
    .filter((f) => f.endsWith(".py") || f.endsWith(".js"));
  const offenders = [];
  for (const f of files) {
    const src = fs.readFileSync(path.join(SCRIPTS, f), "utf8");
    // Ignore comments and docstrings: a historical note may mention
    // the old id, which is fine and useful.
    const code = src
      .split("\n")
      .filter((l) => !/^\s*(#|\*|\/\/)/.test(l))
      .join("\n");
    const hits = code.match(POSITIONAL_G);
    if (hits) offenders.push(`${f}: ${hits.join(", ")}`);
  }
  check(
    "no executable line references a positional rule id",
    offenders.length === 0,
    offenders.join(" | "),
  );
}

console.log("");
console.log("=== scripts resolve rules by text ===");
{
  const files = fs
    .readdirSync(SCRIPTS)
    .filter((f) => f.endsWith(".py") || f.endsWith(".js"));
  const offenders = [];
  for (const f of files) {
    const src = fs.readFileSync(path.join(SCRIPTS, f), "utf8");
    const code = src
      .split("\n")
      .filter((l) => !/^\s*(#|\*|\/\/)/.test(l))
      .join("\n");
    // A rule id used as a comparison VALUE (not a docstring mention).
    const used = code.match(/['"]R-[a-z][a-z0-9-]+['"]/g);
    if (used) offenders.push(`${f}: ${used.join(", ")}`);
  }
  check(
    "no script compares a rule id as a string literal",
    offenders.length === 0,
    offenders.join(" | "),
  );
}

console.log("");
console.log("=== the packs' own references are all valid ===");
for (const PACK of packsUnderTest()) {
  const packName = path.basename(PACK);
  console.log(`\n  --- ${packName} ---`);
  const sidecar = JSON.parse(
    fs.readFileSync(path.join(PACK, "rules.json"), "utf8"),
  );
  const ids = new Set(sidecar.rules.map((r) => r.id));
  const cfg = JSON.parse(
    fs.readFileSync(path.join(PACK, "validation.json"), "utf8"),
  );

  const checkIds = (cfg.checks || []).map((c) => c.ruleId).filter(Boolean);
  check(
    `${packName}: every check names a rule that exists`,
    (cfg.checks || []).every((c) => !c.ruleId || ids.has(c.ruleId)),
    (cfg.checks || [])
      .map((c) => c.ruleId)
      .filter((id) => id && !ids.has(id))
      .join(", "),
  );

  const promptIds = [
    ...new Set((cfg.prompts || []).flatMap((p) => p.exercises || [])),
  ];
  check(
    `${packName}: every prompt reference names a rule that exists`,
    promptIds.every((id) => ids.has(id)),
    promptIds.filter((id) => !ids.has(id)).join(", "),
  );

  // A prompt reference must name a rule whose text is distinct -- i.e.
  // the reference was remapped, not left pointing at a shifted id.
  const byId = new Map(sidecar.rules.map((r) => [r.id, r.text]));
  const dupes = new Set();
  const seen = new Map();
  for (const id of promptIds) {
    const t = (byId.get(id) || "").slice(0, 40);
    if (seen.has(t)) dupes.add(t);
    seen.set(t, id);
  }
  check(
    `${packName}: no two prompt references collapse onto the same rule text`,
    dupes.size === 0,
    [...dupes].join(" | "),
  );

  // A check's ruleId must be the id of the rule whose TEXT the check
  // quotes. The sidecar build resolves by exact text, so this is a
  // check that the write path actually ran -- a check that resolved by
  // keyword score would still pass the "id exists" test above.
  const norm = (s) =>
    String(s || "")
      .replace(/\s+/g, " ")
      .trim();
  const byText = new Map(sidecar.rules.map((r) => [norm(r.text), r.id]));
  const mismatched = (cfg.checks || []).filter((c) => {
    if (!c.ruleId) return false;
    const expected = byText.get(norm(c.rule));
    return expected && expected !== c.ruleId;
  });
  check(
    `${packName}: every check's ruleId matches the rule text it quotes`,
    mismatched.length === 0,
    mismatched
      .map((c) => `${c.ruleId} != ${byText.get(norm(c.rule))}`)
      .join(", "),
  );

  // A rule id must be TEXT-DERIVED. A positional id (R-<file>-<NN>) is a
  // function of extraction order, so adding a rule renumbers the others
  // and a check can silently come to mean something else.
  const positionalIds = sidecar.rules
    .map((r) => r.id)
    .filter((id) => POSITIONAL.test(id));
  check(
    `${packName}: every rule id is text-derived, not positional`,
    positionalIds.length === 0,
    positionalIds.join(", "),
  );

  const malformedIds = sidecar.rules
    .map((r) => r.id)
    .filter((id) => !ID_PATTERN.test(id));
  check(
    `${packName}: every rule id has the text-derived shape`,
    malformedIds.length === 0,
    malformedIds.join(", "),
  );

  // The check count and the sidecar count must agree on what a "rule"
  // is, or coverage is computed over mismatched denominators.
  const notCheckable = sidecar.rules.filter((r) => r.notCheckable).length;
  console.log(
    `  ${packName}: ${sidecar.rules.length} rules, ` +
      `${(cfg.checks || []).length} checks, ${checkIds.length} checks resolved to a rule id, ` +
      `${notCheckable} reader-audited`,
  );
}

console.log("");
console.log(`passed ${PASS}, failed ${FAIL}`);
if (FAIL > 0) process.exit(1);
