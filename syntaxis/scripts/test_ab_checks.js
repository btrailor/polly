#!/usr/bin/env node
'use strict';

/**
 * Regression tests for the pack-declared check runner.
 *
 * The hardcoded checker this replaces had 28% PRECISION (9 true vs 23 false
 * positives across 32 flags, from the 2026-08-10 manual audit), and every
 * scope-based rule was 100% wrong. The A/B verdict always needed a human
 * to correct it by hand.
 *
 * The ground truth is that manual audit: Run A (with pack) had ZERO real
 * violations; Run B (bare) had exactly ONE. These tests assert the checker
 * reproduces that verdict unattended.
 *
 * Run: node scripts/test_ab_checks.js
 */

const fs = require('fs');
const os = require('os');
const path = require('path');
const { runCheck, scopeMap, stripFunction } = require('./ab_check_runner');

let PASS = 0;
let FAIL = 0;
function check(name, condition, detail = '') {
  if (condition) { PASS++; console.log(`  [PASS] ${name}`); }
  else { FAIL++; console.log(`  [FAIL] ${name}${detail ? ' — ' + detail : ''}`); }
}

console.log('=== GROUND TRUTH: the checker reproduces the 2026-08-10 manual audit ===');
{
  const REF = path.join(os.homedir(),
    'Downloads/norns-lexicon-setup/validation-results');
  const runA = path.join(REF, 'runA.lua');
  const runB = path.join(REF, 'runB.lua');
  const PACK = path.join(__dirname, '..', 'packs', 'norns-lua');

  if (!fs.existsSync(runA) || !fs.existsSync(runB)) {
    console.log('  [SKIP] reference outputs not present');
  } else {
    const cfg = JSON.parse(fs.readFileSync(path.join(PACK, 'validation.json'), 'utf8'));
    const run = (file) => {
      const text = fs.readFileSync(file, 'utf8');
      return cfg.checks.flatMap((c) => runCheck(c, text));
    };
    const a = run(runA);
    const b = run(runB);
    check('Run A (with pack) reports ZERO violations', a.length === 0,
      JSON.stringify(a.map((v) => v.rule)));
    check('Run B (bare) reports exactly ONE violation', b.length === 1,
      JSON.stringify(b.map((v) => v.rule)));
    check('the Run B violation is the params-outside-init one',
      b.length === 1 && /params/.test(b[0].rule), b[0] ? b[0].rule : '');
    check('the pack reduces violations (A < B)', a.length < b.length);
  }
}

console.log('');
console.log('=== a phrase check fires only on the phrase ===');
{
  const c = { kind: 'phrase', pattern: 'chortled' };
  check('fires on the phrase', runCheck(c, 'she chortled').length === 1);
  check('does not fire without it', runCheck(c, 'she laughed').length === 0);
}

console.log('');
console.log('=== a pattern check honours its regex ===');
{
  const c = { kind: 'pattern', pattern: '\\bsaid\\s+\\w+ly\\b', flags: 'gi' };
  check('fires on a match', runCheck(c, '"Stop," she said angrily.').length === 1);
  check('does not fire without one', runCheck(c, '"Stop," she said.').length === 0);
}

console.log('');
console.log('=== a max-count check respects its limit ===');
{
  const c = { kind: 'max-count', pattern: '\\b\\w+,\\s+\\w+,\\s+\\w+,\\s+\\w+\\b', limit: 0 };
  check('fires above the limit', runCheck(c, 'a cold, grey, damp, grey morning').length === 1);
  check('does not fire at the limit', runCheck(c, 'a cold, grey morning').length === 0);
}

console.log('');
console.log('=== scope tracking attributes lines to the right function ===');
{
  const src = [
    'function init()',
    '  for i=1, 3 do',
    '    screen.move(i, 0)',
    '  end',
    'end',
    'function redraw()',
    '  screen.update()',
    'end',
  ].join('\n');
  const scopes = scopeMap(src);
  // The innermost block of `for i=1,3 do` is anonymous -- a for-loop is
  // not a named function. What matters is that the call is INSIDE init,
  // not at top level. The scope chain is checked by the stripper test
  // below.
  check('a call inside a for-loop within init is NOT at top level',
    scopes.some((s) => s.scope !== null && s.text.includes('screen.move')),
    JSON.stringify(scopes.map((s) => s.scope)));
  check('a call in redraw is inside redraw',
    scopes.some((s) => s.scope === 'redraw' && s.text.includes('screen.update')));
  check('the stack is balanced (no stray scopes)',
    scopes.filter((s) => s.scope === null && s.text.trim() === 'end').length === 0,
    JSON.stringify(scopes.filter((s) => s.scope === null && s.text.trim() === 'end')));
}

