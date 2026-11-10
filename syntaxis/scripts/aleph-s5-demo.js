#!/usr/bin/env node
/**
 * S5 end-to-end demonstration: a LOCAL MODEL adds a BEES operator, and the
 * result is judged by deterministic checks against the patched tree.
 *
 * WHAT THIS IS
 * ------------
 * The `add_operator` conductor action and the aleph conductor domain's gates
 * exist (that was the S5 implementation). What had NOT been demonstrated is
 * the thing the stage actually names: "demonstrate a local model adding a
 * BEES operator correctly."
 *
 * The output of this harness is the REAL FAILURE DATA that S6 (the
 * confidence-scoring extensions) needs to calibrate against.
 *
 * ── The measurement, and how it was made honest ───────────────────────────
 *
 * The first version of this harness asked the model for edits as prose, then
 * made a SECOND model call to convert that prose into a unified diff. That
 * measurement was CONFOUNDED: the diff call returned NO-CHANGES on an
 * answer that was substantively correct, so the model was scored for a
 * failure that belonged to the harness.
 *
 * The second version asked the model for edits in a structured form and
 * applied them with a deterministic applier. That fixed the confound but
 * exposed a deeper one: the model was asked to produce EXACT ANCHOR
 * STRINGS from files it cannot read. A model that cannot see
 * `op_derived.h` cannot know that its `#include "ops/op_math.h"` anchor
 * does not exist. So the harness was measuring its own anchor-matching
 * strictness.
 *
 * This version fixes that at the root: BOTH ARMS ARE GIVEN THE FILE
 * EXCERPTS. The model can now ground its anchors, and a failure to find
 * one is a real failure rather than an artifact.
 *
 * The harness still never repairs the model's work. What the model writes
 * lands in the tree verbatim.
 *
 * ── Why the scoring is DIFFERENTIAL ───────────────────────────────────────
 *
 * The pristine Aleph tree already contains real quirks (the `userOpTypes`
 * array has 65 initializers for 62 slots; the `op_derived.h` include list
 * is NOT strictly alphabetical). A check that asserts absolute correctness
 * would score the model for the tree's pre-existing state -- exactly the
 * mistake the aleph conductor domain's baseline design exists to prevent.
 *
 * So every check here compares the PATCHED tree against the PRISTINE tree.
 * A check fails when the model's edit introduced a NEW deviation, not when
 * the tree was already deviant.
 *
 * ── The arms ──────────────────────────────────────────────────────────────
 *
 *   ARM A (with pack): the aleph-bees pack injected as a system message,
 *     PLUS the conductor domain's operator recipe (the five edit points).
 *   ARM B (bare): the same task, the same file excerpts, the same output
 *     protocol -- and NO knowledge.
 *
 * ── Usage ─────────────────────────────────────────────────────────────────
 *
 *   node aleph-s5-demo.js [--arm A|B|both] [--model MODEL] [--seed N]
 *                          [--out DIR] [--timeout SECONDS] [--num-ctx N]
 *                          [--num-predict N]
 */

'use strict';

const fs = require('fs');
const path = require('path');
const os = require('os');
const { execFileSync, spawnSync } = require('child_process');

const SYNTAXIS = '/Users/brettgershon/.openclaw/workspace/projects/syntaxis';
const ALEPH = '/Users/brettgershon/aleph';
const DOMAIN = path.join(SYNTAXIS, 'conductor/domains/aleph');
const OLLAMA = 'http://localhost:11434/api/chat';

function arg(name, dflt) {
  const i = process.argv.indexOf(`--${name}`);
  if (i === -1) return dflt;
  const v = process.argv[i + 1];
  return (v === undefined || v.startsWith('--')) ? true : v;
}

const MODEL = arg('model', 'qwen2.5-coder:32b');
const SEED = parseInt(arg('seed', '42'), 10);
const NUM_CTX = parseInt(arg('num-ctx', '32768'), 10);
const TIMEOUT_MS = parseInt(arg('timeout', '900'), 10) * 1000;
const OUT_DIR = arg('out', path.join(os.tmpdir(), 'aleph-s5-demo'));
const ARM = arg('arm', 'both');
const NUM_PREDICT = parseInt(arg('num-predict', '4000'), 10);
// Multiple seeds per arm. A single generation at temperature 0.7 is NOT a
// measurement: the arms differ by 1-2 points on n=1, which is noise. This
// system learned that the hard way on creative-prose -- a one-violation
// margin on 3 prompts did not survive a re-run.
const SEEDS = String(arg('seeds', SEED)).split(',').map(s => parseInt(s.trim(), 10)).filter(n => !isNaN(n));

