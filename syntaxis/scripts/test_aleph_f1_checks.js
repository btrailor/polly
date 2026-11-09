/**
 * The F1 task's checks, validated in BOTH directions.
 *
 * ── WHY A TEST LIKE THIS ───────────────────────────────────────────────
 *
 * The F1 measurement went through FIVE measurement bugs before it was
 * right, and every one of them made the checks WRONG in a way that
 * looked fine:
 *
 *   1. the release branch was found by the FIRST `else` in the function,
 *      which is inside the INSTALL branch -> the branch was the wrong one
 *   2. the arc handler was found by its FORWARD DECLARATION -> the
 *      function body was invisible -> "does it write vals[]" was false
 *      on a tree that does
 *   3. the function body was truncated at the first `\n}` -> the braces
 *      were unbalanced -> every later brace match failed
 *   4. the brace matcher counted braces inside COMMENTS -> the Aleph's
 *      commented-out code (`//    if(monomeOpFocus != NULL ) {`) made
 *      the function never close -> the extraction ran into the NEXT
 *      function, and the "release branch" was `net_monome_connect`
 *   5. the release check asked "does it MENTION both handlers" -> the
 *      pristine tree mentions both, in mutually exclusive branches -> the
 *      check PASSED on the defective tree
 *
 * A check that cannot distinguish a correct fix from a defective tree is
 * not a measurement. So this file pins BOTH directions:
 *
 *   - the pristine tree must FAIL the defect checks
 *   - a hand-written correct fix must PASS them all
 *
 * The correct fix lives in the test as a patch, so it is re-applied to a
 * fresh copy of the tree on every run. If the tree changes underneath,
 * the patch stops applying and the test fails loudly rather than
 * silently measuring nothing.
 */

'use strict';

const fs = require('fs');
const os = require('os');
const path = require('path');
const { execFileSync } = require('child_process');

const {
  measureFocus, differentialChecks,
} = require('./aleph-f1-demo.js');

const ALEPH = '/Users/brettgershon/aleph';

let passed = 0, failed = 0;
function check(name, ok, detail) {
  if (ok) { passed++; console.log(`  [PASS] ${name}`); }
  else { failed++; console.log(`  [FAIL] ${name}${detail ? ' -- ' + detail : ''}`); }
}

// ─── A correct fix, as a patch ──────────────────────────────────────────
//
// This is the reference fix: the superclass learns the operator's device
// kind, set_focus keys on that instead of on the connected device, the
// release clears BOTH slots unconditionally, and the arc operator
// guards its index.
//
// It is the shape a competent upstream fix would take. If the checks
// cannot see this, they are measuring something else.

