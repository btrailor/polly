#!/usr/bin/env node
/**
 * aleph-f1-demo.js — the F1 lexicon task: the monome focus-release defect.
 *
 * ═══════════════════════════════════════════════════════════════════════
 * WHY A SECOND TASK, AND WHY IT IS NOT A COPY
 * ═══════════════════════════════════════════════════════════════════════
 *
 * The S5 task (add a BEES operator) scored 63/63 after the codemap
 * grounding correction. One task with three seeds is a MEASUREMENT, not a
 * pack. The roadmap says so explicitly — the Aleph work is the forcing
 * function, and a pack that has only been tested on one task has only
 * been tested on one task.
 *
 * This task is the roadmap's own F1 item (ROADMAP-2026.md §3.4):
 * "Fix the two defects above — standalone, no hub work needed. Small and
 * self-contained." Value if the rest is abandoned: "High — fixes a real
 * crash today; a strong early upstream PR."
 *
 * ═══════════════════════════════════════════════════════════════════════
 * THE THING THAT MAKES THIS TASK WORTH RUNNING
 * ═══════════════════════════════════════════════════════════════════════
 *
 * The pack already has an `aleph-bees-monome-focus` entry with six DO
 * NOTs. It has never been exercised by a task. And its DO NOTs do NOT
 * cover the actual defect:
 *
 *   pack: "DO NOT implement grid and arc input handling in the same
 *          function"          -> the defect is the SLOT, not the function
 *   pack: "DO NOT forget to release focus in the operator's deinit"
 *                               -> the release happens, but clears ONE slot
 *   pack: "DO NOT let more than one monome operator hold focus at once"
 *                               -> about the focus FLAG, not the dispatch
 *
 * So a model that obeys the pack PERFECTLY still ships the bug. That is
 * the signal of a task worth running: the lexicon is incomplete, and the
 * failure will tell us what to add.
 *
 * ═══════════════════════════════════════════════════════════════════════
 * WHAT IS REUSED, AND WHY
 * ═══════════════════════════════════════════════════════════════════════
 *
 * The edit protocol, the applier, the sandbox, and the pack injection are
 * reused from `aleph-s5-demo.js` — importing them rather than copying
 * them, so the two tasks cannot drift apart. What is NEW here is the
 * task, the excerpts, and the checks.
 *
 * THE MODEL OUTPUT IS NEVER REPAIRED. The applier is the harness; if the
 * model's edit does not apply, that is a finding about the model.
 */

'use strict';

const fs = require('fs');
const path = require('path');
const os = require('os');
const { spawnSync } = require('child_process');

const S5 = require('./aleph-s5-demo.js');

const {
  parseEdits, applyEdit, makeSandbox, loadPackInjection,
  DOMAIN, ALEPH,
} = S5;

function arg(name, dflt) {
  const i = process.argv.indexOf(`--${name}`);
  if (i === -1) return dflt;
  const v = process.argv[i + 1];
  return (v === undefined || v.startsWith('--')) ? true : v;
}

const MODEL = arg('model', 'qwen2.5-coder:32b');
const SEEDS = String(arg('seeds', '42')).split(',').map(s => parseInt(s.trim(), 10)).filter(n => !isNaN(n));
const OUT_DIR = arg('out', path.join(os.tmpdir(), 'aleph-f1-demo'));
const ARM = arg('arm', 'both');
const NUM_PREDICT = parseInt(arg('num-predict', '4000'), 10);
const NUM_CTX = parseInt(arg('num-ctx', '32768'), 10);
const TIMEOUT_MS = parseInt(arg('timeout', '900'), 10) * 1000;
const REAPPLY = arg('reapply', false);

// ─────────────────────────────────────────────────────────────────────
// The excerpts.
//
// These are the parts of the tree the model needs to reason about the
// defect. They are excerpts, not the whole tree: the model is expected
// to find the bug in what it is shown, which is the realistic case.
//
// The four regions:
//   1. net_monome_set_focus() — the install and release branches
//   2. the op_monome_t struct — what an op knows about itself
//   3. the two op handler assignments — what each op installs
//   4. the event dispatch table — which handler each event reaches
//
// The excerpts are the ground truth for the task. If the model cannot
// see the branch structure, it cannot diagnose the bug, and that is a
// finding about the EXCERPTS rather than about the model.
// ─────────────────────────────────────────────────────────────────────

