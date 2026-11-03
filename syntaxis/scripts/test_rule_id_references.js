#!/usr/bin/env node
'use strict';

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

const fs = require('fs');
const path = require('path');

let PASS = 0;
let FAIL = 0;
function check(name, condition, detail = '') {
  if (condition) { PASS++; console.log(`  [PASS] ${name}`); }
  else { FAIL++; console.log(`  [FAIL] ${name}${detail ? ' — ' + detail : ''}`); }
}

const SYN = path.join(__dirname, '..');
const SCRIPTS = path.join(SYN, 'scripts');

// A rule id in the current (text-derived) form: R-<file>-<slug words>.
const ID_PATTERN = /\bR-[a-z]+(?:-[a-z]+)*-[a-z']{4,}(?:-[a-z']{4,})*(?:-[a-z']{4,})?\b/g;

// The id must be LONG enough to be text-derived. A positional id is
// R-<file>-<NN>; a text-derived id always has at least two slug words.
const POSITIONAL = /\bR-[a-z]+(?:-[a-z]+)*-\d{2}\b/;

console.log('=== no script hardcodes a positional rule id ===');
{
  const files = fs.readdirSync(SCRIPTS).filter((f) => f.endsWith('.py') || f.endsWith('.js'));
  const offenders = [];
  for (const f of files) {
    const src = fs.readFileSync(path.join(SCRIPTS, f), 'utf8');
    // Ignore comments and docstrings: a historical note may mention
    // the old id, which is fine and useful.
    const code = src
      .split('\n')
      .filter((l) => !/^\s*(#|\*|\/\/)/.test(l))
      .join('\n');
    const hits = code.match(POSITIONAL);
    if (hits) offenders.push(`${f}: ${hits.join(', ')}`);
  }
  check('no executable line references a positional rule id',
    offenders.length === 0, offenders.join(' | '));
}

console.log('');
console.log('=== scripts resolve rules by text ===');
{
  const files = fs.readdirSync(SCRIPTS).filter((f) => f.endsWith('.py') || f.endsWith('.js'));
  const offenders = [];
  for (const f of files) {
    const src = fs.readFileSync(path.join(SCRIPTS, f), 'utf8');
    const code = src
      .split('\n')
      .filter((l) => !/^\s*(#|\*|\/\/)/.test(l))
      .join('\n');
    // A rule id used as a comparison VALUE (not a docstring mention).
    const used = code.match(/['"]R-[a-z][a-z0-9-]+['"]/g);
    if (used) offenders.push(`${f}: ${used.join(', ')}`);
  }
  check('no script compares a rule id as a string literal',
    offenders.length === 0, offenders.join(' | '));
}

console.log('');
console.log('=== the pack\'s own references are all valid ===');
{
  const PACK = path.join(SYN, 'packs', 'creative-prose');
  const sidecar = JSON.parse(fs.readFileSync(path.join(PACK, 'rules.json'), 'utf8'));
  const ids = new Set(sidecar.rules.map((r) => r.id));
  const cfg = JSON.parse(fs.readFileSync(path.join(PACK, 'validation.json'), 'utf8'));

  const checkIds = cfg.checks.map((c) => c.ruleId);
  check('every check names a rule that exists',
    checkIds.every((id) => ids.has(id)),
    checkIds.filter((id) => !ids.has(id)).join(', '));

  const promptIds = [...new Set(cfg.prompts.flatMap((p) => p.exercises || []))];
  check('every prompt reference names a rule that exists',
    promptIds.every((id) => ids.has(id)),
    promptIds.filter((id) => !ids.has(id)).join(', '));
  check('the prompts exercise a useful number of rules',
    promptIds.length >= 20, `only ${promptIds.length}`);

  // A prompt reference must name a rule whose text is distinct -- i.e.
  // the reference was remapped, not left pointing at a shifted id.
  const byId = new Map(sidecar.rules.map((r) => [r.id, r.text]));
  const dupes = new Set();
  const seen = new Map();
  for (const id of promptIds) {
    const t = (byId.get(id) || '').slice(0, 40);
    if (seen.has(t)) dupes.add(t);
    seen.set(t, id);
  }
  check('no two prompt references collapse onto the same rule text',
    dupes.size === 0, [...dupes].join(' | '));
}

console.log('');
console.log(`passed ${PASS}, failed ${FAIL}`);
if (FAIL > 0) process.exit(1);
