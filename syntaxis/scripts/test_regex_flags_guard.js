#!/usr/bin/env node
'use strict';

/**
 * A regex built without the 'g' flag ignores lastIndex, so an exec loop
 * over it returns the SAME match forever.
 *
 * MEASURED 2026-11-03: scripts/show_pattern_spans.js wrote 1.3 GB to
 * disk before it was killed, repeating one identical match. The cause
 * was this construction:
 *
 *   new RegExp(c.pattern, (c.flags || 'g').includes('g') ? c.flags : c.flags + 'g')
 *
 * When a check has no `flags` key, `c.flags` is undefined. The ternary's
 * TEST is `(c.flags || 'g').includes('g')` -> 'g'.includes('g') -> TRUE,
 * so it takes the branch that yields `c.flags` -- undefined. The regex
 * was therefore built with NO flags: not global. A non-global regex
 * ignores lastIndex, so exec restarts from index 0 every time and
 * returns the same match indefinitely.
 *
 * The existing guard could not catch it:
 *
 *   if (m.index === re.lastIndex) re.lastIndex++;
 *
 * because with a non-global regex `re.lastIndex` stays 0 while
 * `m.index` is 2361, so the guard never fires.
 *
 * THE RULE: normalise the flags ONCE, use the same value for both the
 * test and the construction, and cap the iterations anyway. A display
 * script must not be able to fill a disk.
 *
 * Run: node scripts/test_regex_flags_guard.js
 */

const fs = require('fs');
const path = require('path');

const ROOT = path.resolve(__dirname, '..');

let PASS = 0;
let FAIL = 0;
function check(name, condition, detail = '') {
  if (condition) { PASS++; console.log(`  [PASS] ${name}`); }
  else { FAIL++; console.log(`  [FAIL] ${name}${detail ? ' — ' + detail : ''}`); }
}

console.log('=== the buggy construction is gone from every script ===');

// Scan CODE, not prose. The comment that documents this bug quotes the
// offending line, and a naive text scan flags the very file that explains
// it. Strip comments first.
//
// EXEMPT: scripts/diagnose_runaway_loop.js deliberately contains the
// buggy construction -- it is the reproduction, and it is bounded by a
// hard iteration cap. It exists to prove the bug, not to use it.
//
// ALSO EXEMPT: this file. It necessarily contains the pattern it scans
// for -- the regex literal IS the thing being searched for, so the scan
// finds itself. A linter that cannot distinguish "contains the pattern"
// from "contains the pattern" is not a linter.
const EXEMPT = new Set(['diagnose_runaway_loop.js', 'test_regex_flags_guard.js']);

function stripComments(src) {
  return src
    .replace(/\/\*[\s\S]*?\*\//g, ' ')
    .replace(/^\s*\/\/.*$/gm, ' ');
}

const scripts = fs.readdirSync(path.join(ROOT, 'scripts'))
  .filter((f) => f.endsWith('.js'))
  .map((f) => path.join(ROOT, 'scripts', f));

const offenders = [];
for (const s of scripts) {
  const base = path.basename(s);
  if (EXEMPT.has(base)) continue;
  const code = stripComments(fs.readFileSync(s, 'utf8'));
  // The dangerous shape: a ternary whose test reads `.includes('g')` but
  // whose branch yields the raw `.flags` value.
  if (/\?[^:]*\.flags[^:]*:\s*[^\n]*\.flags\s*\+/.test(code) ||
      /\.flags\s*\|\|\s*'g'\)\.includes/.test(code)) {
    offenders.push(base);
  }
}
check('no script builds a regex from the raw `.flags` value in a ternary',
  offenders.length === 0,
  `offenders: ${offenders.join(', ')}`);

const diag = fs.readFileSync(path.join(ROOT, 'scripts/diagnose_runaway_loop.js'), 'utf8');
check('the reproduction script is bounded by an iteration cap',
  /CAP = \d+/.test(diag) && /n >= CAP/.test(diag),
  'the reproduction could run unbounded');

console.log('\n=== the fix behaves correctly on a check with no flags key ===');

// The exact shape of the bug: no flags key at all.
const c = { pattern: '\\b\\w+,\\s+\\w+,\\s+\\w+,\\s+\\w+\\s+\\w+' };

// The OLD construction.
let oldRe;
try {
  oldRe = new RegExp(c.pattern, (c.flags || 'g').includes('g') ? c.flags : c.flags + 'g');
} catch (e) { oldRe = null; }
check('the old construction produces a NON-global regex',
  oldRe && !oldRe.global,
  oldRe ? `global=${oldRe.global}` : 'construction threw');
check('the old construction has lastIndex stuck at 0',
  oldRe && oldRe.lastIndex === 0 && !oldRe.global);

// Prove the infinite loop: a non-global regex returns the same match.
if (oldRe) {
  const text = 'x ' + 'shadows, waiting, hoping, for something ' + 'y';
  const a = oldRe.exec(text);
  const b = oldRe.exec(text);
  check('the old construction returns the SAME match on every exec',
    a && b && a.index === b.index && a[0] === b[0],
    `first index=${a && a.index}, second index=${b && b.index}`);
}

// The FIXED construction: normalise once, use the same value.
const flags = c.flags || 'g';
const newRe = new RegExp(c.pattern, flags.includes('g') ? flags : flags + 'g');
check('the fixed construction produces a GLOBAL regex', newRe.global);

const text = 'x ' + 'shadows, waiting, hoping, for something ' + 'y';
let count = 0;
let m;
while ((m = newRe.exec(text)) !== null) {
  count++;
  if (count > 10) break;
  if (m.index === newRe.lastIndex) newRe.lastIndex++;
}
check('the fixed construction terminates', count <= 10, `iterations=${count}`);
check('the fixed construction finds the match', count === 1, `count=${count}`);

console.log('\n=== the display script has an iteration cap ===');
const spansSrc = fs.readFileSync(path.join(ROOT, 'scripts/show_pattern_spans.js'), 'utf8');
const spansCode = stripComments(spansSrc);
check('show_pattern_spans.js caps its iterations',
  /MAX_ITERATIONS/.test(spansCode) && /iterations > MAX_ITERATIONS/.test(spansCode));
check('show_pattern_spans.js normalises the flags once',
  /const flags = c\.flags \|\| 'g'/.test(spansCode));
check('show_pattern_spans.js does not use the buggy ternary',
  !/\?[^:]*\.flags[^:]*:\s*[^\n]*\.flags\s*\+/.test(spansCode));

console.log('\n=== the runner is unaffected ===');
const runner = fs.readFileSync(path.join(ROOT, 'scripts/ab_check_runner.js'), 'utf8');
check('the runner passes the flags value directly',
  /check\.flags \|\| 'g'/.test(runner));
check('the runner has no flags ternary',
  !/\?[^:]*\.flags[^:]*:\s*[^\n]*\.flags\s*\+/.test(runner));

console.log(`\n  passed ${PASS}, failed ${FAIL}`);
if (FAIL > 0) process.exit(1);
