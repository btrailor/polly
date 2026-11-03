#!/usr/bin/env node
'use strict';

/**
 * ab_check_runner.js — Run a pack's DECLARED checks over a piece of output.
 *
 * The A/B validation needs to know whether an output violates the pack's
 * own rules. Two ways to do that:
 *
 *  - A hardcoded checker (what run-ab-validation.js had). It only knows
 *    norns Lua rules, so it cannot check a prose pack at all -- a rule like
 *    "DO NOT use thought tags" matches none of its norns patterns.
 *
 *  - A pack-declared check. The pack says how to verify itself: a phrase
 *    that must not appear, a pattern that must not appear, a count that
 *    must not be exceeded. This is domain knowledge, so it belongs with
 *    the domain.
 *
 * The norns pack's scope rules ("screen.* outside redraw", "while true at
 * top level") are not expressible as simple patterns -- they need to
 * understand function bodies and coroutine scope. The 2026-08-10 manual
 * audit found the old hardcoded checker had 28% PRECISION (9 true vs 23
 * false positives across 32 flags), and every scope-based rule was 100%
 * wrong. That is why a human had to correct the verdict by hand.
 *
 * So this runner supports a `scope` check kind: a rule that names the
 * enclosing function it is allowed in, and the runner tracks function
 * bodies properly instead of stripping them with a regex.
 *
 * Usage:
 *   node ab_check_runner.js --pack <pack-dir> --input <file> [--json]
 */

const fs = require('fs');
const path = require('path');

function getArg(name, def) {
  const i = process.argv.indexOf(`--${name}`);
  return i !== -1 && process.argv[i + 1] ? process.argv[i + 1] : def;
}
const hasFlag = (name) => process.argv.includes(`--${name}`);

/** Split Lua-ish source into lines, tracking the enclosing function of each. */
/**
 * Split source into lines, tracking the enclosing function of each.
 *
 * The `end` line CLOSES a scope, so it belongs to the function it closes
 * -- not to the parent. Getting that wrong is what made the old checker
 * 100% wrong on scope rules: it stripped function bodies with a regex and
 * then attributed the contents to the wrong function.
 *
 * Lua's `function name(...)` ... `end` is the shape handled here. A
 * `function` on one line with its `end` on another is the common case.
 */