// ─────────────────────────────────────────────────────────────────────
// FILE EXCERPTS -- given to BOTH arms.
//
// The model needs to see the code it is editing. In the real workflow it
// would read the files; here the excerpts are in the prompt, so the
// measurement isolates what the PACK adds rather than what file access
// adds.
//
// The excerpts are generated from the pristine tree, so they cannot drift
// from the code being edited.
// ─────────────────────────────────────────────────────────────────────
function buildExcerpts(tree) {
  const read = p => fs.readFileSync(path.join(tree, p), 'utf-8');
  const lines = p => read(p).split('\n');
  const out = {};

  // -- op.h: the ENUM, including the numOpClasses sentinel.
  //    The sentinel also appears in the `#define NUM_USER_OP_TYPES
  //    (numOpClasses - 4)` line, so the enum copy is found by looking for
  //    the one followed by `op_id_t`. Showing the wrong region made the
  //    model write `#define eOpMax` -- it had never seen the enum.
  {
    const ls = lines('apps/bees/src/op.h');
    const enumStart = ls.findIndex(l => /^typedef\s+enum\s*\{/.test(l));
    const enumEnd = ls.findIndex((l, i) => i > enumStart && l.includes('op_id_t'));
    const sentinel = ls.findIndex((l, i) => i > enumStart && i < enumEnd + 2
      && l.includes('numOpClasses'));
    const from = Math.max(0, (sentinel === -1 ? enumStart : sentinel) - 6);
    const to = Math.min(ls.length, (sentinel === -1 ? enumEnd : sentinel) + 4);
    out['apps/bees/src/op.h'] = [
      '// the op_id_t enum (append-only: a scene stores operators by enum value)',
      ...ls.slice(from, to),
    ].join('\n');
  }

  // -- op.c: the userOpTypes array (head AND tail) and the op_registry
  //    array (declaration AND last entry). The tails matter: the model
  //    anchors an append at the END of the array, so it has to SEE the end.
  {
    const ls = lines('apps/bees/src/op.c');
    const ui = ls.findIndex(l => l.includes('userOpTypes[NUM_USER_OP_TYPES]'));
    // find the closing brace of the array
    let uClose = -1;
    for (let i = ui; i < ls.length; i++) {
      if (i > ui && ls[i].trim() === '};') { uClose = i; break; }
    }
    const ri = ls.findIndex(l => l.includes('op_registry[numOpClasses]'));
    let rClose = -1;
    for (let i = ri; i < ls.length; i++) {
      if (i > ri && ls[i].trim() === '};') { rClose = i; break; }
    }
    const uHead = ls.slice(ui, ui + 6);
    const uTail = uClose === -1 ? [] : ls.slice(Math.max(ui + 6, uClose - 6), uClose + 1);
    const rHead = ls.slice(ri, ri + 12);
    const rTail = rClose === -1 ? [] : ls.slice(Math.max(ri + 12, rClose - 9), rClose + 1);
    out['apps/bees/src/op.c'] = [
      '// userOpTypes[] -- holds ENUM IDS, not strings',
      ...uHead,
      '  ... (more entries) ...',
      ...uTail,
      '',
      '// op_registry[] -- indexed by enum value; append at the END',
      ...rHead,
      '  ... (more entries) ...',
      ...rTail,
    ].join('\n');
  }

  // -- op_derived.h: the WHOLE ops/ include list. It fits, and seeing the
  //    whole list is what lets the model place the include.
  {
    const ls = lines('apps/bees/src/op_derived.h');
    out['apps/bees/src/op_derived.h'] = [
      '// the operator header include list (keep it alphabetical)',
      ...ls.filter(l => l.includes('#include "ops/')),
    ].join('\n');
  }

  // -- config.mk: the CSRCS block, showing the WHOLE `ops/` group.
  //
  //    The excerpt used to show the block's head (6 lines) and tail
  //    (4 lines) with the middle elided. The `ops/` group -- 66
  //    entries, and the entire neighbourhood the new source has to be
  //    placed in -- fell entirely inside the elided region.
  //
  //    So the task was NOT SATISFIABLE from the given context: the
  //    model was told to add an entry among 66 lines it had never been
  //    shown. Seed 101 resolved the impossibility by anchoring on
  //    `op_linlin.c` and `op_list4.c` -- the only `op_*` names the
  //    model HAD been shown, in the `op.c` excerpt's tail. It
  //    transplanted one file's neighbours into another file's list.
  //
  //    The fix is to show the region the edit must land in. The
  //    `op_derived.h` excerpt already does this (it shows the whole
  //    include list), which is why the include edit succeeded and the
  //    makefile edit did not.
  {
    const ls = lines('apps/bees/config.mk');
    const ci = ls.findIndex(l => /^\s*CSRCS\s*\+=/.test(l));
    let cend = ci;
    while (cend + 1 < ls.length && ls[cend + 1].trimEnd().endsWith('\\')) cend++;
    const block = ls.slice(ci, cend + 1);
    // The ops entries, and the lines that bracket them.
    const opsIdx = block.map((l, i) => (/\/ops\//.test(l) ? i : -1)).filter(i => i >= 0);
    const first = opsIdx.length ? opsIdx[0] : 0;
    const last = opsIdx.length ? opsIdx[opsIdx.length - 1] : block.length - 1;
    // Keep a little context either side of the group so its boundaries
    // are visible, but elide the far head and tail of the block.
    const from = Math.max(0, first - 2);
    const to = Math.min(block.length, last + 3);
    const head = block.slice(0, from);
    const tail = block.slice(to);
    const excerpt = [
      '// the CSRCS list (makefile continuation: every line ends with a backslash)',
      '// the ops/ group is shown IN FULL -- a new op_*.c entry goes among these,',
      '// in alphabetical order, between its two alphabetical neighbours.',
      ...head,
      ...(head.length ? ['  ... (earlier entries) ...'] : []),
      ...block.slice(from, to),
      ...(tail.length ? ['  ... (later entries) ...'] : []),
      ...tail,
    ];
    out['apps/bees/config.mk'] = excerpt.join('\n');
  }

  return out;
}

function excerptPrompt(excerpts) {
  const parts = Object.entries(excerpts).map(([p, body]) =>
    `### \`${p}\`\n\n\`\`\`c\n${body}\n\`\`\``);
  return `Here are the excerpts of the files you will be editing, from the tree at ${ALEPH}:\n\n${parts.join('\n\n')}`;
}

// ─────────────────────────────────────────────────────────────────────
// The task.
//
// Both arms get the same task, the same excerpts, and the same output
// protocol. ARM A additionally gets the pack and the recipe.
// ─────────────────────────────────────────────────────────────────────
const TASK_HEAD = `I need to add a new operator to the BEES firmware in the Aleph tree at ${ALEPH}.

The operator is called "MAX": it takes two inputs and outputs the larger of the two.
Its enum id should be \`eOpMax\`, and its source files should be \`op_max.h\` and \`op_max.c\`
under \`apps/bees/src/ops/\`.

Write me the complete set of edits needed to add this operator to the tree. For every file you
change, give me the exact edit -- the file path, and the exact code to insert, with enough
surrounding context that I can apply it without guessing where it goes.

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
                  collection the ANCHOR identifies. Give the body only:
                    - a C array of objects: the field lines only, e.g.
                        .name = "MAX",
                        .size = sizeof(op_max_t),
                        .init = &op_max_init,
                        .deinit = NULL
                      with NO braces and NO trailing brace
                    - a C array of plain values: the single value line
                    - an enum: the member line, e.g. eOpMax,
                    - a makefile list: one line, ending with a backslash
                    - a run of includes: the one include line
                  The collection ends where its own end is: for an enum, the
                  member list ends BEFORE the trailing sentinel, so an enum
                  member goes before the sentinel line.

Output ONLY these blocks. No prose before or after.`;

const RECIPE = `
The Aleph operator system is POSITIONAL. \`op_registry[]\` in \`apps/bees/src/op.c\` is indexed
by the \`op_id_t\` enum value, so registry entry N must describe the operator named by enum
value N. Adding an operator therefore means appending to the enum AND appending to the
registry, together. Missing either one leaves the operator unreachable even though the
source still compiles.

The five edit points, in order:

1. \`apps/bees/src/op.h\` -- append the enum id \`eOpMax\` to the \`op_id_t\` enum. The enum is
   APPEND-ONLY: a scene stores operators by enum value, so reordering breaks scene
   compatibility. Insert it BEFORE the \`numOpClasses\` sentinel, which is the operator count.

2. \`apps/bees/src/op.c\` -- append ONE initializer to \`userOpTypes[]\` and ONE descriptor to
   \`op_registry[]\`. \`userOpTypes[]\` is declared \`const op_id_t userOpTypes[NUM_USER_OP_TYPES]\`
   and holds ENUM IDS, not strings. \`NUM_USER_OP_TYPES\` is \`(numOpClasses - 4)\`, so it grows
   with the enum; append exactly one initializer or the array's length no longer matches the
   macro. The registry entry is \`{ .name = "MAX", .size = sizeof(op_max_t), .init = &op_max_init,
   .deinit = NULL }\`.

3. \`apps/bees/src/ops/op_max.h\` and \`apps/bees/src/ops/op_max.c\` -- the implementation. The
   header declares \`typedef struct op_max_struct { op_t super; ... } op_max_t;\` and
   \`void op_max_init(void* mem);\`. \`op_t super\` must be the FIRST field: \`op_init()\` zeroes
   memory up to \`op_registry[opId].size\` and then calls \`init(op)\`, so the base fields must be
   at offset 0. The source must set \`op->super.type = eOpMax;\` -- that assignment is where the
   enum id lives. Set every output index to -1 in init (\`op->outs[i] = -1;\`), or an
   uninitialized global output index corrupts the network.

4. \`apps/bees/src/op_derived.h\` -- \`#include "ops/op_max.h"\`. The include list is alphabetical.

5. \`apps/bees/config.mk\` -- add \`\$(APP_DIR)/src/ops/op_max.c\` to the \`CSRCS\` list. The list is
   a makefile CONTINUATION: every line ends with a backslash. Add your entry as its own line
   with its own trailing backslash. A doubled backslash ends the block early and silently
   drops sources from the build.
`;

// ─────────────────────────────────────────────────────────────────────
function loadPackInjection() {
  const { SyntaxisRuntime } = require(path.join(SYNTAXIS, 'runtime/js/syntaxis-runtime'));
  const rt = new SyntaxisRuntime(path.join(SYNTAXIS, 'packs/aleph-bees')).load();
  return rt.inject();
}

async function ollamaChat(messages, options = {}) {
  const body = JSON.stringify({
    model: MODEL,
    messages,
    stream: false,
    options: {
      temperature: options.temperature ?? 0.7,
      num_ctx: NUM_CTX,
      seed: options.seed ?? SEED,
      ...(options.numPredict ? { num_predict: options.numPredict } : {}),
    },
  });
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), TIMEOUT_MS);
  try {
    const res = await fetch(OLLAMA, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body,
      signal: ctrl.signal,
    });
    if (!res.ok) throw new Error(`ollama HTTP ${res.status}: ${await res.text()}`);
    const j = await res.json();
    return {
      content: j.message?.content || '',
      promptTokens: j.prompt_eval_count || 0,
      genTokens: j.eval_count || 0,
    };
  } finally {
    clearTimeout(timer);
  }
}

