#!/usr/bin/env node
'use strict';

/**
 * Build the new pack's rule sidecar and report what it found.
 *
 * WHY THIS EXISTS
 *
 * Procedure §1 step 7 says "give the pack its rule sidecar". The sidecar
 * builder does that -- but it writes the file and says nothing about
 * what it found, so a caller cannot tell an empty pack from a full one
 * without reading the JSON.
 *
 * MEASURED 2026-11-05: the norns pack had 27 DO NOT rules in its
 * pattern bodies and NO rules.json at all. That is not cosmetic: the
 * fold-back triage reads rules.json to decide whether a correction
 * restates a rule the pack already states, and without it the triage
 * refused to run against the pack.
 *
 * So this runs the sidecar builder and then REPORTS, in terms a person
 * can act on:
 *
 *   - how many rules the pack states
 *   - how many are covered by a declared check
 *   - the coverage percentage
 *   - which rules have NO check (and therefore break silently)
 *
 * The uncovered list is the actionable part. It is the same number the
 * coverage lookup reports, but printed where the pack was just built.
 *
 * Usage:
 *   node scripts/pack_sidecar_report.js --pack <pack-dir> [--write] [--json]
 *
 * Exit codes: 0 = report produced, 1 = error.
 */

const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');

const ROOT = path.resolve(__dirname, '..');
const BUILDER = path.join(ROOT, 'scripts', 'build_rules_sidecar.py');

function parseArgs(argv) {
  const out = { write: false, json: false };
  for (let i = 2; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--pack') out.pack = argv[++i];
    else if (a === '--write') out.write = true;
    else if (a === '--json') out.json = true;
  }
  return out;
}

function main() {
  const args = parseArgs(process.argv);
  if (!args.pack) {
    console.error('usage: --pack <pack-dir> [--write] [--json]');
    process.exit(1);
  }
  if (!fs.existsSync(args.pack)) {
    console.error(`  ERROR: no pack at ${args.pack}`);
    process.exit(1);
  }

  // Run the existing builder. It is the one that knows how to extract
  // rules and map checks to them -- this script does not reimplement it,
  // because two implementations of the same rules will eventually
  // disagree, and the disagreement will be silent.
  const builderArgs = ['--pack', args.pack, '--report'];
  if (args.write) builderArgs.push('--write');
  let report = '';
  try {
    report = execFileSync('/usr/bin/python3', [BUILDER, ...builderArgs], { encoding: 'utf8' });
  } catch (e) {
    console.error('  ERROR: the sidecar builder failed:');
    console.error((e.stdout || '') + (e.stderr || ''));
    process.exit(1);
  }

  const sidecarPath = path.join(args.pack, 'rules.json');
  const rules = fs.existsSync(sidecarPath)
    ? JSON.parse(fs.readFileSync(sidecarPath, 'utf8')).rules
    : [];

  const validation = JSON.parse(fs.readFileSync(path.join(args.pack, 'validation.json'), 'utf8'));
  const checks = validation.checks || [];
  const covered = new Set(checks.map((c) => c.ruleId).filter(Boolean));
  const uncovered = rules.filter((r) => !covered.has(r.id));
  const pct = rules.length ? (covered.size / rules.length) * 100 : 0;

  const summary = {
    pack: path.basename(path.resolve(args.pack)),
    rules: rules.length,
    checks: checks.length,
    covered: covered.size,
    coveragePct: Math.round(pct * 10) / 10,
    uncovered: uncovered.map((r) => ({ id: r.id, text: r.text })),
    wrote: args.write,
  };

  if (args.json) {
    console.log(JSON.stringify(summary, null, 2));
    return;
  }

  console.log(`  pack:     ${summary.pack}`);
  console.log(`  rules:    ${summary.rules}`);
  console.log(`  checks:   ${summary.checks}`);
  console.log(`  covered:  ${summary.covered}/${summary.rules}  (${summary.coveragePct}%)`);
  if (args.write) console.log('  wrote the sidecar');

  if (summary.rules === 0) {
    console.log('');
    console.log('  NO RULES. The pack states nothing, so it teaches nothing and');
    console.log('  every check would be a false positive against it.');
    console.log('  Fill the pattern bodies first (procedure §1 step 4).');
    return;
  }

  if (uncovered.length) {
    console.log('');
    console.log(`  ${uncovered.length} rule(s) with NO check -- these break silently:`);
    for (const r of uncovered) console.log(`    ${r.id}`);
  } else {
    console.log('');
    console.log('  every rule has a check.');
  }
}

if (require.main === module) main();