const CORRECT_FIX = [
  {
    // The reference fix uses the codebase's EXISTING mechanism: every
    // monome operator already declares its kind in `op->super.flags`
    // (`eOpFlagMonomeGrid` / `eOpFlagMonomeRing`, in `apps/bees/src/op.h`).
    //
    // ── WHY THIS IS THE THIRD VERSION, AND WHAT THE FIRST TWO GOT
    //    WRONG ──────────────────────────────────────────────────────────
    //
    //    Version 1 read `op_monome->flags`. `op_monome_t` has no such
    //    member -- it has `handler`, `focus`, `opLedBuffer` and `op`.
    //
    //    Version 2 added a `deviceKind` field to `op_monome_t` and read
    //    that. But then NINE operators would have to set it, and the
    //    reference fix did not set it -- so it read an uninitialised
    //    field. It had the SAME defect as the model's answer: reading a
    //    member that nothing ever assigns.
    //
    //    Version 3 reads the flag the operators already set. The
    //    operator's kind is at `((op_t*)op_monome->op)->flags`:
    //    `op_monome->op` is the SUBCLASS pointer, and the subclass's
    //    first member is `op_t super`, which carries the flags. That is
    //    the same offset-0 idiom `op_init()` relies on.
    //
    //    `op.h` has to be included for `op_t` and the flag enum. There is
    //    no include cycle: `op.h` includes only `op_math.h`, `types.h`
    //    and `util.h`, and none of those reach `net_monome.h`.
    //
    // ── WHY THE FIND STRINGS AVOID `print_dbg` ────────────────────────
    //
    //    The C source contains a LITERAL backslash-r inside the
    //    `print_dbg` call: the file holds the two characters `\` and `r`,
    //    not a carriage return. In a JavaScript TEMPLATE LITERAL, `\r`
    //    is an escape that evaluates to a carriage return -- so a find
    //    string written as `print_dbg("\r\n ...")` inside a template
    //    literal does NOT match the file, and the patch silently fails
    //    to apply.
    //
    //    That is why every find string below anchors on a line with no
    //    escape sequences in it. It is the same class of bug as the
    //    model's: a string that LOOKS right and does not match the
    //    thing it is supposed to match.
    file: 'apps/bees/src/net_monome.c',
    find: '#include "net_monome.h"',
    replace: '#include "net_monome.h"\n#include "op.h"',
  },
  {
    file: 'apps/bees/src/net_monome.c',
    find: '    if(dev == eDeviceGrid) {',
    replace: '    if(((op_t*)op_monome->op)->flags & (1 << eOpFlagMonomeGrid)) {',
  },
  {
    file: 'apps/bees/src/net_monome.c',
    find: '    } else if(dev == eDeviceArc) {',
    replace: '    } else if(((op_t*)op_monome->op)->flags & (1 << eOpFlagMonomeRing)) {',
  },
  {
    file: 'apps/bees/src/net_monome.c',
    find: `    if(dev == eDeviceGrid) {
      monome_grid_key_handler = (monome_handler_t)&dummyHandler;
      monomeLedBuffer = defaultLedBuffer;
    } else if(dev == eDeviceArc) {
      monome_ring_enc_handler = (monome_handler_t)&dummyHandler;
    } else {
      ;;
    }`,
    replace: `    // clear BOTH slots: the operator that is going away may have
    // installed itself in either one, and leaving the other pointing
    // at freed memory is a use-after-free.
    monome_grid_key_handler = (monome_handler_t)&dummyHandler;
    monome_ring_enc_handler = (monome_handler_t)&dummyHandler;
    monomeLedBuffer = defaultLedBuffer;`,
  },
  {
    file: 'apps/bees/src/ops/op_monome_arc.c',
    find: '  monome_ring_enc_parse_event_data(data, &n, &v);',
    replace: `  monome_ring_enc_parse_event_data(data, &n, &v);

  // a grid key event also carries an index in the first byte, and that
  // index is up to 15 -- which does not fit vals[]. only a ring encoder
  // event may write here.
  if(n >= sizeof(op->vals)) {
    return;
  }`,
  },
];

function applyFix(tree) {
  for (const p of CORRECT_FIX) {
    const fp = path.join(tree, p.file);
    const s = fs.readFileSync(fp, 'utf-8');
    if (!s.includes(p.find)) {
      throw new Error(`the reference fix no longer applies to ${p.file} -- the tree changed underneath the test`);
    }
    fs.writeFileSync(fp, s.replace(p.find, p.replace));
  }
}

console.log('=== the F1 checks distinguish a correct fix from a defective tree ===');

// ─── The pristine tree must FAIL the defect checks ──────────────────────

const base = measureFocus(ALEPH);

check('the pristine tree can be measured', !base.error, base.error || '');

