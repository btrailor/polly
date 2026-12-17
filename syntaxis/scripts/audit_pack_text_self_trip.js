#!/usr/bin/env node
"use strict";

/**
 * Does the pack's own text trip the pack's own check?
 *
 * MEASURED 2026-11-04: the pack's self-consistency check already
 * flagged R-character-interiority-thought-tags-thought as "TEACHES IT",
 * with one affirmative hit:
 *
 *   "I can't believe he said that," she thought. (A QUOTED thought needs
 *   its tag. The rule against thought tags applies to unquoted "she
 *   thought," narration ...)
 *
 * The pack's own example text is matched by the pack's own check. And
 * the plugin ENFORCES that check at runtime, so a draft that follows
 * the pack's guidance gets told it broke a rule.
 *
 * This script measures that directly: run each declared check over the
 * pack's own injected text, and report the hits that fall inside the
 * pack's OWN EXAMPLES -- i.e. the places the pack teaches good
 * practice. Those are false positives by definition, because the model
 * is being shown the pattern to imitate.
 *
 * WHY THIS IS PACK-AWARE
 *
 * This script used to hard-code `packs/creative-prose`, so running it
 * against any other pack audited the prose pack's checks against the
 * prose pack's text while the caller believed they were auditing
 * their own pack. A check that is pack-specific -- aleph-bees checks
 * for `op_registry` without `op_derived.h`, creative-prose checks for
 * thought tags -- is meaningless against the wrong text.
 *
 * So the pack is a parameter, resolved the same way everywhere else in
 * this repo, and with no --pack the script audits EVERY pack that has
 * both a sidecar and a validation file.
 *
 * Usage:
 *   node scripts/audit_pack_text_self_trip.js [--pack NAME]
 */

/* global __dirname */
const fs = require("fs");
const path = require("path");

const ROOT = path.resolve(__dirname, "..");

const { runCheck } = require(path.join(ROOT, "scripts", "ab_check_runner.js"));
const { SyntaxisRuntime } = require(
  path.join(ROOT, "runtime/js/syntaxis-runtime.js"),
);

// The pack under test. With --pack, that one pack. Without it, every
// pack that has both a sidecar and a validation file -- so a newly
// added pack is covered by default rather than by remembering to pass
// a flag.
const PACK_ARG = (() => {
  const i = process.argv.indexOf("--pack");
  return i >= 0 && process.argv[i + 1] ? process.argv[i + 1] : null;
})();

function resolvePackDir(arg) {
  if (path.isAbsolute(arg)) return arg;
  const fromRoot = path.resolve(ROOT, arg);
  if (fs.existsSync(fromRoot) && fs.statSync(fromRoot).isDirectory())
    return fromRoot;
  const fromPacks = path.resolve(ROOT, "packs", path.basename(arg));
  if (fs.existsSync(fromPacks) && fs.statSync(fromPacks).isDirectory())
    return fromPacks;
  return null;
}

function packsUnderTest() {
  if (PACK_ARG) {
    const dir = resolvePackDir(PACK_ARG);
    if (!dir) {
      console.error(`ERROR: cannot resolve pack: ${PACK_ARG}`);
      process.exit(2);
    }
    return [dir];
  }
  const packsDir = path.join(ROOT, "packs");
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

function audit(packDir) {
  const cfg = JSON.parse(
    fs.readFileSync(path.join(packDir, "validation.json"), "utf8"),
  );
  const injected = new SyntaxisRuntime(packDir).load().inject();

  const patternFiles = fs.existsSync(path.join(packDir, "patterns"))
    ? fs
        .readdirSync(path.join(packDir, "patterns"))
        .filter((f) => f.endsWith(".json"))
        .sort()
    : [];

  console.log(`\n=== ${path.basename(packDir)} ===`);
  console.log(`  injected pack text: ${injected.length} chars`);
  console.log(`  pattern files: ${patternFiles.length}`);
  console.log(`  declared checks: ${cfg.checks.length}`);

  let totalHits = 0;
  const hitRules = [];

  for (const c of cfg.checks) {
    const v = runCheck(c, injected) || [];
    if (!v.length) continue;
    totalHits += v.length;
    hitRules.push(c.ruleId || c.rule);
    console.log(
      `\n  ${c.ruleId || "(no rule id)"}: ${v.length} hit(s) IN THE PACK'S OWN TEXT`,
    );
    // Show the context of each hit.
    let re;
    try {
      const flags = c.flags || "g";
      re = new RegExp(c.pattern, flags.includes("g") ? flags : flags + "g");
    } catch {
      re = null;
    }
    if (re) {
      let shown = 0;
      while (shown < 3) {
        const m = re.exec(injected);
        if (!m) break;
        const start = Math.max(0, m.index - 130);
        const ctx = injected
          .slice(start, m.index + m[0].length + 130)
          .replace(/\s+/g, " ");
        console.log(`     ...${ctx}...`);
        shown++;
        if (m.index === re.lastIndex) re.lastIndex++;
      }
    }
  }

  console.log(
    `\n  total hits of the pack's checks against the pack's own text: ${totalHits}`,
  );
  console.log(`  rules with at least one hit: ${hitRules.length}`);
  console.log("");
  console.log(
    "  A hit here is not automatically a bug: the pack NAMES what to",
  );
  console.log(
    "  avoid, so a prohibition sentence will contain the pattern. The",
  );
  console.log(
    "  bug is a hit inside an EXAMPLE the pack offers as good practice",
  );
  console.log("  -- there the model is being shown the pattern to imitate.");

  return {
    pack: path.basename(packDir),
    hits: totalHits,
    rules: hitRules.length,
  };
}

const results = packsUnderTest().map(audit);

console.log("\n=== summary ===");
for (const r of results) {
  console.log(`  ${r.pack}: ${r.hits} hit(s) across ${r.rules} rule(s)`);
}
console.log("");