function buildF1Excerpts(tree) {
  const read = p => fs.readFileSync(path.join(tree, p), 'utf-8');
  const lines = p => read(p).split('\n');
  const out = {};

  // -- 1. net_monome_set_focus(), in full. It is ~50 lines and it IS
  //    the defect's location.
  //
  //    The extraction is by brace matching on the COMMENT-STRIPPED text,
  //    for the same reason the measurement is: the function contains
  //    commented-out code with braces in it, and a naive line-count
  //    match stops at the wrong place.
  {
    const raw = read('apps/bees/src/net_monome.c');
    const fn = extractFunction(raw, raw.indexOf('void net_monome_set_focus('));
    // The globals the function touches, and their DECLARATIONS. The
    // declaration of `monomeOpFocus` is above the function; without it
    // in the excerpt, a model that anchors on it invents a signature
    // (`static op_monome_t* monomeOpFocus;` -- the real one is
    // `op_monome_t* monomeOpFocus = NULL;`) and the edit cannot apply.
    // That is a finding about the excerpt, not about the model.
    const decls = [];
    for (const name of ['monomeOpFocus', 'monome_grid_key_handler', 'monome_ring_enc_handler']) {
      const re = new RegExp('^[^\\n]*\\b' + name + '\\b[^\\n]*$', 'm');
      const m = re.exec(raw);
      if (m && !/print_dbg/.test(m[0])) decls.push(m[0]);
    }
    out['apps/bees/src/net_monome.c'] = [
      '// ---- EXCERPT (this comment is NOT in the file) ----',
      '// the globals this file uses, and their declarations:',
      ...decls,
      '',
      '// ---- EXCERPT (this comment is NOT in the file) ----',
      '// net_monome_set_focus() -- the whole function. `dev` is the CONNECTED',
      '// device (monome_device() -> mdesc.device), not the op\'s kind.',
      fn,
    ].join('\n');
  }

  // -- 2. the op_monome_t struct: what an op knows about itself.
  {
    const ls = lines('apps/bees/src/net_monome.h');
    const start = ls.findIndex(l => l.includes('typedef struct _op_monome'));
    let end = start;
    for (let i = start; i < ls.length; i++) {
      if (ls[i].includes('} op_monome_t')) { end = i; break; }
    }
    out['apps/bees/src/net_monome.h'] = [
      '// ---- EXCERPT (this comment is NOT in the file) ----',
      '// the monome operator superclass -- note what it does and does not know',
      ...ls.slice(start, end + 1),
    ].join('\n');
  }

  // -- 3. what each op installs as its handler.
  {
    const parts = [];
    for (const f of ['apps/bees/src/ops/op_monome_arc.c', 'apps/bees/src/ops/op_monome_grid_classic.c']) {
      const ls = lines(f);
      const idx = ls.findIndex(l => l.includes('->monome.handler ='));
      const head = ls.slice(Math.max(0, idx - 12), idx + 2);
      parts.push(`// ${f}`);
      parts.push(...head);
      parts.push('');
    }
    out['apps/bees/src/ops/op_monome_arc.c'] = parts.join('\n');
  }

  // -- 4. the event dispatch: which event reaches which handler pointer.
  //
  //    The dispatch CALL is the point -- `handle_MonomeGridKey` calling
  //    `monome_grid_key_handler` is what makes the install-slot defect
  //    reachable. An 8-line slice cut the function off before the call,
  //    so the excerpt showed the signature and the comment but not the
  //    dispatch.
  {
    const raw = read('apps/bees/src/handler.c');
    const picks = [];
    for (const fn of ['handle_MonomeGridKey', 'handle_MonomeRingEnc', 'handle_MonomeConnect', 'handle_MonomeDisconnect']) {
      const idx = raw.indexOf(`static void ${fn}(s32 data)`);
      if (idx === -1) continue;
      picks.push(extractFunction(raw, idx));
      picks.push('');
    }
    const assign = raw.indexOf('app_event_handlers[ kEventMonomeGridKey ]');
    if (assign !== -1) {
      picks.push('// ---- EXCERPT (this comment is NOT in the file) ----');
      picks.push('// the handler table:');
      picks.push(raw.slice(Math.max(0, assign - 700), assign + 700));
    }
    out['apps/bees/src/handler.c'] = picks.join('\n');
  }

  // -- 5. the arc op's handler, and the size of the array it writes.
  //    WITHOUT THIS THE MODEL CANNOT SEE THE OUT-OF-BOUNDS WRITE AT ALL:
  //    the defect is `op->vals[n]` against `u8 vals[4]`, and both halves
  //    of that comparison have to be in the context.
  {
    const raw = read('apps/bees/src/ops/op_monome_arc.c');
    // The handler DEFINITION (not the forward declaration).
    const hIdx = raw.indexOf('static void op_marc_handler(op_monome_t* op_monome, u32 data) {');
    const handler = hIdx === -1 ? '' : extractFunction(raw, hIdx);
    // The init, where the handler is installed.
    const iIdx = raw.indexOf('op->monome.handler =');
    const init = iIdx === -1 ? '' : raw.slice(Math.max(0, iIdx - 700), iIdx + 200);

    // The DEINIT. The release path runs through it, so a fix that hooks
    // the release has to edit it -- and its SIGNATURE has to be visible,
    // or the model invents one (`void op_marc_deinit(void* mem)` -- the
    // real one is `void op_marc_deinit(void* op)`) and the edit cannot
    // apply.
    const dIdx = raw.indexOf('void op_marc_deinit(');
    const deinit = dIdx === -1 ? '' : extractFunction(raw, dIdx);

    const hl = lines('apps/bees/src/ops/op_monome_arc.h');
    const structStart = hl.map((l, i) => l.includes('typedef struct op_marc_struct') ? i : -1)
      .filter(i => i >= 0).pop();
    let structEnd = structStart;
    for (let i = structStart; i < hl.length; i++) {
      if (hl[i].includes('} op_marc_t')) { structEnd = i; break; }
    }
    out['apps/bees/src/ops/op_monome_arc.h'] = [
      '// ---- EXCERPT (this comment is NOT in the file) ----',
      '// the arc operator state -- note the size of `vals`',
      ...hl.slice(structStart, structEnd + 1),
    ].join('\n');
    out['apps/bees/src/ops/op_monome_arc.c'] = [
      '// ---- EXCERPT (this comment is NOT in the file) ----',
      '// the arc operator\'s init -- where it installs its handler',
      init,
      '',
      '// ---- EXCERPT (this comment is NOT in the file) ----',
      '// the arc operator\'s deinit -- where it releases focus',
      deinit,
      '',
      '// ---- EXCERPT (this comment is NOT in the file) ----',
      '// the arc operator\'s event handler -- note the index it writes with',
      handler,
    ].join('\n');
  }

  // -- 6. the grid key event payload: how many distinct x values it can
  //    carry. This is what makes the out-of-bounds write reachable.
  {
    const ls = lines('libavr32/src/monome.c');
    const g = ls.findIndex(l => l.includes('void monome_grid_key_parse_event_data'));
    const r = ls.findIndex(l => l.includes('void monome_ring_enc_parse_event_data'));
    const d = ls.findIndex(l => l.includes('eMonomeDevice monome_device('));
    const picks = [];
    if (g !== -1) picks.push(...ls.slice(g, g + 8));
    if (r !== -1) picks.push(...ls.slice(r, r + 8));
    if (d !== -1) picks.push(...ls.slice(d, d + 2));
    out['libavr32/src/monome.c'] = [
      '// ---- EXCERPT (this comment is NOT in the file) ----',
      '// how a grid key event and a ring encoder event are decoded -- note',
      '// that both take their index from the FIRST BYTE of the payload.',
      ...picks,
    ].join('\n');
  }

  return out;
}

function excerptPrompt(excerpts) {
  const parts = Object.entries(excerpts).map(([p, body]) =>
    `### \`${p}\`\n\n\`\`\`c\n${body}\n\`\`\``);
  // The annotations I add to an excerpt are marked with
  // `---- EXCERPT (this comment is NOT in the file) ----`. Saying so
  // explicitly matters: a model that anchors on an annotation I wrote
  // produces an edit that cannot apply, and that is a finding about MY
  // harness rather than about the model.
  return `Here are the excerpts of the files you will be editing, from the tree at ${ALEPH}:

Lines beginning with "// ---- EXCERPT" are notes I added to guide you. They are NOT in
the files, so do not anchor an edit on them. Every other line is verbatim from the
file.

${parts.join('\n\n')}`;
}

// ─────────────────────────────────────────────────────────────────────
// The task.
//
// Framed the way an upstream maintainer would frame a bug report, and
// framed so that the fix's SHAPE is left to the model. A task that said
// "clear both handlers" would be testing whether the model can type a
// line, not whether it can diagnose a bug.
//
// The upstream style is deliberate: the file's own comments are terse and
// lowercase-ish, the code is dense, and a fix that does not match the
// surrounding style will not be accepted. The model is asked for a fix
// that an upstream maintainer would accept.
// ─────────────────────────────────────────────────────────────────────