{
  const checks = differentialChecks(base, base);
  const byName = Object.fromEntries(checks.map(c => [c.name, c]));

  check('the pristine tree FAILS "releasing focus invalidates BOTH handler slots"',
    byName['releasing focus invalidates BOTH handler slots'].passed === false,
    byName['releasing focus invalidates BOTH handler slots'].detail);

  check('the pristine tree FAILS "the focus slot is not chosen by the connected device"',
    byName['the focus slot is not chosen by the connected device'].passed === false);

  check("the pristine tree FAILS \"set_focus reads the operator's declared kind\"",
    byName["set_focus reads the operator's declared kind"].passed === false);
  // The operator's kind is NOT missing -- every monome operator already
  // declares it in its flags. The defect is that set_focus ignores it.
  check("the pristine tree PASSES \"the operator can say what kind of device it is\"",
    byName["the operator can say what kind of device it is"].passed === true);

  check('the pristine tree FAILS "the arc operator bounds-checks its index before writing vals[]"',
    byName['the arc operator bounds-checks its index before writing vals[]'].passed === false);

  check('the pristine tree FAILS "the arc operator rejects an event that is not a ring-encoder event"',
    byName['the arc operator rejects an event that is not a ring-encoder event'].passed === false);

  check('the pristine tree PASSES "the monome event dispatch is still wired up"',
    byName['the monome event dispatch is still wired up'].passed === true);
  check('the pristine tree PASSES "the fix names only members of op_monome_t that exist"',
    byName['the fix names only members of op_monome_t that exist'].passed === true);

  const passedCount = checks.filter(c => c.passed).length;
  check('the pristine tree scores 4 of 9', passedCount === 4, `scored ${passedCount}`);
}

// ─── A correct fix must PASS every check ───────────────────────────────

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'aleph-f1-test-'));
try {
  execFileSync('cp', ['-R', ALEPH, path.join(tmp, 'fixed')]);
  const fixedTree = path.join(tmp, 'fixed');
  applyFix(fixedTree);

  const now = measureFocus(fixedTree);
  const checks = differentialChecks(base, now);

  for (const c of checks) {
    check(`a correct fix PASSES "${c.name}"`, c.passed, c.detail);
  }

  const passedCount = checks.filter(c => c.passed).length;
  check('a correct fix scores 9 of 9', passedCount === 9, `scored ${passedCount}`);
} finally {
  fs.rmSync(tmp, { recursive: true, force: true });
}

// ─── The excerpts must be SUFFICIENT to diagnose the defect ────────────
//
// An excerpt that omits the dispatch call, or the `vals` declaration, or
// the handler body, makes the task UNSOLVABLE -- and then the model's
// failure is a finding about the harness, not about the lexicon. That is
// exactly the trap the S5 excerpt fell into (the `config.mk` excerpt
// showed 0 of the 66 relevant lines), so it is asserted here.

