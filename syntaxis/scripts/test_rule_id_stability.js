#!/usr/bin/env node
'use strict';

/**
 * Regression test: rule IDs must be stable against extraction changes,
 * and every check must name the rule it actually verifies.
 *
 * THE BUG THIS PINS.
 *
 * Rule ids were assigned by POSITION: R-<file>-<NN>, where NN was the
 * rule's index in the extracted list. That makes an id a function of
 * extraction ORDER rather than of the rule.
 *
 * Measured 2026-11-03: fixing the extractor to also catch two
 * cross-scene rules in scene-construction.json shifted every rule after
 * them by two positions. The check for "DO NOT open a scene with
 * exposition" still pointed at R-scene-construction-01 — which, after
 * the shift, was the CROSS-SCENE OPENING rule instead.
 *
 * The reference was not broken. The id still existed. It just pointed at
 * the wrong rule, silently, and the measurement meant something else.
 * That is the worst kind of failure.
 *
 * So:
 *   1. An id must be derived from the rule's TEXT, so adding a rule
 *      does not renumber the others.
 *   2. Every check must name a rule whose text matches its own wording.
 *   3. The sidecar's rule count must agree with the runner's own
 *      extraction — a coverage number over a subset is not a coverage
 *      number.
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
const PACK = path.join(SYN, 'packs', 'creative-prose');

const sidecar = JSON.parse(fs.readFileSync(path.join(PACK, 'rules.json'), 'utf8'));
const cfg = JSON.parse(fs.readFileSync(path.join(PACK, 'validation.json'), 'utf8'));

console.log('=== ids are derived from the rule text, not its position ===');
{
  const positional = sidecar.rules.filter((r) => /-R-.*-\d{2}$/.test(r.id) || /-\d{2}$/.test(r.id));
  check('no rule id is a bare position index',
    positional.length === 0,
    positional.map((r) => r.id).join(', '));
  check('every id carries a slug from the rule text',
    sidecar.rules.every((r) => r.id.split('-').length >= 4),
    sidecar.rules.filter((r) => r.id.split('-').length < 4).map((r) => r.id).join(', '));
}

console.log('');
console.log('=== ids are unique ===');
{
  const ids = sidecar.rules.map((r) => r.id);
  const dupes = ids.filter((id, i) => ids.indexOf(id) !== i);
  check('every rule id is unique', dupes.length === 0, dupes.join(', '));
  check('ruleCount matches the rules array',
    sidecar.ruleCount === sidecar.rules.length,
    `${sidecar.ruleCount} vs ${sidecar.rules.length}`);
}

console.log('');
console.log('=== every check names the rule it verifies ===');
{
  const byId = new Map(sidecar.rules.map((r) => [r.id, r]));
  check('every check has a ruleId', cfg.checks.every((c) => c.ruleId));
  check('every ruleId exists', cfg.checks.every((c) => byId.has(c.ruleId)),
    cfg.checks.filter((c) => !byId.has(c.ruleId)).map((c) => c.ruleId).join(', '));

  // The check's own wording must overlap the rule's wording.
  const words = (s) => new Set((s.toLowerCase().match(/[a-z']{4,}/g) || []));
  const mismatched = cfg.checks.filter((c) => {
    const rule = byId.get(c.ruleId);
    if (!rule) return true;
    const cw = words(c.rule);
    const rw = words(rule.text);
    let shared = 0;
    for (const w of cw) if (rw.has(w)) shared++;
    return shared < 2;
  });
  check('each check shares its wording with the rule it names',
    mismatched.length === 0,
    mismatched.map((c) => `${c.ruleId}: ${c.rule.slice(0, 40)}`).join(' | '));

  check('no two checks target the same rule',
    new Set(cfg.checks.map((c) => c.ruleId)).size === cfg.checks.length);
}

console.log('');
console.log('=== the sidecar agrees with the runner\'s own extraction ===');
{
  // The runner extracts rules from the injected text; the sidecar from
  // the pattern bodies. They must find the same set.
  const injected = execFileSync('node', ['-e',
    `const {SyntaxisRuntime}=require(process.argv[1]);` +
    `process.stdout.write(new SyntaxisRuntime(process.argv[2]).load().inject());`,
    path.join(SYN, 'runtime', 'js', 'syntaxis-runtime'), PACK],
    { encoding: 'utf8', maxBuffer: 64 * 1024 * 1024 });
  const runnerCount = injected.split('\n')
    .filter((l) => /DO NOT\s+/i.test(l)).length;
  check('the sidecar rule count equals the runner extraction',
    sidecar.rules.length === runnerCount,
    `sidecar ${sidecar.rules.length}, runner ${runnerCount}`);
}

console.log('');
console.log('=== a rule that cannot be checked says so ===');
{
  const crossScene = sidecar.rules.filter((r) => /consecutive scenes/i.test(r.text));
  check('cross-scene rules are identified',
    crossScene.length > 0, 'none found');
  check('cross-scene rules carry a notCheckable reason',
    crossScene.every((r) => r.notCheckable),
    crossScene.filter((r) => !r.notCheckable).map((r) => r.id).join(', '));
}

console.log('');
console.log(`passed ${PASS}, failed ${FAIL}`);
if (FAIL > 0) process.exit(1);