console.log('');
console.log('=== the stripper removes a whole function, nested blocks and all ===');
{
  const src = [
    'function redraw()',
    '  for i=1, 3 do',
    '    screen.move(i, 0)',
    '  end',
    '  screen.update()',
    'end',
    'function init()',
    '  screen.move(0, 0)',
    'end',
  ].join('\n');
  const stripped = stripFunction(src, 'redraw');
  check('no screen.* from redraw survives',
    !stripped.includes('screen.update'), stripped.split('\n').filter((l) => l.includes('screen.')).join(' | '));
  check('screen.* outside redraw survives',
    stripped.includes('screen.move(0, 0)'));
}

console.log('');
console.log('=== a while-true check ignores a coroutine ===');
{
  const c = { kind: 'while-true-outside-coroutine' };
  const inCoroutine = 'clock.run(function()\n  while true do\n    clock.sync(1/4)\n  end\nend)';
  const atTop = 'while true do\n  clock.sync(1/4)\nend';
  check('does not fire inside a clock.run', runCheck(c, inCoroutine).length === 0,
    JSON.stringify(runCheck(c, inCoroutine)));
  check('fires at the top level', runCheck(c, atTop).length === 1);
}

console.log('');
console.log('=== a scope check ignores an allowed function ===');
{
  const c = {
    kind: 'scope',
    pattern: 'screen\\.\\w+\\(',
    allowedFunctions: ['redraw'],
    function: 'redraw',
  };
  const inside = 'function redraw()\n  screen.update()\nend';
  const outside = 'function init()\n  screen.move(0,0)\nend';
  check('does not fire inside the allowed function',
    runCheck(c, inside).length === 0, JSON.stringify(runCheck(c, inside)));
  check('fires outside it',
    runCheck(c, outside).length === 1, JSON.stringify(runCheck(c, outside)));
}

console.log('');
console.log('=== an after-definition check ===');
{
  const c = { kind: 'after-definition', function: 'helper', pattern: '\\bhelper\\(' };
  const src = 'helper()\nfunction helper()\n  return 1\nend';
  check('fires when used before defined', runCheck(c, src).length === 1);
  check('does not fire when defined first',
    runCheck(c, 'function helper()\n  return 1\nend\nhelper()').length === 0);
  check('does not fire when never defined',
    runCheck(c, 'something else()').length === 0);
}

console.log('');
console.log('=== the prose checks have good precision on real prose ===');
{
  const PACK = path.join(__dirname, '..', 'packs', 'creative-prose');
  const cfg = JSON.parse(fs.readFileSync(path.join(PACK, 'validation.json'), 'utf8'));
  check('the pack declares checks', Array.isArray(cfg.checks) && cfg.checks.length > 0);

  const GOOD = [
    'The kettle clicked off. Mara reached past him for the mug.',
    '"You still have not told me," she said.',
    'He thought about that. The letter sat against his knee.',
    'Rain began then, softly, and neither of them moved to close the window.',
  ].join('\n');

  const BAD = [
    'She thought about the letter.',
    '"Well," she said angrily, wiping the counter.',
    'They was gonna leave, she said, feeling certain.',
    'The little did he know, the storm had already passed.',
    'Years later, he understood what had happened.',
  ].join('\n');

  const goodHits = cfg.checks.flatMap((c) => runCheck(c, GOOD));
  const badHits = cfg.checks.flatMap((c) => runCheck(c, BAD));
  check('correct prose produces NO violations', goodHits.length === 0,
    JSON.stringify(goodHits.map((v) => v.rule)));
  check('flawed prose produces violations', badHits.length >= 3,
    `${badHits.length} hits`);
  console.log(`      good: ${goodHits.length} hits, bad: ${badHits.length} hits`);
}

console.log('');
console.log(`passed ${PASS}, failed ${FAIL}`);
if (FAIL > 0) process.exit(1);