console.log('\n=== the excerpts are sufficient to diagnose the defect ===');
{
  const { buildF1Excerpts } = require('./aleph-f1-demo.js');
  const ex = buildF1Excerpts(ALEPH);
  const sufficiency = [
    ['the install branch picks a slot by the CONNECTED device',
      ex['apps/bees/src/net_monome.c'].includes('if(dev == eDeviceGrid)')],
    ['the release branch clears a handler slot',
      ex['apps/bees/src/net_monome.c'].includes('dummyHandler')],
    ['the arc op installs its handler',
      ex['apps/bees/src/ops/op_monome_arc.c'].includes('op->monome.handler = (monome_handler_t)&op_marc_handler')],
    ['the arc handler writes vals[n]',
      ex['apps/bees/src/ops/op_monome_arc.c'].includes('op->vals[n] = a')],
    ['vals[] is 4 bytes',
      /u8\s+vals\[4\]/.test(ex['apps/bees/src/ops/op_monome_arc.h'])],
    ['a grid key event carries an index in byte 0',
      ex['libavr32/src/monome.c'].includes('monome_grid_key_parse_event_data')],
    ['a ring encoder event carries an index in byte 0',
      ex['libavr32/src/monome.c'].includes('monome_ring_enc_parse_event_data')],
    ['the GRID event reaches monome_grid_key_handler',
      /handle_MonomeGridKey[\s\S]*?monome_grid_key_handler\)\(/.test(ex['apps/bees/src/handler.c'])],
    ['the RING event reaches monome_ring_enc_handler',
      /handle_MonomeRingEnc[\s\S]*?monome_ring_enc_handler\)\(/.test(ex['apps/bees/src/handler.c'])],
    ['the superclass shows what an op knows about itself',
      ex['apps/bees/src/net_monome.h'].includes('op_monome_t')],
    // The first run of the pack arm produced EIGHT edits that could not
    // apply, and every one of them was the model's fault for anchoring
    // on something the excerpt never showed -- or on something the
    // excerpt showed but that does not exist in the file.
    ['the global declarations are shown verbatim',
      ex['apps/bees/src/net_monome.c'].includes('op_monome_t* monomeOpFocus = NULL;')
      && ex['apps/bees/src/net_monome.c'].includes('monome_handler_t monome_grid_key_handler')],
    ['the deinit signature is shown verbatim',
      ex['apps/bees/src/ops/op_monome_arc.c'].includes('void op_marc_deinit(void* op) {')],
  ];
  for (const [label, ok] of sufficiency) check(label, ok);

  // Every annotation I write must be marked. The first run's A-42
  // answer anchored on one of MY comments, which produced an edit that
  // could not apply -- a finding about the harness, not the model.
  //
  // The test is: for each excerpt, every line that is NOT in the real
  // file must either be an EXCERPT marker or a line that is genuinely
  // absent from the file. The precise form: each of my annotation
  // blocks starts with the marker.
  const annotationStarts = [
    '// the globals this file uses, and their declarations:',
    '// net_monome_set_focus() -- the whole function.',
    '// the monome operator superclass -- note what it does and does not know',
    '// the arc operator state -- note the size of `vals`',
    "// the arc operator's init -- where it installs its handler",
    "// the arc operator's deinit -- where it releases focus",
    "// the arc operator's event handler -- note the index it writes with",
    '// how a grid key event and a ring encoder event are decoded -- note',
    '// the handler table:',
  ];
  let unmarkedCount = 0;
  for (const b of Object.values(ex)) {
    const lines = b.split('\n');
    for (let i = 0; i < lines.length; i++) {
      const l = lines[i].trim();
      if (!annotationStarts.some(a => l.startsWith(a))) continue;
      // The marker must be in the preceding two lines.
      const before = lines.slice(Math.max(0, i - 3), i).join('\n');
      if (!/---- EXCERPT/.test(before)) unmarkedCount++;
    }
  }
  check('every annotation is preceded by the EXCERPT marker',
    unmarkedCount === 0, `${unmarkedCount} unmarked`);
}

// ─── The measurement itself must see the defect ─────────────────────────

console.log('\n=== the measurement sees the defect, not just the checks ===');
check('the pristine tree does NOT clear both handler slots unconditionally',
  base.clearsGridHandlerOnRelease === false || base.clearsRingHandlerOnRelease === false,
  `grid=${base.clearsGridHandlerOnRelease} ring=${base.clearsRingHandlerOnRelease}`);
check('the pristine tree branches on the connected device',
  base.installBranchesOnDevice === true);
// NOTE: the pristine tree's superclass has no device-kind FIELD, but
// that is not the defect -- every monome operator already declares its
// kind in its flags. The defect is that set_focus ignores it.
check('the pristine superclass has no device-kind FIELD',
  base.opStructHasDeviceField === false);
check('the pristine operators DO declare their kind in their flags',
  base.opSetsDeviceFlag === true);
check('the pristine set_focus IGNORES the declared kind',
  base.setFocusUsesOperatorKind === false);
check('the pristine arc handler writes vals[]',
  base.arcWritesVals === true);
check('the pristine arc handler does NOT bound-check',
  base.arcBoundsChecked === false);
check('vals[] is 4 bytes', base.valsSize === 4, `valsSize=${base.valsSize}`);

console.log(`\npassed ${passed}, failed ${failed}`);
process.exit(failed ? 1 : 0);
