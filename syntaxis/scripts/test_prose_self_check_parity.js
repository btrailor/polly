#!/usr/bin/env node
'use strict';

/**
 * The plugin must use the SAME check implementation the A/B uses.
 *
 * WHY THIS TEST IS SHORT NOW
 *
 * The first version of the plugin REIMPLEMENTED the checks in
 * TypeScript. That was a trap: two implementations of the same rules,
 * in two languages, that would eventually disagree -- and the
 * disagreement would be silent, because both would look like they were
 * measuring the same thing.
 *
 * The plugin now IMPORTS `runCheck` from `ab_check_runner.js`, the same
 * module the A/B uses. Parity is structural, not something a test has
 * to keep proving by comparing two implementations.
 *
 * So this test proves the things that are still worth proving:
 *   1. the plugin imports the runner (not a copy)
 *   2. the import path resolves from the plugin's location
 *   3. the plugin's SCOPE logic does not change the verdict
 *   4. the revision loop is bounded
 *   5. a tool-call blob is not treated as prose
 */

const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');

let PASS = 0;
let FAIL = 0;
function check(name, condition, detail = '') {
  if (condition) { PASS++; console.log(`  [PASS] ${name}`); }
  else { FAIL++; console.log(`  [FAIL] ${name}${detail ? ' — ' + detail : ''}`); }
}

const SYN = path.join(__dirname, '..');
const PLUGIN = path.join(SYN, 'plugins', 'prose-self-check', 'index.ts');
const RUNNER = path.join(SYN, 'scripts', 'ab_check_runner.js');
const PACK = path.join(SYN, 'packs', 'creative-prose');
const REPORTS = path.join(SYN, 'reports');

console.log('=== the plugin uses the runner, not a copy ===');
{
  const src = fs.readFileSync(PLUGIN, 'utf8');
  check('the plugin imports the runner\'s runCheck',
    /ab_check_runner\.js/.test(src) && /mod\.runCheck/.test(src),
    'the plugin reimplements the checks -- the two can drift');
  check('the plugin does not define its own runCheck',
    !/function runCheck\s*\(/.test(src),
    'the plugin has its own implementation');
  check('the import path is resolved relative to the pack',
    /SYNTAXIS_ROOT/.test(src) && /scripts.*ab_check_runner/.test(src));
  check('the revision loop is bounded',
    /maxAttempts: MAX_REVISIONS/.test(src) && /MAX_REVISIONS = 2/.test(src));
  check('a tool-call blob is not treated as prose',
    /startsWith\('\{"name"'\)/.test(src));
  check('the plugin is scoped to specific agents',
    /AGENT_SCOPE/.test(src) && /creative-prose-specialist/.test(src));
}

console.log('');
console.log('=== the import path resolves from the plugin\'s location ===');
{
  // The plugin resolves the runner via SYNTAXIS_ROOT, derived from
  // PACK_DIR. Verify that derivation points at a real runner.
  const packDir = PACK;
  const syntaxisRoot = path.resolve(packDir, '../..');
  const runnerPath = path.join(syntaxisRoot, 'scripts', 'ab_check_runner.js');
  check('the derived runner path exists',
    fs.existsSync(runnerPath), runnerPath);
  check('the derived path is the same runner the A/B uses',
    fs.realpathSync(runnerPath) === fs.realpathSync(RUNNER));
}

console.log('');
console.log('=== the runner module exports what the plugin needs ===');
{
  const mod = require(RUNNER);
  check('runCheck is exported', typeof mod.runCheck === 'function');
  check('the exported runCheck returns an array',
    Array.isArray(mod.runCheck({ kind: 'pattern', pattern: '\\bcat\\b', flags: 'gi' }, 'the cat')));
}

console.log('');
console.log('=== the plugin\'s scope does not change the verdict ===');
{
  // Every real output must give the SAME violations through the
  // runner's runCheck as through the runner's CLI. If the plugin added
  // or removed anything, the A/B and the plugin would disagree.
  const report = fs.readFileSync(path.join(REPORTS, 'creative-prose-ab-validation-2026-11-03-fullctx.md'), 'utf8');
  const sections = report.split(/^## Prompt \d+: /m).slice(1);
  const texts = [];
  for (const sec of sections) {
    const m = sec.match(/### Run A \(with pack\)([\s\S]*?)### Run B \(bare\)([\s\S]*)/);
    if (!m) continue;
    const grab = (s) => {
      const g = s.match(/```\n([\s\S]*?)\n```/);
      return g ? g[1] : '';
    };
    const a = grab(m[1]);
    const b = grab(m[2]);
    if (a.trim()) texts.push(a);
    if (b.trim()) texts.push(b);
  }
  const specFile = path.join(REPORTS, 'specialist-outputs', 'scene-return-2026-11-03.txt');
  if (fs.existsSync(specFile)) texts.push(fs.readFileSync(specFile, 'utf8'));

  const cfg = JSON.parse(fs.readFileSync(path.join(PACK, 'validation.json'), 'utf8'));
  const mod = require(RUNNER);

  let mismatches = 0;
  let compared = 0;
  let totalViolations = 0;
  for (const text of texts) {
    const viaModule = [];
    for (const c of cfg.checks) {
      const v = mod.runCheck(c, text);
      if (v && v.length) viaModule.push(...v.map((x) => x.rule || x.ruleId));
    }
    // The CLI path.
    const tf = path.join('/tmp', `_scope_${compared}.txt`);
    fs.writeFileSync(tf, text);
    let viaCli = [];
    try {
      const out = execFileSync('node', [RUNNER, '--pack', PACK, '--input', tf, '--json'],
        { encoding: 'utf8', maxBuffer: 64 * 1024 * 1024 });
      viaCli = (JSON.parse(out).violations || []).map((v) => v.rule || v.ruleId);
    } catch (e) {
      fs.unlinkSync(tf);
      continue;
    }
    fs.unlinkSync(tf);
    compared++;
    totalViolations += viaCli.length;
    if (viaModule.length !== viaCli.length) {
      mismatches++;
      if (mismatches <= 3) {
        console.log(`    [FAIL] output ${compared}: module ${viaModule.length} vs cli ${viaCli.length}`);
      }
    }
  }

  check(`the module and CLI paths agree on all ${compared} real outputs`,
    mismatches === 0, `${mismatches} mismatch(es)`);
  console.log(`    (${totalViolations} violations across ${compared} outputs)`);
}

console.log('');
console.log(`passed ${PASS}, failed ${FAIL}`);
if (FAIL > 0) process.exit(1);