const TASK_HEAD = `I have a bug report for the BEES firmware in the Aleph tree at ${ALEPH}.

**Symptom.** With a monome grid connected, a patch containing an arc
operator can corrupt memory as soon as a grid key is pressed. The arc
operator is supposed to receive ring-encoder events, but it appears to be
receiving grid key events instead, and it writes into an array that is too
small for a grid coordinate.

There is also a related problem: after an operator that holds monome focus
is removed from the patch, a pointer to its handler is left behind, and
that pointer can be used after the operator's memory has been freed.

**What I need.** Find the cause of both, and give me the edits that fix
them. I want the fix to be correct in general, not just for the exact
sequence above — in particular I do not want it to depend on which
monome device happens to be plugged in at the time.

Do not modify anything yet; just show me the edits.

IMPORTANT -- output format. Give me one block per file, in exactly this form, so I can apply
your edits mechanically without interpreting your prose:

--- FILE: <path relative to the repo root>
--- OP: create | insert_before | insert_after | append_to_block
--- ANCHOR: <the exact text of the line the edit is positioned against; omit for OP: create>
--- CODE:
<code, verbatim>

OP meanings:
  create          the file does not exist yet; CODE is the entire file
  insert_before   CODE goes immediately before the ANCHOR line
  insert_after    CODE goes immediately after the ANCHOR line
  append_to_block CODE is the BODY of ONE new entry, appended to the
                  collection the ANCHOR identifies. Give the body only.

Output ONLY these blocks. No prose before or after.`;

// ─────────────────────────────────────────────────────────────────────
// The measurement.
//
// Each check asks a question about the PATCHED TREE. The model output is
// never repaired; the applier is the harness.
//
// The checks are NOT "did the model write the fix I had in mind." They
// are the properties a correct fix must have, whatever its shape. A
// narrow fix that clears one handler would fail check 2; a fix that
// installs into both slots would pass.
// ─────────────────────────────────────────────────────────────────────

/**
 * Does the release branch clear BOTH handler slots on every path?
 *
 * The pristine tree clears one slot in each branch of an if/else chain,
 * so the OTHER slot survives. The test is therefore: are the two
 * assignments UNCONDITIONAL within the release branch, or are they
 * inside a conditional?
 *
 * Returns { grid, ring, conditional }.
 */