function scopeMap(source) {
  const lines = source.split('\n');
  const scopes = [];
  const stack = []; // { name }

  // Block depth is tracked by counting `function` openers against `end`
  // closers, plus the OTHER Lua block openers (`if...then`, `for...do`,
  // `while...do`).
  //
  // The subtlety that broke the first version: a line can open AND close
  // blocks at once (`action = function(x) ... end`, `if x then y() end`).
  // Counting openers and closers independently and pushing one scope per
  // opener -- while popping one per `end` -- desynchronises the stack.
  //
  // Measured 2026-11-03 against a real norns script: the naive rule put
  // `screen.move()` at line 99 OUTSIDE redraw() even though it was plainly
  // inside it, because an inline handler's `end` had closed the wrong
  // scope. 7 false positives on a script with ZERO real violations.
  //
  // So: compute the NET change per line, and push exactly that many
  // scopes (naming the line's function, if any).
  const countTokens = (line, re) => (line.match(re) || []).length;
  const blockDelta = (line) => {
    const fn = countTokens(line, /\bfunction\b/g);
    const ends = countTokens(line, /\bend\b/g);
    const thens = countTokens(line, /\bthen\b/g);
    const dos = countTokens(line, /\bdo\b/g);
    // `for ... do` and `while ... do` each open one block; `repeat`
    // opens one and closes with `until`.
    const untils = countTokens(line, /\buntil\b/g);
    return fn + thens + dos - ends - untils;
  };

  for (const line of lines) {
    const trimmed = line.trim();
    const opens = /\bfunction\b\s*([A-Za-z0-9_.:]*)\s*\(/.exec(trimmed);
    const isEnd = /^\s*end\b/.test(trimmed);
    const delta = blockDelta(line);

    if (isEnd && stack.length && delta <= 0) {
      const closing = stack.pop();
      scopes.push({ text: line, scope: closing.name, closing: closing.name });
      continue;
    }

    scopes.push({
      text: line,
      scope: stack.length ? stack[stack.length - 1].name : null,
      opening: opens ? opens[1] : null,
    });

    for (let i = 0; i < delta; i++) {
      // The FIRST scope opened by a named function carries that name; any
      // further scopes on the same line are anonymous.
      stack.push({ name: (opens && opens[1] && i === 0) ? opens[1] : '(anonymous)' });
    }
  }
  return scopes;
}

/** Remove a named function's body from the source (for "outside X" checks). */
function stripFunction(source, fnName) {
  const lines = source.split('\n');
  const out = [];
  let skipping = false;
  let depth = 0;

  // Block nesting must be counted the same way scopeMap counts it, or the
  // stripper exits at a NESTED block's `end` and leaves the rest of the
  // function behind.
  //
  // Measured 2026-11-03 against a real norns script: redraw() contains a
  // `for` loop, and the stripper stopped at the loop's `end` -- leaving
  // five screen.* calls in the "stripped" output and producing a false
  // positive on a script with ZERO real violations.
  const countTokens = (line, re) => (line.match(re) || []).length;
  const blockDelta = (line) => {
    const fn = countTokens(line, /\bfunction\b/g);
    const ends = countTokens(line, /\bend\b/g);
    const thens = countTokens(line, /\bthen\b/g);
    const dos = countTokens(line, /\bdo\b/g);
    const untils = countTokens(line, /\buntil\b/g);
    return fn + thens + dos - ends - untils;
  };

  const re = new RegExp(`\\bfunction\\b\\s*${fnName.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\s*\\(`);
  for (const line of lines) {
    if (!skipping) {
      if (re.test(line)) {
        skipping = true;
        depth = 0;
        out.push(`  -- [stripped ${fnName}]`);
        continue;
      }
      out.push(line);
      continue;
    }
    // Inside the function: track nested blocks. The function's own body is
    // depth 0; any nested block raises it, and its `end` lowers it back.
    const d = blockDelta(line);
    if (d > 0) depth += d;
    if (d < 0) {
      if (depth === 0) {
        // This `end` closes the function itself.
        skipping = false;
        continue;
      }
      depth += d;
    }
  }
  return out.join('\n');
}

/** Run one declared check against the text. Returns a list of violations. */
function runCheck(check, text) {
  const kind = check.kind || 'pattern';
  const out = [];

  if (kind === 'phrase') {
    // A literal phrase that must not appear.
    const flags = check.caseSensitive ? 'g' : 'gi';
    const re = new RegExp(check.pattern.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), flags);
    const m = text.match(re);
    if (m) {
      out.push({
        rule: check.rule || check.description || check.pattern,
        ruleId: check.ruleId || null, evidence: `found ${m.length} occurrence(s) of "${check.pattern}"`,
      });
    }
    return out;
  }

  if (kind === 'pattern') {
    // A regex that must not match.
    let re;
    try {
      re = new RegExp(check.pattern, check.flags || 'g');
    } catch (e) {
      return [{ rule: check.rule || check.pattern, evidence: `invalid pattern: ${e.message}` }];
    }
    const m = text.match(re);
    if (m) {
      out.push({
        rule: check.rule || check.pattern,
        ruleId: check.ruleId || null, evidence: check.evidence || `matched ${m.length} time(s): ${m.slice(0, 3).join(', ')}`,
      });
    }
    return out;
  }

  if (kind === 'max-count') {
    let re;
    try {
      re = new RegExp(check.pattern, check.flags || 'g');
    } catch (e) {
      return [{ rule: check.rule || check.pattern, evidence: `invalid pattern: ${e.message}` }];
    }
    const n = (text.match(re) || []).length;
    const limit = check.limit === undefined ? 0 : check.limit;
    if (n > limit) {
      out.push({
        rule: check.rule || check.pattern,
        ruleId: check.ruleId || null, evidence: `${n} occurrences of "${check.pattern}" exceeds the limit of ${limit}`,
      });
    }
    return out;
  }

  if (kind === 'scope') {
    // The pattern is allowed ONLY inside the named function.
    // The old checker stripped function bodies with a regex and got it
    // wrong 100% of the time; this tracks scope line by line.
    const fn = check.function || check.scope;
    const scopes = scopeMap(text);
    let re;
    try {
      re = new RegExp(check.pattern, check.flags || 'g');
    } catch (e) {
      return [{ rule: check.rule || check.pattern, evidence: `invalid pattern: ${e.message}` }];
    }
    for (const s of scopes) {
      const m = s.text.match(re);
      if (!m) continue;
      const allowed = check.allowedFunctions && check.allowedFunctions.includes(s.scope);
      if (!allowed) {
        out.push({
          rule: check.rule || check.pattern,
          ruleId: check.ruleId || null, evidence: `${s.text.trim().slice(0, 80)} (outside ${fn || 'any allowed function'})`,
        });
      }
    }
    return out;
  }

  if (kind === 'outside-function') {
    // The pattern must not appear outside the named function.
    const fn = check.function;
    const stripped = stripFunction(text, fn);
    let re;
    try {
      re = new RegExp(check.pattern, check.flags || 'g');
    } catch (e) {
      return [{ rule: check.rule || check.pattern, evidence: `invalid pattern: ${e.message}` }];
    }
    const m = stripped.match(re);
    if (m) {
      out.push({
        rule: check.rule || check.pattern,
        ruleId: check.ruleId || null, evidence: check.evidence || `found outside ${fn}: ${m[0].trim().slice(0, 60)}`,
      });
    }
    return out;
  }

  if (kind === 'while-true-outside-coroutine') {
    // `while true` is CANONICAL inside a clock.run coroutine -- that is
    // the norns timing pattern. It is only a violation at the TOP LEVEL,
    // outside any function or coroutine.
    //
    // The old hardcoded checker stripped function bodies with a regex and
    // flagged EVERY `while true`, including the canonical one. The
    // 2026-08-10 manual audit marked it a false positive every time.
    //
    // So: find every `while true`, and flag it only if it is not inside
    // any block at all.
    const scopes = scopeMap(text);
    const whileRe = /\bwhile\s+true\b/;
    for (const s of scopes) {
      if (!whileRe.test(s.text)) continue;
      // s.scope is the innermost enclosing block name, or null at top
      // level. A `while true` inside ANY block is fine.
      if (s.scope === null) {
        out.push({
          rule: check.rule || 'while true at top level',
          ruleId: check.ruleId || null, evidence: check.evidence || 'while true loop at top level',
        });
      }
    }
    return out;
  }

  if (kind === 'after-definition') {
    // The pattern must not appear before the definition it depends on.
    // Only meaningful for `local function` helpers -- norns global
    // callbacks are hoisted and are NOT violations.
    const fn = check.function;
    const defRe = new RegExp(`function\\s+${fn.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\s*\\(`);
    const lines = text.split('\n');
    let defLine = -1;
    for (let i = 0; i < lines.length; i++) {
      if (defRe.test(lines[i])) { defLine = i; break; }
    }
    if (defLine === -1) return out; // never defined: not this rule's business
    let re;
    try {
      re = new RegExp(check.pattern, check.flags || 'g');
    } catch (e) {
      return [{ rule: check.rule || check.pattern, evidence: `invalid pattern: ${e.message}` }];
    }
    for (let i = 0; i < defLine; i++) {
      if (re.test(lines[i])) {
        out.push({
          rule: check.rule || check.pattern,
          ruleId: check.ruleId || null, evidence: `used before defined at line ${i + 1}: ${lines[i].trim().slice(0, 70)}`,
        });
        break;
      }
    }
    return out;
  }

  return [{ rule: check.rule || '(unknown check)', evidence: `unknown check kind "${kind}"` }];
}

function main() {
  const packDir = getArg('pack');
  const input = getArg('input');
  if (!packDir || !input) {
    console.error('Usage: ab_check_runner.js --pack <pack-dir> --input <file> [--json]');
    process.exit(2);
  }

  const validationPath = [
    path.join(packDir, 'validation.json'),
    path.join(packDir, 'validation', 'ab.json'),
  ].find((f) => fs.existsSync(f));
  if (!validationPath) {
    console.error(`no validation config in ${packDir}`);
    process.exit(2);
  }
  const cfg = JSON.parse(fs.readFileSync(validationPath, 'utf8'));
  const checks = cfg.checks || [];
  const text = fs.readFileSync(input, 'utf8');

  const violations = [];
  for (const check of checks) {
    violations.push(...runCheck(check, text));
  }

  if (hasFlag('json')) {
    console.log(JSON.stringify({ violations, count: violations.length, checksRun: checks.length }));
  } else {
    console.log(`Checks run: ${checks.length}`);
    console.log(`Violations: ${violations.length}`);
    for (const v of violations) {
      console.log(`  - [${v.rule}] ${v.evidence}`);
    }
  }
}

if (require.main === module) main();

module.exports = { runCheck, scopeMap, stripFunction };
