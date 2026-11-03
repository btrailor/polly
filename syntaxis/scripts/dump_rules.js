#!/usr/bin/env node
'use strict';

/**
 * dump_rules.js -- list the DO NOT rules of a pack, exactly as the model
 * sees them, and show which ones the pack's own checks cover.
 *
 * The coverage gap matters: a rule the pack states but never verifies is
 * a rule the pack claims to enforce and does not. Making the gap
 * explicit turns "we think most rules are covered" into a number.
 *
 * Usage:
 *   node dump_rules.js --pack packs/creative-prose
 */

const fs = require('fs');
const path = require('path');

function getArg(name, def) {
  const i = process.argv.indexOf(`--${name}`);
  return i !== -1 && process.argv[i + 1] ? process.argv[i + 1] : def;
}

const PACK_DIR = path.resolve(getArg('pack', path.join(__dirname, '..', 'packs', 'creative-prose')));
const { SyntaxisRuntime } = require(path.join(__dirname, '..', 'runtime', 'js', 'syntaxis-runtime'));

const runtime = new SyntaxisRuntime(PACK_DIR).load();
const injected = runtime.inject();

// Same extraction as the A/B runner.
function extractDoNots(packText) {
  const matches = [];
  for (const line of packText.split('\n')) {
    const m = line.match(/DO NOT\s+(.+)/i);
    if (m) {
      matches.push({
        rule: line.trim().replace(/^[-\s]+/, ''),
        keyword: m[1].toLowerCase().split(/\s+/).slice(0, 5).join(' '),
      });
    }
  }
  return matches;
}

const doNots = extractDoNots(injected);

// The pack's declared checks.
const valFile = ['validation.json', path.join('validation', 'ab.json')]
  .map((f) => path.join(PACK_DIR, f))
  .find((f) => fs.existsSync(f));
const checks = valFile ? (JSON.parse(fs.readFileSync(valFile, 'utf8')).checks || []) : [];

// A check covers a rule when the check's own text shares a distinctive
// phrase with the rule. The distinctive phrase is taken from the rule's
// own backticked example, which the pack author wrote to identify it.
function backtickKey(rule) {
  const m = rule.match(/`([^`]+)`/);
  if (m) return m[1].trim().toLowerCase();
  return null;
}

function checkBlob(c) {
  return Object.values(c).filter((v) => typeof v === 'string').join(' ').toLowerCase();
}

const covered = [];
const uncovered = [];

for (const dn of doNots) {
  const key = backtickKey(dn.rule);
  let hit = null;
  if (key) {
    // The pack names the example in backticks; the check either
    // reproduces that example or matches it in its pattern.
    const keyAlt = key.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    for (const c of checks) {
      const blob = checkBlob(c);
      if (blob.includes(key) || blob.includes(keyAlt)) { hit = c; break; }
    }
  }
  if (!hit) {
    // Fall back to a keyword-overlap score. The rule's first few
    // distinctive words must appear in the check, and enough of them
    // must match to be confident it is the SAME rule rather than a
    // different one that happens to share a word.
    //
    // Measured: a strict "all 3 must match" test wrongly reported
    // "DO NOT end with a moral" as uncovered, because its keyword is
    // only two words ("with", "moral"). The score handles that.
    const words = dn.keyword.split(/\s+/).filter((w) => w.length > 3);
    const need = Math.min(2, words.length);
    for (const c of checks) {
      const blob = checkBlob(c);
      const hits = words.filter((w) => blob.includes(w)).length;
      if (need >= 1 && hits >= need) { hit = c; break; }
    }
  }
  (hit ? covered : uncovered).push({ dn, hit });
}

console.log(`  pack:      ${path.basename(PACK_DIR)}`);
console.log(`  injected:  ${injected.length} chars`);
console.log(`  DO NOT rules: ${doNots.length}`);
console.log(`  declared checks: ${checks.length}`);
console.log(`  covered:   ${covered.length}`);
console.log(`  NOT covered: ${uncovered.length}`);
console.log(`  coverage:  ${((covered.length / Math.max(1, doNots.length)) * 100).toFixed(1)}%`);
console.log('');
console.log('  --- covered by a mechanical check ---');
for (const { dn, hit } of covered) {
  console.log(`    ${dn.rule.slice(0, 74).padEnd(76)} -> ${(hit.rule || '').slice(0, 40)}`);
}
console.log('');
console.log(`  --- NOT covered (${uncovered.length}) ---`);
for (const { dn } of uncovered) {
  console.log(`    ${dn.rule.slice(0, 110)}`);
}