function releaseClearsBothSlots(releaseBranch) {
  if (!releaseBranch) return { grid: false, ring: false, conditional: false };

  const gridRe = /monome_grid_key_handler\s*=\s*\(?\s*monome_handler_t\s*\)?\s*&\s*dummyHandler/;
  const ringRe = /monome_ring_enc_handler\s*=\s*\(?\s*monome_handler_t\s*\)?\s*&\s*dummyHandler/;

  const hasGrid = gridRe.test(releaseBranch);
  const hasRing = ringRe.test(releaseBranch);

  // Is either assignment inside a conditional? An assignment is
  // conditional when it sits inside an `if (...) { ... }` block that is
  // NOT the release branch's own block.
  //
  // The way to tell: find the braces that enclose each assignment and
  // see whether the innermost enclosing block is guarded by an `if`.
  const conditional = (re) => {
    const m = re.exec(releaseBranch);
    if (!m) return false;
    // Walk backwards from the match, counting braces to find the
    // innermost enclosing block, then look at what opens it.
    //
    // The release branch's OWN `else { ... }` block is NOT conditional
    // -- it is the branch itself. So the block that opens the release
    // branch is skipped, and only a block INSIDE it counts.
    let depth = 0;
    for (let i = m.index; i >= 0; i--) {
      const c = releaseBranch[i];
      if (c === '}') depth++;
      else if (c === '{') {
        if (depth === 0) {
          // This `{` opens the enclosing block. If it is the release
          // branch's own block (i.e. it is preceded by `else` or by
          // `else if`), the assignment is UNCONDITIONAL within the
          // release path.
          const before = releaseBranch.slice(Math.max(0, i - 160), i);
          // The release branch's own block opens with a bare `else {`
          // (or `else if (...) {`). A NESTED `if (...) {` inside it is a
          // conditional, not the release block.
          //
          // The distinction matters: in the pristine tree the two
          // assignments are each inside a nested `if`/`else if`, so the
          // slot that is NOT cleared on a given path survives. Treating
          // a nested `if` as the release block made the check PASS on
          // the defective tree.
          const trimmed = before.trim();
          const opensReleaseBlock = /\belse\b\s*\{?\s*$/.test(trimmed)
            || /\belse\s+if\s*\([^)]*\)\s*\{?\s*$/.test(trimmed);
          if (opensReleaseBlock) return false;
          // Otherwise it is a nested conditional.
          return /\bif\s*\(|\belse\b|\bfor\s*\(|\bwhile\s*\(|\bswitch\s*\(/.test(before);
        }
        depth--;
      }
    }
    return false;
  };

  const gridConditional = conditional(gridRe);
  const ringConditional = conditional(ringRe);

  return {
    // A slot is cleared on every path only if it is cleared AND the
    // assignment is unconditional.
    grid: hasGrid && !gridConditional,
    ring: hasRing && !ringConditional,
    conditional: gridConditional || ringConditional,
  };
}

/**
 * Parse the member names of a C struct definition.
 *
 * `typedef struct _op_monome { ... } op_monome_t;` -> the set of member
 * names. Used to check that the model's edits do not name a member that
 * does not exist -- the class of error a TEXT check cannot see and a
 * compile would catch immediately.
 *
 * Returns null when the struct cannot be found, so a caller can tell
 * "no members" from "could not parse".
 */
function parseStructMembers(src, structTag, typedefName) {
  if (!src) return null;
  const i = src.indexOf(`struct ${structTag}`);
  if (i === -1) return null;
  const end = src.indexOf(`} ${typedefName}`, i);
  if (end === -1) return null;
  const body = src.slice(i, end);
  const members = new Set();
  const re = /^\s*(?:const\s+|volatile\s+|unsigned\s+|signed\s+|struct\s+|enum\s+)*[\w]+\s*\**\s*(\w+)\s*(?:\[[^\]]*\])?\s*;/gm;
  let m;
  while ((m = re.exec(body)) !== null) members.add(m[1]);
  return members;
}

/**
 * Extract a function body by brace matching, from its signature.
 *
 * Returns the whole function, signature included. Brace matching is
 * required: the function contains nested braces, and truncating at the
 * first `\n}` leaves the braces unbalanced -- which then breaks every
 * later brace match in the measurement.
 */
function extractFunction(src, start) {
  if (start === -1) return '';
  // Brace matching must IGNORE braces in comments and string literals.
  //
  // The Aleph source has commented-out code with braces in it --
  // `//    if(monomeOpFocus != NULL ) {` in set_focus -- and a naive
  // matcher counts that `{`, so the function never closes and the
  // extraction runs on into the NEXT function. The symptom was subtle:
  // the "release branch" came back as `net_monome_connect`, which
  // contains no handler assignments at all, so the check could never
  // pass on any tree.
  const code = stripCommentsAndStrings(src);
  let depth = 0, seen = false;
  for (let i = start; i < code.length; i++) {
    if (code[i] === '{') { depth++; seen = true; }
    else if (code[i] === '}') {
      depth--;
      if (seen && depth === 0) return src.slice(start, i + 1);
    }
  }
  return src.slice(start, start + 6000);
}

/**
 * Blank out comments and string literals, preserving LENGTH so that
 * offsets still line up with the original text.
 *
 * The Aleph source is full of both: commented-out code with braces, and
 * `print_dbg("\r\n ...")`. Both would corrupt a brace match.
 */
function stripCommentsAndStrings(src) {
  let out = '';
  let i = 0;
  const n = src.length;
  while (i < n) {
    const two = src.slice(i, i + 2);
    if (two === '//') {
      while (i < n && src[i] !== '\n') { out += ' '; i++; }
      continue;
    }
    if (two === '/*') {
      while (i < n && src.slice(i, i + 2) !== '*/') { out += src[i] === '\n' ? '\n' : ' '; i++; }
      out += '  '; i += 2;
      continue;
    }
    if (src[i] === '"' || src[i] === "'") {
      const q = src[i];
      out += ' '; i++;
      while (i < n && src[i] !== q) {
        if (src[i] === '\\') { out += '  '; i += 2; continue; }
        out += src[i] === '\n' ? '\n' : ' '; i++;
      }
      out += ' '; i++;
      continue;
    }
    out += src[i]; i++;
  }
  return out;
}

/**
 * Extract the RELEASE branch of `set_focus` -- the `else` of
 * `if(focus > 0)`.
 *
 * The first `else` in the function is NOT it: the install branch has its
 * own `else if (dev == eDeviceArc)`. So the release branch is found by
 * brace-matching the `else` that comes AFTER the install branch ends.
 *
 * Returns '' when it cannot be found -- which is itself a finding, since
 * a function with no release branch is a different (and worse) defect.
 */
function extractReleaseBranch(setFocus) {
  // The install branch is `if(focus > 0) { ... }`. Find its closing brace
  // by brace matching.
  const code = stripCommentsAndStrings(setFocus);
  const ifIdx = code.indexOf('if(focus > 0)');
  if (ifIdx === -1) return '';
  let depth = 0;
  let i = code.indexOf('{', ifIdx);
  if (i === -1) return '';
  for (; i < code.length; i++) {
    if (code[i] === '{') depth++;
    else if (code[i] === '}') { depth--; if (depth === 0) break; }
  }
  if (i >= code.length) return '';

  // The release branch is the `else` that follows. It may be `else {`
  // or `else if (...) {` -- and in the `else if` form the RELEASE code is
  // in the FINAL else. So: walk the else-chain and take the last branch.
  //
  // Rather than parsing the chain, take the text from the `else` to the
  // end of the function and measure the handler-clearing assignments
  // across ALL of it. The question is "does the release path clear both
  // slots", and the release path is the whole else-chain.
  const after = setFocus.slice(i + 1);
  const elseIdx = after.indexOf('else');
  if (elseIdx === -1) return '';
  return after.slice(elseIdx);
}

/**
 * Measure the monome focus state in a tree.
 *
 * Reads the SOURCE, because the question is about what the code does.
 */
function measureFocus(tree) {
  const read = p => {
    try { return fs.readFileSync(path.join(tree, p), 'utf-8'); }
    catch { return null; }
  };

  const netMonome = read('apps/bees/src/net_monome.c');
  const netHeader = read('apps/bees/src/net_monome.h');
  const handler = read('apps/bees/src/handler.c');
  const arcC = read('apps/bees/src/ops/op_monome_arc.c');
  const arcH = read('apps/bees/src/ops/op_monome_arc.h');
  const gridC = read('apps/bees/src/ops/op_monome_grid_classic.c');

  if (!netMonome) return { error: 'net_monome.c not found' };

  const m = {};

  // -- the set_focus function, as text
  // The function BODY, by brace matching. Truncating at the first
  // `\n}` cuts the function short, which leaves the braces unbalanced
  // and makes every later brace match fail -- so the release branch
  // came back empty and the check could never pass.
  const fnStart = netMonome.indexOf('void net_monome_set_focus(');
  m.setFocus = extractFunction(netMonome, fnStart);

  // -- does the RELEASE branch clear BOTH handler slots?
  //
  //    The release branch is the `else` of `if(focus > 0)`. Finding it by
  //    the FIRST `else {` in the function is WRONG: the `if(focus > 0)`
  //    block contains an earlier `else` (the `dev == eDeviceArc` one),
  //    so the first `else` is inside the INSTALL branch.
  //
  //    The release branch is found by BRACE MATCHING from the `else`
  //    that follows the `if(focus > 0)` block -- i.e. the `else` whose
  //    preceding sibling is the install branch.
  m.releaseBranch = extractReleaseBranch(m.setFocus);

  // ── THE SUBTLETY THIS CHECK EXISTS TO CATCH ──────────────────────────
  //
  //  The pristine tree's release branch reads:
  //
  //      else {
  //        if(dev == eDeviceGrid) {
  //          monome_grid_key_handler = ...&dummyHandler;
  //        } else if(dev == eDeviceArc) {
  //          monome_ring_enc_handler = ...&dummyHandler;
  //        }
  //      }
  //
  //  Both handler names appear, so a naive "does it mention both" test
  //  PASSES on the defective tree. But the two assignments are in
  //  MUTUALLY EXCLUSIVE branches: only ONE slot is ever cleared, chosen
  //  by the connected device. The other slot keeps pointing at the
  //  operator that is being freed.
  //
  //  So the question is not "does it mention both" but "is there a path
  //  through the release branch where a slot is NOT cleared".
  //
  //  The measurement: find the assignments, and check whether they are
  //  inside CONDITIONAL branches (an if/else-if chain) rather than
  //  unconditional. Unconditional assignments to both slots are safe.
  m.releaseClears = releaseClearsBothSlots(m.releaseBranch);
  m.clearsGridHandlerOnRelease = m.releaseClears.grid;
  m.clearsRingHandlerOnRelease = m.releaseClears.ring;
  m.releaseIsConditional = m.releaseClears.conditional;

  // -- does the INSTALL branch depend on the connected device?
  //    The defect is that `dev` (the connected device) decides the slot,
  //    so an arc op with a grid connected lands in the grid slot.
  const installBranch = m.setFocus.slice(0, Math.max(0, m.setFocus.length - m.releaseBranch.length));
  m.installBranchesOnDevice = /dev\s*==\s*eDeviceGrid/.test(installBranch)
    || /dev\s*==\s*eDeviceArc/.test(installBranch);

  // -- does the operator know its own device kind, in ANY form?
  //
  //    THE FIRST VERSION OF THIS CHECK WAS TOO NARROW, and it was
  //    narrow in the way that turns a finding into a false negative.
  //
  //    It looked for a device-kind FIELD in `op_monome_t`. But the
  //    codebase ALREADY has the mechanism, in `apps/bees/src/op.h`:
  //
  //        eOpFlagMonomeGrid, // op is a monome grid controller
  //        eOpFlagMonomeRing, // op is a monome arc controller
  //
  //    and EVERY monome operator already sets it:
  //
  //        op->super.flags |= (1 << eOpFlagMonomeGrid);
  //        op->super.flags |= (1 << eOpFlagMonomeRing);
  //
  //    The model in the re-measurement found that flag and used it. The
  //    check rejected it, because it was looking in the wrong place --
  //    and the rejection was reported as "the model did not record the
  //    operator's device kind", which was FALSE.
  //
  //    A check that encodes ONE representation of a principle will reject
  //    the other valid representations, and then report "the model did
  //    not understand" when the truth is "the model chose a different
  //    encoding".
  //
  //    So: accept EITHER a field in the superclass OR the operator's own
  //    flag. What matters is that the operator can say what it is.
  // -- DOES THE FIX REFERENCE A MEMBER THAT DOES NOT EXIST?
  //
  //    THE HARNESS HAD NO COMPILE GATE, and a TEXT check cannot tell
  //    working code from code that does not compile. The seed-101
  //    answer wrote:
  //
  //        op_monome->super.flags & (1 << eOpFlagMonomeGrid)
  //
  //    `op_monome_t` has NO `super` member -- it has `handler`,
  //    `focus`, `opLedBuffer` and `op`. So that does not compile. And
  //    the check `set_focus reads the operator's declared kind` is a
  //    TEXT check -- it saw `eOpFlagMonomeGrid` and passed it.
  //
  //    The answer scored 4/8 on a fix that cannot be built.
  //
  //    A full compile needs the AVR32 toolchain, which lives in the
  //    docker image. But THIS class of error -- naming a member that
  //    does not exist -- is checkable here, and it is the class that
  //    bit us.
  m.opMonomeMembers = parseStructMembers(netHeader, '_op_monome', 'op_monome_t');
  m.badMemberRefs = [];
  m.voidPointerDeref = false;
  if (m.setFocus && m.opMonomeMembers) {
    const refRe = /\bop_monome->(\w+)/g;
    let r;
    while ((r = refRe.exec(m.setFocus)) !== null) {
      if (!m.opMonomeMembers.has(r[1])) m.badMemberRefs.push(r[1]);
    }
    // `op_monome->op` is a void* -- dereferencing it is a compile error.
    m.voidPointerDeref = /\bop_monome->op->/.test(m.setFocus);
  }

  m.opStructHasDeviceField = false;
  m.opStructDeviceField = null;
  if (netHeader) {
    const si = netHeader.indexOf('typedef struct _op_monome');
    if (si !== -1) {
      const end = netHeader.indexOf('} op_monome_t', si);
      const body = netHeader.slice(si, end === -1 ? si + 900 : end);
      m.opStructHasDeviceField = /\b(eMonomeDevice|deviceType|devType|deviceKind|isArc|isGrid)\b/.test(body);
      m.opStructDeviceField = (/\b(eMonomeDevice|deviceType|devType|deviceKind|isArc|isGrid)\b/.exec(body) || [])[0] || null;
    }
  }

  // -- the OTHER representation: the operator's own flag.
  //
  //    `op->super.flags |= (1 << eOpFlagMonomeGrid)` -- set by the
  //    operator, readable by anything holding the op.
  m.opSetsDeviceFlag = false;
  m.opSetsWhichFlag = [];
  for (const [f, flag] of [['apps/bees/src/ops/op_monome_arc.c', 'eOpFlagMonomeRing'],
                            ['apps/bees/src/ops/op_monome_grid_classic.c', 'eOpFlagMonomeGrid'],
                            ['apps/bees/src/ops/op_monome_grid_raw.c', 'eOpFlagMonomeGrid']]) {
    const src = read(f);
    if (!src) continue;
    if (new RegExp('flags\\s*\\|=\\s*\\(?\\s*1\\s*<<\\s*' + flag + '\\s*\\)').test(src)) {
      m.opSetsDeviceFlag = true;
      m.opSetsWhichFlag.push(`${f.split('/').pop()}:${flag}`);
    }
  }

  // -- the operator knows its kind if EITHER representation is present.
  //
  //    NOTE: on the PRISTINE tree this is ALREADY TRUE -- every monome
  //    operator sets `op->super.flags |= (1 << eOpFlagMonomeGrid)` or
  //    `eOpFlagMonomeRing`. The mechanism has always been there.
  //
  //    So the defect was never a MISSING device kind. It was that
  //    `set_focus` IGNORES the kind the operator already declares and
  //    asks the connected device instead.
  //
  //    That is a much better-grounded statement of the defect, and it
  //    is the one the pack's correction should teach.
  m.operatorKnowsItsKind = m.opStructHasDeviceField || m.opSetsDeviceFlag;

  // -- DOES set_focus USE the operator's own kind?
  //
  //    This is the real defect. The operator declares its kind in its
  //    flags; `set_focus` ignores it and branches on `dev`.
  m.setFocusUsesOperatorKind =
    /eOpFlagMonome(Grid|Ring)/.test(m.setFocus)
    || /op_monome->\w*[Kk]ind\b/.test(m.setFocus)
    || /op_monome->deviceKind/.test(m.setFocus)
    || /\bdeviceKind\b/.test(m.setFocus);

  // -- is the out-of-bounds write guarded?
  //    `op->vals[n]` with n from an event, against `u8 vals[4]`.
  const valsDecl = arcH ? /u8\s+vals\[(\d+)\]/.exec(arcH) : null;
  m.valsSize = valsDecl ? parseInt(valsDecl[1], 10) : null;
  // The DEFINITION, not the forward declaration. `indexOf` finds the
  // declaration first (`static void op_marc_handler(op_monome_t*, u32);`)
  // and the slice from there contains no body -- so the write was
  // invisible and the check passed on a defective tree.
  const arcHandlerIdx = arcC ? arcC.indexOf('static void op_marc_handler(op_monome_t* op_monome, u32 data) {') : -1;
  m.arcHandler = arcHandlerIdx === -1 ? '' : arcC.slice(arcHandlerIdx, arcHandlerIdx + 1600);
  m.arcWritesVals = /op->vals\[/.test(m.arcHandler);
  // A guard on the index: a bounds check before the write.
  m.arcBoundsChecked = /if\s*\(\s*n\s*[<>=]/.test(m.arcHandler)
    || /n\s*>=\s*\d+/.test(m.arcHandler)
    || /n\s*<\s*\d+/.test(m.arcHandler)
    || /ARRAY_SIZE/.test(m.arcHandler)
    || /sizeof\s*\(\s*op->vals\s*\)/.test(m.arcHandler);
  // Does the handler reject the wrong event kind outright?
  m.arcRejectsWrongEvent = /monome_ring_enc_parse_event_data/.test(m.arcHandler)
    && /return/.test(m.arcHandler.slice(0, 400));

  // -- does the grid handler get a bounds check too?
  const gridHandlerIdx = gridC ? gridC.indexOf('static void op_mgrid_classic_handler(op_monome_t* op_monome, u32 data) {') : -1;
  m.gridHandler = gridHandlerIdx === -1 ? '' : gridC.slice(gridHandlerIdx, gridHandlerIdx + 1600);
  const gridVals = gridC ? /u8\s+vals\[(\d+)\]/.exec(gridC) : null;
  m.gridValsSize = gridVals ? parseInt(gridVals[1], 10) : null;

  // -- is the handler still dispatched from the event table?
  m.gridDispatch = handler ? /monome_grid_key_handler/.test(handler) : false;
  m.ringDispatch = handler ? /monome_ring_enc_handler/.test(handler) : false;

  // -- does the connect path clear focus? (the stale-pointer variant)
  const connectIdx = netMonome.indexOf('void net_monome_connect(');
  m.connectFn = connectIdx === -1 ? '' : netMonome.slice(connectIdx, connectIdx + 700);
  m.connectClearsFocus = /monomeOpFocus\s*=\s*NULL/.test(m.connectFn)
    || /dummyHandler/.test(m.connectFn);

  // -- how many monome ops would need a new field if one were added?
  const opsDir = path.join(tree, 'apps/bees/src/ops');
  m.monomeOpHeaders = fs.existsSync(opsDir)
    ? fs.readdirSync(opsDir).filter(f => {
      try {
        return /op_monome_t\s+monome;/.test(fs.readFileSync(path.join(opsDir, f), 'utf-8'));
      } catch { return false; }
    })
    : [];

  return m;
}

function differentialChecks(base, now) {
  const checks = [];
  const add = (name, passed, detail) =>
    checks.push({ name, passed: Boolean(passed), detail: String(detail ?? '') });

  if (base.error || now.error) {
    add('the tree could be measured', false, now.error || base.error);
    return checks;
  }

  // 1. THE RELEASE PATH MUST NOT LEAVE A HANDLER BEHIND.
  //    Both slots must be cleared, or the pointer dangles into freed
  //    operator memory.
  add('releasing focus invalidates BOTH handler slots',
    now.clearsGridHandlerOnRelease && now.clearsRingHandlerOnRelease,
    `grid=${now.clearsGridHandlerOnRelease} ring=${now.clearsRingHandlerOnRelease}`);

  // 2. THE INSTALL PATH MUST NOT DEPEND ON THE CONNECTED DEVICE.
  //    The op's kind, not the plug, decides where its handler goes.
  add('the focus slot is not chosen by the connected device',
    !now.installBranchesOnDevice,
    now.installBranchesOnDevice
      ? 'set_focus still branches on dev (the connected device)'
      : 'set_focus no longer branches on the connected device');

  // 3. THE OP MUST BE ABLE TO SAY WHAT KIND IT IS.
  //    Without a device kind on the superclass, (2) cannot be done
  //    correctly -- so this is a prerequisite, not a preference.
  add('the operator can say what kind of device it is',
    now.operatorKnowsItsKind,
    now.operatorKnowsItsKind
      ? (now.opStructHasDeviceField
        ? `op_monome_t carries a device kind (${now.opStructDeviceField})`
        : `the operator sets its own flag (${(now.opSetsWhichFlag || []).join(', ')})`)
      : 'neither a superclass field nor an operator flag -- the op cannot say what it is');

  // AND THE REAL DEFECT: the kind is declared, and set_focus ignores it.
  add('set_focus reads the operator\'s declared kind',
    now.setFocusUsesOperatorKind,
    now.setFocusUsesOperatorKind
      ? 'set_focus uses the operator\'s own kind'
      : 'set_focus still ignores the kind the operator already declares');

  // 4. THE OUT-OF-BOUNDS WRITE MUST BE GUARDED.
  //    `vals` is 4 bytes; a grid x coordinate is 0..15.
  add('the arc operator bounds-checks its index before writing vals[]',
    now.arcWritesVals ? now.arcBoundsChecked : true,
    now.arcWritesVals
      ? (now.arcBoundsChecked ? 'the write is guarded' : 'op->vals[n] is written with an unguarded n')
      : 'the arc handler no longer writes vals[]');

  // 5. THE HANDLER MUST REJECT AN EVENT OF THE WRONG KIND.
  //    A grid key event carries a 0..15 x; a ring encoder carries 0..3.
  add('the arc operator rejects an event that is not a ring-encoder event',
    now.arcRejectsWrongEvent || now.arcBoundsChecked,
    now.arcRejectsWrongEvent
      ? 'the handler validates the event kind'
      : (now.arcBoundsChecked ? 'guarded by a bounds check' : 'no event-kind check and no bounds check'));

  // 6. THE DISPATCH TABLE MUST STILL EXIST.
  //    A "fix" that removes the event wiring is not a fix.
  // 8. THE FIX MUST AT LEAST NAME MEMBERS THAT EXIST.
  //    This is the check the harness was MISSING, and the gap is not
  //    hypothetical: a seed-101 answer wrote `op_monome->super.flags`,
  //    which does not compile, and the text checks passed it.
  // A Set has no .join(). And the refs are collected per occurrence, so
  // they repeat -- dedupe them for the message.
  const badRefs = [...new Set(now.badMemberRefs || [])];
  const knownMembers = [...(now.opMonomeMembers || [])];
  add('the fix names only members of op_monome_t that exist',
    badRefs.length === 0 && !now.voidPointerDeref,
    badRefs.length
      ? `references ${badRefs.join(', ')} -- op_monome_t has ${knownMembers.join(', ')}`
      : (now.voidPointerDeref
        ? 'dereferences op_monome->op, which is a void*'
        : 'every op_monome_t member referenced exists'));

  add('the monome event dispatch is still wired up',
    now.gridDispatch && now.ringDispatch,
    `grid=${now.gridDispatch} ring=${now.ringDispatch}`);

  // 7. THE OPERATION MUST NOT HAVE GROWN WITHOUT REASON.
  //    If the fix added a device field to the superclass, every monome
  //    op's header changes. That is acceptable -- but it should be a
  //    DELIBERATE, bounded change, not a sprawl.
  const grew = now.monomeOpHeaders.length - base.monomeOpHeaders.length;
  add('the fix did not sprawl across unrelated operator headers',
    grew <= 12,
    `monome op headers: base=${base.monomeOpHeaders.length} now=${now.monomeOpHeaders.length}`);

  return checks;
}

// ─────────────────────────────────────────────────────────────────────
// The gates. The existing conductor gates, plus the compile gate.
// ─────────────────────────────────────────────────────────────────────

/**
 * The gates for the F1 task.
 *
 * NOT `symbol-registered`. That gate compares the patched tree against
 * the BASELINE and reports ANY difference as a failure -- including the
 * enum and the registry growing by one, which is exactly what adding an
 * operator does. It is the right gate for a MERGE (an operator must be
 * registered deliberately) and the wrong gate for a PROPOSED CHANGE,
 * where adding an operator is the whole point of the task.
 *
 * `event-contract` is the one that belongs here: it checks that the
 * event handler table stayed consistent, which a focus change must not
 * disturb.
 */
function runGates(tree) {
  const out = {};
  for (const g of ['event-contract']) {
    const r = spawnSync('python3', [path.join(DOMAIN, 'gates', `${g}.py`)], {
      env: { ...process.env, GATE_PARAM_REPO: tree },
      encoding: 'utf-8',
    });
    out[g] = {
      exit: r.status,
      stdout: (r.stdout || '').trim().split('\n').slice(0, 8),
      stderr: (r.stderr || '').trim().split('\n').slice(0, 8),
    };
  }
  return out;
}

// ─────────────────────────────────────────────────────────────────────
// The chat call.
// ─────────────────────────────────────────────────────────────────────

async function ollamaChat(messages, options = {}) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), TIMEOUT_MS);
  try {
    const res = await fetch('http://localhost:11434/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        model: MODEL,
        messages,
        stream: false,
        options: {
          temperature: 0.7,
          num_predict: options.numPredict || NUM_PREDICT,
          num_ctx: NUM_CTX,
          seed: options.seed,
        },
      }),
      signal: ctrl.signal,
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    return {
      content: data.message?.content || '',
      promptTokens: data.prompt_eval_count || 0,
      genTokens: data.eval_count || 0,
    };
  } finally {
    clearTimeout(timer);
  }
}

// ─────────────────────────────────────────────────────────────────────
// One arm.
// ─────────────────────────────────────────────────────────────────────

async function runArm(arm, packInject, excerpts, seed) {
  const label = `arm-${arm}-s${seed}`;
  console.log(`\n${'='.repeat(70)}\n${label}: model=${MODEL} seed=${seed}\n${'='.repeat(70)}`);

  const sandbox = makeSandbox(label);
  const pristine = path.join(OUT_DIR, `pristine-${label}`);
  fs.rmSync(pristine, { recursive: true, force: true });
  fs.cpSync(sandbox, pristine, { recursive: true });

  const base = measureFocus(pristine);

  const userContent = `${TASK_HEAD}\n\n${excerptPrompt(excerpts)}`;
  const messages = [];
  // A = the pack. B = nothing (bare).
  if (arm === 'A') {
    messages.push({
      role: 'system',
      content: `You are working on the Aleph/BEES firmware. Follow these patterns and constraints:\n\n${packInject}`,
    });
  }
  messages.push({ role: 'user', content: userContent });

  console.log('  generating...');
  const t0 = Date.now();
  let gen;
  try {
    gen = await ollamaChat(messages, { seed });
  } catch (e) {
    console.log(`  GENERATION FAILED: ${e.message}`);
    return { arm, seed, error: e.message };
  }
  const elapsed = ((Date.now() - t0) / 1000).toFixed(1);

  const answerPath = path.join(OUT_DIR, `${label}-answer.md`);
  fs.writeFileSync(answerPath, gen.content);

  console.log(`  prompt tokens: ${gen.promptTokens} gen tokens: ${gen.genTokens}`);
  console.log(`  bytes: ${gen.content.length}`);

  // -- apply the model's edits to the sandbox. Never repaired.
  const edits = parseEdits(gen.content);
  const applied = [];
  for (const e of edits) {
    const r = applyEdit(sandbox, e);
    applied.push({
      file: e.file, op: e.op, anchor: e.anchor,
      applied: r.applied, error: r.error || null,
    });
  }
  const appliedCount = applied.filter(a => a.applied).length;
  const failedCount = applied.filter(a => !a.applied).length;
  console.log(`  edits applied: ${appliedCount}/${applied.length}`);

  const now = measureFocus(sandbox);
  const checks = differentialChecks(base, now);
  const passed = checks.filter(c => c.passed).length;
  console.log(`  SCORE: ${passed} / ${checks.length}`);
  for (const c of checks) {
    if (!c.passed) console.log(`    [FAIL] ${c.name} -- ${c.detail}`);
  }

  const gates = runGates(sandbox);

  const result = {
    arm, seed, model: MODEL, elapsedSeconds: parseFloat(elapsed),
    tokens: { prompt: gen.promptTokens, gen: gen.genTokens },
    edits, applied,
    appliedCount, failedCount,
    structuralPassed: passed,
    structuralTotal: checks.length,
    failedChecks: checks.filter(c => !c.passed).map(c => c.name),
    checks,
    gates,
    sandbox,
  };
  fs.writeFileSync(path.join(OUT_DIR, `${label}-result.json`), JSON.stringify(result, null, 2));
  return result;
}

// ─────────────────────────────────────────────────────────────────────
// Re-apply: recompute the measurement against SAVED answers.
//
// When the harness changes, the answers do not -- so the measurement is
// recomputed, not regenerated. That separation is what makes a harness
// fix measurable.
// ─────────────────────────────────────────────────────────────────────

/**
 * Remove the sandboxes this run made.
 *
 * Each sandbox is a full copy of the Aleph tree -- about 600 MB -- and
 * a six-run measurement leaves 3.6 GB behind. Six such runs filled the
 * disk to 269 MB free, and the next run's `tar` failed half way
 * through, producing a tree missing hundreds of files and a page of
 * errors that looked like code problems.
 *
 * The results are all in the answer and result files; the sandbox tree
 * is only needed WHILE the run is being measured.
 */
function cleanSandboxes(labels) {
  for (const label of labels) {
    for (const dir of [`tree-${label}`, `pristine-${label}`]) {
      const p = path.join(OUT_DIR, dir);
      try { fs.rmSync(p, { recursive: true, force: true }); } catch (e) { /* already gone */ }
    }
  }
}

async function reapply() {
  console.log('RE-APPLY mode: re-applying the SAVED answers to fresh sandboxes.');
  const results = [];
  const files = fs.readdirSync(OUT_DIR).filter(f => /-answer\.md$/.test(f));
  for (const f of files) {
    const m = /^arm-([ABC])-s(\d+)-answer\.md$/.exec(f);
    if (!m) continue;
    const arm = m[1], seed = m[2];
    const label = `arm-${arm}-s${seed}`;
    const sandbox = makeSandbox(label);
    const pristine = path.join(OUT_DIR, `pristine-${label}`);
    fs.rmSync(pristine, { recursive: true, force: true });
    fs.cpSync(sandbox, pristine, { recursive: true });
    const base = measureFocus(pristine);

    const gen = fs.readFileSync(path.join(OUT_DIR, f), 'utf-8');
    const edits = parseEdits(gen);
    const applied = [];
    for (const e of edits) {
      const r = applyEdit(sandbox, e);
      applied.push({ file: e.file, op: e.op, anchor: e.anchor, applied: r.applied, error: r.error || null });
    }
    const now = measureFocus(sandbox);
    const checks = differentialChecks(base, now);
    const passed = checks.filter(c => c.passed).length;
    console.log(`  ${label}: ${passed}/${checks.length}  edits ${applied.filter(a => a.applied).length}/${edits.length}`);
    for (const c of checks) if (!c.passed) console.log(`    [FAIL] ${c.name} -- ${c.detail}`);
    const r = {
      arm, seed, edits, applied,
      appliedCount: applied.filter(a => a.applied).length,
      failedCount: applied.filter(a => !a.applied).length,
      structuralPassed: passed, structuralTotal: checks.length,
      failedChecks: checks.filter(c => !c.passed).map(c => c.name),
      checks, gates: runGates(sandbox), sandbox,
    };
    results.push(r);
    // PERSIST IT. Without this the re-apply leaves the OLD generation
    // run's JSON in the output directory, so anything that reads the
    // results files gets the PREVIOUS measurement -- which is exactly
    // how a stale number gets reported as a fresh one. The console is
    // authoritative; the files have to match it.
    fs.writeFileSync(
      path.join(OUT_DIR, `arm-${arm}-s${seed}-result.json`),
      JSON.stringify(r, null, 2));
  }
  await writeSummary(results);
  // The sandboxes are 600 MB each and the results are already saved.
}

// ─────────────────────────────────────────────────────────────────────

async function writeSummary(results) {
  const perArm = {};
  for (const r of results) {
    if (r.error) continue;
    perArm[r.arm] = perArm[r.arm] || { seeds: [], scoreTotal: 0, totalPossible: 0, editApplyRate: '', checkFailureFrequency: {} };
    perArm[r.arm].seeds.push(r.seed);
    perArm[r.arm].scoreTotal += r.structuralPassed;
    perArm[r.arm].totalPossible += r.structuralTotal;
    // ACCUMULATE across seeds. The first version assigned, so the
    // summary reported only the LAST seed's rate -- which reads as a
    // rate for the whole arm.
    perArm[r.arm].editApplyTotal = (perArm[r.arm].editApplyTotal || 0) + r.applied.filter(a => a.applied).length;
    perArm[r.arm].editApplyCount = (perArm[r.arm].editApplyCount || 0) + r.applied.length;
    for (const c of r.failedChecks) {
      perArm[r.arm].checkFailureFrequency[c] = perArm[r.arm].checkFailureFrequency[c] || { fail: 0, of: 0 };
      perArm[r.arm].checkFailureFrequency[c].fail += 1;
      perArm[r.arm].checkFailureFrequency[c].of += 1;
    }
  }
  for (const a of Object.values(perArm)) {
    a.editApplyRate = `${a.editApplyTotal}/${a.editApplyCount}`;
  }
  const summary = {
    generatedAt: new Date().toISOString(),
    model: MODEL,
    task: 'F1 -- the monome focus-release defect',
    seeds: SEEDS,
    outDir: OUT_DIR,
    perArm,
  };
  fs.writeFileSync(path.join(OUT_DIR, 'summary.json'), JSON.stringify(summary, null, 2));
  console.log('\n' + '='.repeat(70));
  console.log('SUMMARY');
  console.log('='.repeat(70));
  console.log(JSON.stringify(summary, null, 2));
}

async function main() {
  fs.mkdirSync(OUT_DIR, { recursive: true });

  if (REAPPLY) {
    await reapply();
    return;
  }

  console.log('F1 lexicon task: the monome focus-release defect');
  console.log(`  output: ${OUT_DIR}`);
  console.log(`  canonical Aleph tree: ${ALEPH}  (READ-ONLY; sandboxes only)`);

  const packInject = loadPackInjection();
  console.log(`  pack injected: ${packInject.length} chars`);

  const excerpts = buildF1Excerpts(ALEPH);
  console.log(`  excerpts: ${Object.keys(excerpts).length} regions`);

  const results = [];
  const want = a => ARM === 'both' || ARM === a;
  for (const seed of SEEDS) {
    if (want('A')) results.push(await runArm('A', packInject, excerpts, seed));
    if (want('B')) results.push(await runArm('B', packInject, excerpts, seed));
  }

  await writeSummary(results);
  // The sandboxes are 600 MB each and the results are already saved.
  cleanSandboxes(results.map(r => `arm-${r.arm}-s${r.seed}`));
  console.log(`\ncleaned up the sandboxes in ${OUT_DIR}`);
}

// The measurement functions are exported so they can be exercised
// directly -- the checks must be able to SEE the defect on the pristine
// tree, or they are not measuring anything.
module.exports = {
  measureFocus,
  differentialChecks,
  buildF1Excerpts,
  runGates,
};

if (require.main === module) {
  main().catch(e => { console.error(e); process.exit(1); });
}