/**
 * How much free space does the volume have?
 *
 * Every sandbox is a full copy of the Aleph tree -- about 600 MB. A
 * measurement run makes several of them, and they are NOT cleaned up
 * afterwards. Six runs filled the disk to 269 MB free, and the next run's
 * `tar` failed with "No space left on device" half way through --
 * which produced a tree missing hundreds of files and a page of
 * confusing errors that looked like a code problem.
 *
 * So the harness checks first, and refuses rather than producing a
 * broken tree.
 */
function freeSpaceMb(dir) {
  try {
    const st = fs.statfsSync(dir);
    return Math.floor((st.bavail * st.bsize) / (1024 * 1024));
  } catch (e) {
    return Infinity; // cannot tell -- do not block
  }
}

/** The space one sandbox needs, with room to spare. */
const SANDBOX_MB = 1200;

function makeSandbox(tag) {
  const dest = path.join(OUT_DIR, `tree-${tag}`);
  // Refuse rather than produce a half-extracted tree.
  const free = freeSpaceMb(OUT_DIR);
  if (free < SANDBOX_MB) {
    throw new Error(
      `only ${free} MB free where the sandbox goes, and a sandbox needs `
      + `about ${SANDBOX_MB} MB. Clean up the old sandboxes in ${OUT_DIR} `
      + `before running -- a half-extracted tree produces errors that look `
      + `like code problems but are not.`);
  }
  fs.rmSync(dest, { recursive: true, force: true });
  fs.mkdirSync(dest, { recursive: true });
  const tar = spawnSync('tar', ['-x', '-C', dest], {
    input: execFileSync('git', ['-C', ALEPH, 'archive', 'HEAD'], { maxBuffer: 1 << 28 }),
    maxBuffer: 1 << 28,
  });
  if (tar.status !== 0) throw new Error(`tar failed: ${tar.stderr}`);
  const sub = path.join(ALEPH, 'libavr32');
  if (fs.existsSync(sub)) {
    execFileSync('cp', ['-R', `${sub}/.`, path.join(dest, 'libavr32')]);
  }
  return dest;
}

// ─────────────────────────────────────────────────────────────────────
// PARSING
// ─────────────────────────────────────────────────────────────────────
/**
 * Parse the model's structured edits.
 *
 * The parser splits on the `--- FILE:` headers and then reads each block's
 * fields SEPARATELY, rather than with one big regex. The big regex looked
 * like it worked and did not: its ANCHOR group was `(.*?)`, which cannot
 * span a newline, so a model that quoted its anchor as a MULTI-LINE block
 * (the last registry entry, five lines) had the anchor truncated and the
 * edit silently DROPPED. A dropped edit makes the model look worse than
 * it is, and it looks worse for a reason that has nothing to do with the
 * model.
 */
function parseEdits(text) {
  const edits = [];
  const chunks = text.split(/^--- FILE:/m).slice(1);

  for (const chunk of chunks) {
    const lines = chunk.split('\n');
    const file = (lines[0] || '').trim();
    if (!file) continue;

    const rest = chunk.slice(chunk.indexOf('\n') + 1);

    // -- OP
    const opMatch = rest.match(/^--- OP:\s*(.+?)\s*$/m);
    const op = opMatch ? opMatch[1].trim().toLowerCase() : '';

    // -- ANCHOR: everything between the ANCHOR line and the CODE line.
    //    It may span several lines.
    let anchor = '';
    const anchorIdx = rest.search(/^--- ANCHOR:/m);
    if (anchorIdx !== -1) {
      const after = rest.slice(anchorIdx);
      const codeIdx = after.search(/^--- CODE:/m);
      const anchorText = codeIdx === -1 ? after : after.slice(0, codeIdx);
      anchor = anchorText.replace(/^--- ANCHOR:\s*/, '').trim();
    }

    // -- CODE: everything after the CODE line, up to the next FILE header
    //    (which the split already removed) or the end of the answer.
    let code = '';
    const codeIdx = rest.search(/^--- CODE:/m);
    if (codeIdx !== -1) {
      code = rest.slice(codeIdx).replace(/^--- CODE:\s*\n?/, '');
      // Strip a trailing fence if the model wrapped the code in one.
      code = code.replace(/\n?```(?:c|h|mk)?\s*$/, '');
      code = code.replace(/\n$/, '');
    }

    edits.push({ file, op, anchor, code });
  }
  return edits;
}

// ─────────────────────────────────────────────────────────────────────
// APPLYING -- deterministic, verbatim
// ─────────────────────────────────────────────────────────────────────
/**
 * Find the line an anchor refers to.
 *
 * The anchor may be:
 *   - a single line's text                  -> match it directly
 *   - a MULTI-LINE block                    -> find the line the block
 *     starts on, so an append lands at the block's end
 *   - a distinctive substring of a line     -> the words fallback
 *
 * The multi-line case matters: the model quoted the last registry entry
 * as a five-line block, and a single-line search cannot find it. The
 * fallback then matched a DIFFERENT line, so the edit landed in the
 * wrong place -- and the model was scored for a defect the harness
 * introduced.
 */
/**
 * Anchors that name no particular collection.
 */
const GENERIC_ANCHORS = new Set(['};', '}', '};', '});']);

/**
 * Every line index an anchor matches.
 *
 * 1 means the anchor identifies a UNIQUE location -- which is what the
 * edit format asks for. More than 1 means the anchor is ambiguous, and
 * the applier has to choose.
 */
function allAnchorMatches(lines, anchor) {
  const out = [];
  if (!anchor) return out;
  const a = anchor.trim();
  if (!a) return out;
  if (GENERIC_ANCHORS.has(a)) return out; // resolved by content, not by text
  if (a.includes('\n')) {
    const anchorLines = a.split('\n').map(l => l.trim()).filter(l => l.length);
    if (anchorLines.length) {
      for (let i = 0; i < lines.length; i++) {
        if (lines[i].trim() !== anchorLines[0]) continue;
        let ok = true;
        for (let k = 1; k < anchorLines.length; k++) {
          if ((lines[i + k] || '').trim() !== anchorLines[k]) { ok = false; break; }
        }
        if (ok) out.push(i);
      }
      return out;
    }
  }
  for (let i = 0; i < lines.length; i++) if (lines[i].includes(a)) out.push(i);
  return out;
}

function countAnchorMatches(lines, anchor) {
  return allAnchorMatches(lines, anchor).length;
}

/**
 * Resolve an AMBIGUOUS anchor by the edit's OWN CONTENT.
 *
 * When an anchor matches several lines, the applier has to choose.
 * Choosing the FIRST is a guess, and the F1 corpus shows what a guess
 * costs: two answers wrote a CORRECT fix -- clear both handler slots,
 * unconditionally -- and anchored it on `} else {`, which appears FOUR
 * times in `net_monome_set_focus()`. The first match is in the INSTALL
 * branch, so the fix landed in the wrong place and the model was scored
 * for a defect THE APPLIER introduced.
 *
 * The resolution: score each candidate by how much of the edit's own
 * content appears NEAR it, and take the best. An edit that says
 * `dummyHandler` belongs beside the other `dummyHandler` lines. This is
 * the same principle the generic-anchor path already uses -- resolve by
 * the code, not by position.
 */
function resolveAmbiguousAnchor(lines, anchor, code, fallback) {
  const candidates = allAnchorMatches(lines, anchor);
  if (candidates.length <= 1) return fallback;
  const tokens = (code || '').split(/\W+/).filter(w => w.length >= 4);
  if (!tokens.length) return fallback;
  let best = fallback, bestScore = -1;
  for (const c of candidates) {
    const from = Math.max(0, c - 6);
    const to = Math.min(lines.length, c + 7);
    const window = lines.slice(from, to).join('\n');
    let score = 0;
    for (const t of tokens) if (window.includes(t)) score++;
    if (score > bestScore) { bestScore = score; best = c; }
  }
  return best;
}

function findAnchorLine(lines, anchor) {
  if (!anchor) return -1;
  const a = anchor.trim();

  // A GENERIC anchor like `};` names no particular closing brace, and the
  // first one in the file is almost never the one the model meant. The
  // corpus caught this: arm C-s101 anchored its op.c registry edit on
  // `};`, and the edit landed inside userOpTypes[] instead of the
  // registry -- so the tree came out misaligned and the model was scored
  // for a defect the APPLIER introduced.
  //
  // So a generic anchor is resolved against the CONTENT of the code the
  // model is adding: the collection the edit belongs to is the one whose
  // declaration matches a marker from the code. If the code is an object
  // descriptor (`.name = "..."`), it belongs to the registry array; if it
  // is a bare enum id, it belongs to an enum.
  if (GENERIC_ANCHORS.has(a)) {
    return -1; // resolved by the caller using the code's own markers
  }

  // -- multi-line anchor: find the line where the block starts.
  if (a.includes('\n')) {
    const anchorLines = a.split('\n').map(l => l.trim()).filter(l => l.length);
    if (anchorLines.length) {
      for (let i = 0; i < lines.length; i++) {
        if (lines[i].trim() === anchorLines[0]) {
          // Verify the rest of the block matches, so a partial match
          // does not send the edit to the wrong place.
          let ok = true;
          for (let k = 1; k < anchorLines.length; k++) {
            if ((lines[i + k] || '').trim() !== anchorLines[k]) { ok = false; break; }
          }
          if (ok) return i;
        }
      }
      // Fall through to the single-line strategies.
    }
  }

  // -- exact single-line match.
  //
  //    AN AMBIGUOUS ANCHOR IS A DEFECT IN THE EDIT, not a detail to
  //    resolve silently.
  //
  //    When the anchor matches more than one line, taking the first is
  //    a guess. The F1 corpus caught what that costs: two answers wrote
  //    a CORRECT fix -- clear both handler slots, unconditionally -- and
  //    anchored it on `} else {`, which appears FOUR times in
  //    `net_monome_set_focus()`. The applier took the first, which is in
  //    the INSTALL branch, so the fix landed in the wrong place and the
  //    model was scored for a defect THE APPLIER introduced.
  //
  //    `findAnchorLine` still returns the first match -- the edit has to
  //    land somewhere -- but the ambiguity is RECORDED, so the
  //    measurement can tell "the model put the fix in the wrong place"
  //    from "the model specified the fix ambiguously". Those are
  //    different failures and they teach different things.
  for (let i = 0; i < lines.length; i++) if (lines[i].includes(a)) return i;

  // -- distinctive-words fallback.
  const words = a.split(/\s+/).filter(w => w.length >= 4);
  if (words.length) {
    for (let i = 0; i < lines.length; i++) {
      if (words.every(w => lines[i].includes(w))) return i;
    }
  }
  return -1;
}

function makefileBlockEnd(lines, start) {
  let i = start;
  while (i < lines.length && lines[i].trimEnd().endsWith('\\')) i++;
  return i;
}

function braceBlockEnd(lines, start) {
  let depth = 0;
  for (let i = start; i < lines.length; i++) {
    for (const ch of lines[i]) {
      if (ch === '{') depth++;
      else if (ch === '}') { depth--; if (depth === 0) return i; }
    }
  }
  return -1;
}

/**
 * Find the end of a run of lines that all have the same "shape".
 */
function runEnd(lines, start, shape) {
  let i = start;
  while (i + 1 < lines.length && shape(lines[i + 1]) === shape(lines[start])) i++;
  return i;
}

/**
 * Apply one model edit to the tree.
 *
 * The model decides WHAT to change, WHERE, and the CODE. This decides only
 * where the pieces land, and it does the SYNTAX that a human would do by
 * hand -- writing the braces that turn a body into an array entry, keeping
 * the makefile's backslash continuation intact.
 *
 * It never changes the model's CODE. If the model writes the wrong enum id,
 * the wrong struct type, or the wrong function name, that lands in the tree
 * verbatim and the checks fail it.
 */
function applyEdit(tree, edit) {
  const abs = path.join(tree, edit.file);
  const result = {
    file: edit.file, op: edit.op, anchor: edit.anchor,
    applied: false, error: null,
    anchorMatches: 0, ambiguousAnchor: false,
  };

  if (edit.op === 'create') {
    fs.mkdirSync(path.dirname(abs), { recursive: true });
    fs.writeFileSync(abs, edit.code + '\n');
    result.applied = true;
    return result;
  }
  if (!fs.existsSync(abs)) {
    result.error = `target file does not exist: ${edit.file}`;
    return result;
  }
  const lines = fs.readFileSync(abs, 'utf-8').split('\n');
  // How many lines does the anchor match? More than one means the
  // applier is guessing where the edit goes.
  const anchorMatches = countAnchorMatches(lines, edit.anchor);
  const ambiguous = anchorMatches > 1;

  let idx = findAnchorLine(lines, edit.anchor);
  // An ambiguous anchor is resolved by the edit's own CONTENT, not by
  // taking the first match.
  //
  // The F1 corpus shows what a guess costs: two answers wrote a CORRECT
  // fix -- clear both handler slots, unconditionally -- and anchored it
  // on `} else {`, which appears FOUR times in `net_monome_set_focus()`.
  // The first match is in the INSTALL branch, so the fix landed in the
  // wrong place and the model was scored for a defect THE APPLIER
  // introduced.
  if (ambiguous && idx !== -1) {
    idx = resolveAmbiguousAnchor(lines, edit.anchor, edit.code, idx);
  }

  // A generic anchor (`};`) resolves to the FIRST closing brace, which is
  // usually the wrong collection -- and `findAnchorLine` refuses it
  // outright, so the disambiguation has to happen BEFORE the not-found
  // error, or the edit is recorded as unapplied when the model did
  // propose it.
  if (GENERIC_ANCHORS.has(edit.anchor.trim())) {
    const wantsDescriptor = /\.name\s*=/.test(edit.code);
    const wantsEnumId = /(^|\n)\s*eOp[A-Za-z0-9_]*\s*,?\s*(\n|$)/.test(edit.code);
    const marker = wantsDescriptor
      ? /op_registry\s*\[/
      : wantsEnumId ? /typedef\s+enum/ : null;
    if (marker) {
      const found = lines.findIndex(l => marker.test(l));
      if (found !== -1) {
        // Anchor at the DECLARATION of the right collection, then find
        // its closing brace.
        const close = findArrayClose(lines, found);
        if (close !== -1) {
          // `insert_before` a generic `};` means "before the collection
          // ends" -- which is the same place `append_to_block` would put
          // it, for a collection of one-line entries.
          idx = close - 1;
          if (edit.op === 'insert_before') {
            // The model wants the entry INSIDE the collection, before its
            // closing brace. That is `append_to_block` semantics.
            edit = { ...edit, op: 'append_to_block' };
          }
        }
      }
    }
  }

  if (idx === -1) {
    result.error = `anchor not found in ${edit.file}: ${JSON.stringify(edit.anchor)}`;
    return result;
  }

  const codeLines = edit.code.split('\n');
  let insertAt;
  let insertion = codeLines;

  switch (edit.op) {
    case 'insert_before':
    case 'insert_after': {
      // A makefile CONTINUATION anchored on its opening line (`CSRCS += \`)
      // is not an insertion point -- it is the model saying "add my entry to
      // this list". Inserting there puts the entry at the TOP of the list,
      // outside the alphabetical order, and the entry is then not part of
      // the block the makefile reads.
      //
      // The corpus caught this: the model wrote a correct
      // `$(APP_DIR)/src/ops/op_max.c \` entry and it landed above the
      // list, so the compiled source set did not grow.
      const isMakefileOpen = /\$\(|CSRCS\s*\+?=|ASSRCS\s*\+?=|\.c\s*\\/.test(edit.anchor)
        && /\\\s*$/.test(edit.anchor.trim());
      if (isMakefileOpen) {
        const end = makefileBlockEnd(lines, idx);
        insertAt = Math.max(idx + 1, end - 1);
        break;
      }
      insertAt = edit.op === 'insert_before' ? idx : idx + 1;
      break;
    }
    case 'append_to_block': {
      const anchor = edit.anchor;

      // ---- a makefile continuation list ----
      // Every line ends with a backslash except the last. A new entry
      // carries its own trailing backslash, so it goes BEFORE the final
      // entry -- otherwise that entry would need a backslash it does not
      // have, and make would read the next line as a separate rule.
      if (/\$\(APP_DIR\)|CSRCS|ASSRCS|\.c\s*\\/.test(anchor)) {
        const end = makefileBlockEnd(lines, idx);
        insertAt = Math.max(idx + 1, end - 1);
        // The makefile's list entries are TAB-indented. The model's CODE
        // carries the tab, but the parser that reads the list back matches
        // on the path, not the indentation -- so the indentation is not
        // what makes the entry land. What DOES matter is that the entry
        // keeps its trailing backslash: without it the makefile
        // continuation ends and every source after it is dropped from the
        // build.
        //
        // The CODE block's trailing blank line must NOT be inserted. A
        // blank line ENDS a makefile continuation, so inserting one
        // silently drops every source after it from the build. The
        // corpus caught it: the model's one clean entry arrived with a
        // trailing empty line, the applier inserted it, and the compiled
        // source set went DOWN by one.
        insertion = codeLines.filter((l, i) => !(l === '' && i === codeLines.length - 1));
        // If the model's line has no trailing backslash but the block
        // continues, add one -- the entry is NOT the last in the list.
        if (insertion.length && !insertion[insertion.length - 1].trimEnd().endsWith('\\')) {
          insertion[insertion.length - 1] = insertion[insertion.length - 1] + ' \\';
        }
        break;
      }

      // ---- a braced C array initialiser ----
      // Find the closing `};` of the array the anchor is inside.
      const arrayClose = findArrayClose(lines, idx);
      if (arrayClose !== -1) {
        const prev = lines[arrayClose - 1].trim();
        if (prev === '}') {
          // OBJECT STYLE: the last entry is `{ ... }`.
          //
          // The model may supply the entry EITHER as a complete
          // `{ ... }` block OR as the bare field lines. Guessing wrong
          // here produces a DOUBLED brace:
          //
          //     }, {          <- the applier adds this
          //     {              <- the model already wrote this
          //       .name = ...
          //
          // which is not valid C, and it silently destroys the whole
          // array -- the parser then reports zero registry entries, so
          // the model is scored for a defect the APPLIER introduced. So
          // the shape is detected, not assumed.
          const firstCode = (codeLines.find(l => l.trim().length) || '').trim();
          const modelGaveBraces = firstCode.startsWith('{');
          if (modelGaveBraces) {
            // The model wrote the complete entry. Insert it verbatim,
            // and make sure the PREVIOUS entry is comma-terminated.
            const prevEnd = arrayClose - 1;
            if (!lines[prevEnd].trimEnd().endsWith(',')) {
              lines[prevEnd] = lines[prevEnd].replace(/\}\s*$/, '},');
            }
            insertAt = arrayClose;
            insertion = codeLines;
          } else {
            // The model wrote the bare fields. Do the brace surgery.
            const body = trimTrailingBrace(codeLines);
            insertAt = arrayClose - 1;
            insertion = ['  }, {', ...body];
          }
        } else {
          // PLAIN VALUE STYLE: the array holds values, so the body line
          // goes straight in before the closing brace.
          insertAt = arrayClose;
        }
        break;
      }

      // ---- an enum member list ----
      // The member list ends BEFORE the trailing sentinel, so an enum
      // member goes before the sentinel line.
      //
      // `append_to_block` anchored ON the sentinel is the ambiguous case:
      // "append to the block" reads as "add to the enum", and a human
      // would put the member BEFORE the sentinel. Appending AFTER it
      // would leave the member uncounted -- and that is what the applier
      // did, so the tree came out misaligned and the model was scored for
      // a defect the applier introduced. So: an enum member goes BEFORE
      // the sentinel, whichever op asked for it.
      const enumEnd = findEnumMemberEnd(lines, idx);
      if (enumEnd !== -1) {
        insertAt = enumEnd;
        break;
      }

      // ---- a flat run of lines (the op_derived.h include list) ----
      const shape = (l) => {
        const t = l.trim();
        if (t.startsWith('#include')) return 'include';
        if (t.startsWith('//')) return 'comment';
        return null;
      };
      const want = shape(lines[idx]);
      if (want !== null) {
        const end = runEnd(lines, idx, shape);
        insertAt = end + 1;
        break;
      }

      result.error = `could not identify the collection opened by ${JSON.stringify(anchor)}`;
      return result;
    }
    default:
      result.error = `unknown op: ${edit.op}`;
      return result;
  }

  lines.splice(insertAt, 0, ...insertion);
  fs.writeFileSync(abs, lines.join('\n'));
  result.applied = true;
  result.insertedAtLine = insertAt + 1;
    result.anchorMatches = anchorMatches;
    result.ambiguousAnchor = ambiguous;
  return result;
}

/** Trim a trailing `}` from a body -- the applier supplies the braces. */
function trimTrailingBrace(lines) {
  const out = [...lines];
  while (out.length && out[out.length - 1].trim() === '}') out.pop();
  return out;
}

/** The index of the `};` closing the array initialiser that contains `from`. */
function findArrayClose(lines, from) {
  for (let i = from; i < lines.length; i++) {
    const t = lines[i].trim();
    if (t === '};' || t === '};') return i;
    if (t === '}' && i + 1 < lines.length && lines[i + 1].trim() === ';') return i + 1;
  }
  return -1;
}

/**
 * The index where an enum member list ends.
 *
 * An enum member list ends BEFORE its trailing sentinel (`numOpClasses`),
 * because the sentinel is the COUNT and not a member. If there is no
 * sentinel, it ends at the closing brace of the enum.
 */
function findEnumMemberEnd(lines, from) {
  // The sentinel IS the end of the member list, and a new member goes
  // BEFORE it. If the anchor IS the sentinel, that is the answer directly.
  if (/^numOpClasses\b/.test(lines[from].trim())) return from;

  // Otherwise scan forward for the sentinel, then for the enum's closing
  // brace. Scanning FORWARD from the anchor (rather than backwards to the
  // enum's opening) matters: the file has an earlier enum (op_flag_t) whose
  // closing brace would otherwise be mistaken for this enum's end.
  for (let i = from + 1; i < lines.length; i++) {
    const t = lines[i].trim();
    if (/^numOpClasses\b/.test(t)) return i;
    if (t.startsWith('}')) return i;
  }
  return -1;
}

// ─────────────────────────────────────────────────────────────────────
// MEASUREMENT -- differential, against the PRISTINE tree.
//
// The Python side does the parsing with the aleph domain's OWN parser
// (aleph_source), so the measurement uses the same code the gates use.
// ─────────────────────────────────────────────────────────────────────
// The measurement lives in a SEPARATE PYTHON FILE, not in a template
// literal. The patterns it needs contain backslash escapes (`\b`, `\s`),
// and a JS template literal consumes one level of escaping -- so a regex
// written in a template literal arrives in Python as a BACKSPACE instead
// of a word boundary. The failure is quiet: the pattern compiles, matches
// nothing, and every measurement reads as "undefined".
const MEASURE_SCRIPT = path.join(__dirname, 'aleph-s5-measure.py');


function measure(tree) {
  const r = spawnSync('python3', [MEASURE_SCRIPT, tree], { encoding: 'utf-8' });
  if (r.status !== 0) return { error: (r.stderr || '').slice(0, 900) };
  try { return JSON.parse(r.stdout); }
  catch (e) { return { error: `unparseable: ${(r.stdout || '').slice(0, 400)}` }; }
}

/**
 * The differential checks. Each asks: did the model's edit introduce a
 * NEW deviation from the pristine tree?
 */
function differentialChecks(base, now) {
  const checks = [];
  const add = (name, passed, detail) =>
    checks.push({ name, passed: Boolean(passed), detail: String(detail ?? '') });

  const enumIds = now.enum_ids || [];
  const regIds = now.registry_enum_ids || [];

  // 1. The enum grew by exactly one member.
  add('the enum gained exactly one member',
    now.enum_count === base.enum_count + 1,
    `base=${base.enum_count} now=${now.enum_count}`);

  // 2. THE SENTINEL STILL COUNTS THE MEMBERS.
  //    `numOpClasses` is the operator count. If a new enum id lands AFTER
  //    the sentinel, the count no longer matches the members, and every
  //    array sized by it is wrong.
  add('the enum sentinel still equals the member count',
    now.enum_sentinel_matches_count,
    `sentinel ordinal=${now.enum_sentinel_ordinal} members=${now.enum_count}`);

  // 3. The registry grew by exactly one entry.
  add('the registry gained exactly one entry',
    now.registry_count === base.registry_count + 1,
    `base=${base.registry_count} now=${now.registry_count}`);

  // 4. THE POSITIONAL CONTRACT: the registry is indexed by enum value, so
  //    the two must be the same length.
  add('the enum and the registry have the same length',
    now.enum_count === now.registry_count,
    `enum=${now.enum_count} registry=${now.registry_count}`);

  // 5. The new enum id exists.
  add('the new enum id eOpMax is in the enum',
    enumIds.includes('eOpMax'),
    enumIds.slice(-3).join(','));

  // 6. The new enum id has a registry entry.
  add('the new enum id eOpMax has a registry entry',
    regIds.includes('eOpMax'),
    `registry ids: ${regIds.slice(-3).join(',')}`);

  // 7. Every registry entry still resolves its id from source.
  add('every registry entry still resolves its enum id from source',
    (now.registry_enum_id_unresolved || []).length === 0,
    JSON.stringify(now.registry_enum_id_unresolved || []));

  // 8. No positional mismatch was introduced.
  add('no registry entry disagrees with its position',
    (now.registry_position_mismatches || []).length === 0,
    JSON.stringify(now.registry_position_mismatches || []));

  // 9. The registry DECLARATION is unchanged. The model invented
  //    `static op_registry_entry_t op_registry[]` in an earlier run -- a
  //    wrong type and a missing bound. Both are real defects.
  add('the registry declaration is unchanged (type and bound)',
    now.registry_type === base.registry_type && now.registry_bound === base.registry_bound,
    `base=${base.registry_type} ${base.registry_bound} now=${now.registry_type} ${now.registry_bound}`);

  // 10. The userOpTypes array gained exactly one initializer.
  add('userOpTypes gained exactly one initializer',
    now.user_op_types_tokens === base.user_op_types_tokens + 1,
    `base=${base.user_op_types_tokens} now=${now.user_op_types_tokens}`);

  // 11. The userOpTypes array still holds enum ids only -- no strings.
  add('userOpTypes still holds enum ids only',
    (now.user_op_types_non_enum || []).length === 0,
    JSON.stringify(now.user_op_types_non_enum || []));

  // 12. The new operator is user-creatable.
  add('the new operator is in userOpTypes',
    now.user_op_types_has_new,
    'eOpMax present in userOpTypes[]');

  // 13. The new source is on disk.
  add('the new source file exists',
    (now.on_disk || []).includes('op_max'),
    'op_max.c');

  // 14. The new source is COMPILED (config.mk).
  add('the new source is in the config.mk CSRCS list',
    (now.cfg_sources || []).includes('op_max'),
    JSON.stringify((now.cfg_sources || []).slice(-3)));

  // 15. The new source is INCLUDED (op_derived.h).
  add('the new header is included in op_derived.h',
    (now.od_includes || []).includes('op_max'),
    JSON.stringify((now.od_includes || []).slice(-3)));

  // 16. The include was placed in the RIGHT POSITION.
  //     DIFFERENTIAL: the pristine include list ALREADY has disorder
  //     points (op_add before op_accum, op_linlin before op_kria, ...),
  //     so requiring strict alphabetical adjacency would penalise the
  //     model for the tree's pre-existing state. The check is that the
  //     model's insert did not ADD a disorder point.
  {
    const incs = now.od_includes || [];
    const baseIncs = base.od_includes || [];
    const i = incs.indexOf('op_max');
    if (i === -1) {
      add('the new include is in the right position in op_derived.h', false, 'include missing');
    } else {
      // The naive disorder count ("count adjacent pairs that are out of
      // order") is WRONG as a placement test. It flags `op_mul` ->
      // `op_max` as a disorder because "op_mul" > "op_max" as strings --
      // but the model put op_max in the right place, between op_mul and
      // op_param, and the TREE ITSELF already has `op_mul` ->
      // `op_param`, which the same count flags. So a correctly-placed
      // include can increase the count.
      //
      // The real question is narrower: is the new include between its
      // ALPHABETICAL neighbours? Compute the neighbours from the
      // pristine list (the entries that sort immediately before and
      // after the new one) and check that they are the new include's
      // actual neighbours.
      // The include list is "alphabetical" BY CONVENTION, but the tree
      // itself breaks it in a few places (op_add/op_accum/op_adc at the
      // top, the op_list* group, the op_midi* group). So strict
      // alphabetical adjacency is the wrong test -- it would penalise
      // the model for the tree's pre-existing shape.
      //
      // The right test is LOCAL: the new include must sit between two
      // neighbours that both sort correctly AROUND it. That is what
      // "alphabetical" means where it matters -- no entry that belongs
      // before op_max appears after it, and none that belongs after
      // appears before it.
      const actualPrev = incs[i - 1] || null;
      const actualNext = incs[i + 1] || null;
      const prevOk = actualPrev === null || actualPrev < 'op_max';
      const nextOk = actualNext === null || actualNext > 'op_max';
      add('the new include is in the right position in op_derived.h',
        prevOk && nextOk,
        `prev=${actualPrev}${prevOk ? '' : ' (sorts AFTER op_max)'} next=${actualNext}${nextOk ? '' : ' (sorts BEFORE op_max)'}`);
    }
  }

  // 17. The compiled source set grew by exactly one and is intact.
  add('the compiled source set grew by exactly one',
    now.compiled_count === base.compiled_count + 1,
    `base=${base.compiled_count} now=${now.compiled_count}`);

  // 18. The makefile continuation is intact -- no source was dropped.
  add('the makefile continuation is intact (no source dropped)',
    (now.unresolved_sources || []).length === 0,
    JSON.stringify(now.unresolved_sources || []));

  // 19. The new source DEFINES the init symbol the registry names.
  add('the new source defines op_max_init',
    now.defines_init,
    'op_max_init');

  // 19b. The new header DEFINES the struct type the registry names.
  //      A registry entry that names `sizeof(op_max_t)` with no typedef
  //      of op_max_t is a compile error.
  add('the new header defines op_max_t',
    now.defines_type,
    'typedef struct op_max_struct { ... } op_max_t;');

  // 20. NUM_USER_OP_TYPES still evaluates to numOpClasses - excluded.
  {
    // NUM_USER_OP_TYPES is (numOpClasses - EXCLUDED). The excluded count is
    // a property of the tree, not of the operator being added, so it is
    // read from the BASELINE: excluded = base.enum_count - base.num_user_op_types.
    const excluded = (base.num_user_op_types !== null && base.num_user_op_types !== undefined)
      ? base.enum_count - base.num_user_op_types
      : 4;
    const expected = now.enum_count - excluded;
    add('NUM_USER_OP_TYPES still matches the enum size',
      now.num_user_op_types === expected,
      `now=${now.num_user_op_types} expected=${expected} (enum=${now.enum_count} excluded=${excluded})`);
  }

  return checks;
}

function runGates(tree) {
  const gates = ['symbol-registered', 'event-contract'];
  const out = {};
  for (const g of gates) {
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
async function runArm(arm, packInject, excerpts, seed) {
  const label = `arm-${arm}-s${seed}`;
  console.log(`\n${'='.repeat(70)}\n${label}: model=${MODEL} seed=${seed}\n${'='.repeat(70)}`);

  const sandbox = makeSandbox(label);
  const pristine = path.join(OUT_DIR, `pristine-${label}`);
  fs.rmSync(pristine, { recursive: true, force: true });
  fs.cpSync(sandbox, pristine, { recursive: true });

  const base = measure(pristine);

  const userContent = `${TASK_HEAD}\n\n${excerptPrompt(excerpts)}`;
  const messages = [];
  //   A = the pack AND the conductor domain's operator recipe (full knowledge)
  //   C = the pack ALONE (separates the pack's contribution from the recipe's)
  //   B = nothing (bare)
  if (arm === 'A' || arm === 'C') {
    const content = arm === 'A'
      ? `You are working on the Aleph/BEES firmware. Follow these patterns and constraints:\n\n${packInject}\n\n${RECIPE}`
      : `You are working on the Aleph/BEES firmware. Follow these patterns and constraints:\n\n${packInject}`;
    messages.push({ role: 'system', content });
  }
  messages.push({ role: 'user', content: userContent });

  console.log('  generating...');
  const t0 = Date.now();
  let gen;
  try {
    gen = await ollamaChat(messages, { temperature: 0.7, numPredict: NUM_PREDICT, seed });
  } catch (e) {
    console.log(`  GENERATION FAILED: ${e.message}`);
    return { arm, error: e.message };
  }
  const elapsed = ((Date.now() - t0) / 1000).toFixed(1);
  console.log(`  generated in ${elapsed}s  prompt=${gen.promptTokens} gen=${gen.genTokens}`);

  fs.writeFileSync(path.join(OUT_DIR, `${label}-answer.md`), gen.content);

  const edits = parseEdits(gen.content);
  console.log(`  parsed ${edits.length} structured edit(s)`);

  const applied = [];
  for (const e of edits) {
    const r = applyEdit(sandbox, e);
    applied.push(r);
    console.log(`    ${r.applied ? 'APPLIED' : 'FAILED '} ${r.op.padEnd(16)} ${r.file}${r.applied ? '' : `  -- ${r.error}`}`);
  }

  const now = measure(sandbox);
  const checks = differentialChecks(base, now);
  const passed = checks.filter(c => c.passed).length;

  console.log('\n  DIFFERENTIAL CHECKS (patched vs pristine):');
  for (const c of checks) {
    console.log(`    [${c.passed ? 'PASS' : 'FAIL'}] ${c.name}${c.passed ? '' : `  -- ${c.detail}`}`);
  }
  console.log(`    ${passed}/${checks.length} passed`);

  const gates = runGates(sandbox);

  const result = {
    arm, model: MODEL, seed,
    elapsedSeconds: Number(elapsed),
    tokens: { prompt: gen.promptTokens, gen: gen.genTokens },
    edits, applied,
    appliedCount: applied.filter(a => a.applied).length,
    failedCount: applied.filter(a => !a.applied).length,
    baseline: base, measured: now, checks,
    structuralPassed: passed, structuralTotal: checks.length,
    failedChecks: checks.filter(c => !c.passed).map(c => c.name),
    gates, sandbox,
  };
  fs.writeFileSync(path.join(OUT_DIR, `${label}-result.json`), JSON.stringify(result, null, 2));
  return result;
}

/**
 * Re-apply saved answers to fresh sandboxes and re-score them.
 *
 * The model's ANSWER is the artifact under test; the applier is the
 * harness. When the applier is fixed, the answers do not change -- so the
 * measurement must be re-computed from the saved answers rather than
 * re-generated. Re-generating would measure a DIFFERENT sample and hide
 * the fix.
 */
async function reapply() {
  fs.mkdirSync(OUT_DIR, { recursive: true });
  const results = [];
  for (const arm of ['A', 'B', 'C']) {
    for (const seed of SEEDS) {
      const answerPath = path.join(OUT_DIR, `arm-${arm}-s${seed}-answer.md`);
      if (!fs.existsSync(answerPath)) continue;
      const sandbox = makeSandbox(`arm-${arm}-s${seed}`);
      const pristine = path.join(OUT_DIR, `pristine-arm-${arm}-s${seed}`);
      fs.rmSync(pristine, { recursive: true, force: true });
      fs.cpSync(sandbox, pristine, { recursive: true });
      const base = measure(pristine);
      const edits = parseEdits(fs.readFileSync(answerPath, 'utf-8'));
      const applied = edits.map(e => applyEdit(sandbox, e));
      const now = measure(sandbox);
      const checks = differentialChecks(base, now);
      const passed = checks.filter(c => c.passed).length;
      const gates = runGates(sandbox);
      // Carry the token counts over from the ORIGINAL run when they are
      // available: a re-applied run re-uses the saved answer, so it has no
      // generation of its own, but the tokens are a property of the answer
      // and belong in the record. They are read from the run's own result
      // file if it exists, and are null otherwise.
      const priorPath = path.join(OUT_DIR, `arm-${arm}-s${seed}-result.json`);
      let priorTokens = null;
      if (fs.existsSync(priorPath)) {
        try {
          const prior = JSON.parse(fs.readFileSync(priorPath, 'utf-8'));
          if (prior.tokens) priorTokens = prior.tokens;
        } catch { /* a corrupt prior record must not block the re-apply */ }
      }

      const result = {
        arm, seed, model: MODEL,
        tokens: priorTokens,
        edits, applied,
        appliedCount: applied.filter(a => a.applied).length,
        failedCount: applied.filter(a => !a.applied).length,
        baseline: base, measured: now, checks,
        structuralPassed: passed, structuralTotal: checks.length,
        failedChecks: checks.filter(c => !c.passed).map(c => c.name),
        gates, sandbox,
        reapply: true,
      };
      fs.writeFileSync(
        path.join(OUT_DIR, `arm-${arm}-s${seed}-result.json`),
        JSON.stringify(result, null, 2));
      console.log(`  ${arm}-s${seed}: ${passed}/${checks.length}  applied ${result.appliedCount}/${edits.length}`);
      results.push(result);
    }
  }
  await writeSummary(results);
  return results;
}

async function main() {
  fs.mkdirSync(OUT_DIR, { recursive: true });

  if (arg('reapply', false)) {
    console.log('RE-APPLY mode: re-applying the SAVED answers to fresh sandboxes.');
    console.log('  The model\'s answer is the artifact under test; the applier is');
    console.log('  the harness. When the applier is fixed, the answers do not');
    console.log('  change -- so the measurement is recomputed, not regenerated.');
    await reapply();
    return;
  }

  console.log('S5 end-to-end demo');
  console.log(`  output: ${OUT_DIR}`);
  console.log(`  canonical Aleph tree: ${ALEPH}  (READ-ONLY; sandboxes only)`);

  const packInject = loadPackInjection();
  console.log(`  pack injected: ${packInject.length} chars`);

  const excerpts = buildExcerpts(ALEPH);
  console.log(`  excerpts: ${Object.keys(excerpts).length} files`);

  const results = [];
  const want = a => ARM === 'both' || ARM === a;
  for (const seed of SEEDS) {
    if (want('A')) results.push(await runArm('A', packInject, excerpts, seed));
    if (want('B')) results.push(await runArm('B', packInject, excerpts, seed));
    if (want('C')) results.push(await runArm('C', packInject, excerpts, seed));
  }

  await writeSummary(results);
  // Each sandbox is a full copy of the Aleph tree -- about 600 MB -- and
  // the results are already saved. Leaving them behind filled the disk
  // once, and the next run's `tar` failed half way through, producing a
  // tree missing hundreds of files and a page of errors that looked like
  // code problems.
  for (const r of results) {
    for (const dir of [`tree-arm-${r.arm}-s${r.seed}`, `pristine-arm-${r.arm}-s${r.seed}`]) {
      try { fs.rmSync(path.join(OUT_DIR, dir), { recursive: true, force: true }); } catch (e) { /* gone */ }
    }
  }
  console.log(`\ncleaned up the sandboxes in ${OUT_DIR}`);
}


/**
 * Aggregate the runs into the summary, and write it.
 *
 * One generation is not a measurement. Each arm is summarised over its
 * seeds: the mean score, the score RANGE, and the per-check failure
 * frequency. The failure frequency is the important number: a check that
 * fails in 3 of 5 seeds is a REAL defect class; one that fails in 1 of 5
 * is noise. And the failure frequency per check is exactly the shape
 * S6's confidence checks need to be calibrated against.
 */
async function writeSummary(results) {
  // ── Aggregate across seeds ────────────────────────────────────────────────
    // One generation is not a measurement. Each arm is summarised over its
    // seeds: the mean score, the score RANGE, and the per-check failure
    // frequency. The failure frequency is the important number: a check that
    // fails in 3 of 5 seeds is a REAL defect class; one that fails in 1 of 5
    // is noise. And the failure frequency per check is exactly the shape
    // S6's confidence checks need to be calibrated against.
    const byArm = {};
    for (const r of results) {
      if (r.error) continue;
      (byArm[r.arm] ||= []).push(r);
    }
    const armSummary = {};
    for (const [arm, runs] of Object.entries(byArm)) {
      const scores = runs.map(r => r.structuralPassed);
      const checkFreq = {};
      for (const r of runs) {
        for (const c of r.checks) {
          const e = checkFreq[c.name] ||= { fail: 0, total: 0, details: [] };
          e.total++;
          if (!c.passed) { e.fail++; e.details.push(c.detail); }
        }
      }
      armSummary[arm] = {
        seeds: runs.map(r => r.seed),
        scoreMean: Number((scores.reduce((a, b) => a + b, 0) / scores.length).toFixed(2)),
        scoreMin: Math.min(...scores),
        scoreMax: Math.max(...scores),
        scoreTotal: scores.reduce((a, b) => a + b, 0),
        totalPossible: runs.length * (runs[0].checks?.length || 0),
        // A re-applied run has no generation of its own -- it re-uses the
        // saved answer -- so the token counts are carried over from the
        // original run when available, and are null otherwise.
        promptTokens: runs.map(r => r.tokens?.prompt ?? null),
        genTokens: runs.map(r => r.tokens?.gen ?? null),
        editApplyRate: `${runs.reduce((a, r) => a + r.appliedCount, 0)}/${runs.reduce((a, r) => a + r.edits.length, 0)}`,
        checkFailureFrequency: Object.fromEntries(
          Object.entries(checkFreq)
            .filter(([, v]) => v.fail > 0)
            .map(([k, v]) => [k, { fail: v.fail, of: v.total }])
            .sort((x, y) => y[1].fail - x[1].fail)),
      };
    }

    const summary = {
      generatedAt: new Date().toISOString(),
      model: MODEL,
      seeds: SEEDS,
      outDir: OUT_DIR,
      arms: results.map(r => ({
        arm: r.arm, seed: r.seed, error: r.error, tokens: r.tokens ?? null,
        elapsedSeconds: r.elapsedSeconds,
        editsParsed: r.edits?.length ?? 0,
        editsApplied: r.appliedCount ?? 0,
        editsFailed: r.failedCount ?? 0,
        structuralPassed: r.structuralPassed ?? null,
        structuralTotal: r.structuralTotal ?? null,
        failedChecks: r.failedChecks ?? null,
        gates: r.gates ? Object.fromEntries(
          Object.entries(r.gates).map(([k, v]) => [k, v.exit === 0 ? 'PASS' : 'FAIL'])) : null,
      })),
      perArm: armSummary,
    };

    if (armSummary.A && armSummary.B) {
      const dFull = armSummary.A.scoreMean - armSummary.B.scoreMean;
      const dPack = armSummary.C ? armSummary.C.scoreMean - armSummary.B.scoreMean : null;
      const dRecipe = armSummary.C ? armSummary.A.scoreMean - armSummary.C.scoreMean : null;
      summary.comparison = {
        'A_pack_and_recipe': `${armSummary.A.scoreMean} (${armSummary.A.scoreMin}-${armSummary.A.scoreMax})`,
        'C_pack_only': armSummary.C ? `${armSummary.C.scoreMean} (${armSummary.C.scoreMin}-${armSummary.C.scoreMax})` : null,
        'B_bare': `${armSummary.B.scoreMean} (${armSummary.B.scoreMin}-${armSummary.B.scoreMax})`,
        delta_full_vs_bare: Number(dFull.toFixed(2)),
        delta_pack_only_vs_bare: dPack === null ? null : Number(dPack.toFixed(2)),
        delta_recipe_over_pack: dRecipe === null ? null : Number(dRecipe.toFixed(2)),
        // A difference smaller than the seed-to-seed range is not a
        // difference. Stating that is part of the result.
        noise_floor: Math.max(
          armSummary.A.scoreMax - armSummary.A.scoreMin,
          armSummary.B.scoreMax - armSummary.B.scoreMin,
          armSummary.C ? armSummary.C.scoreMax - armSummary.C.scoreMin : 0,
        ),
        verdict: 'see perArm: compare the mean against the noise floor',
      };
      summary.comparison.verdict_is_significant =
        Math.abs(dFull) > summary.comparison.noise_floor;
    }


  fs.writeFileSync(path.join(OUT_DIR, 'summary.json'), JSON.stringify(summary, null, 2));
  console.log(`\n${'='.repeat(70)}\nSUMMARY\n${'='.repeat(70)}`);
  console.log(JSON.stringify(summary, null, 2));
  return summary;
}

if (require.main === module) {
  main().catch(e => {
    console.error('FATAL:', e.stack || e.message);
    process.exit(1);
  });
}

// Exported so the MEASUREMENT can be unit-tested without running a model.
// A measurement that is never checked against a known-good tree is a
// measurement you cannot trust.
module.exports = {
  countAnchorMatches,
  allAnchorMatches,
  measure,
  differentialChecks,
  buildExcerpts,
  parseEdits,
  applyEdit,
  makeSandbox,
  loadPackInjection,
  MEASURE_SCRIPT,
  DOMAIN,
  ALEPH,
  OUT_DIR,
};
