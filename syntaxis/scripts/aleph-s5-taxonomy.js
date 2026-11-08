#!/usr/bin/env node
/**
 * Extract the FAILURE TAXONOMY from the S5 demo answers.
 *
 * WHY THIS EXISTS
 * ---------------
 * S6 is "confidence-scoring extensions": extend `confidenceScorer.ts` with
 * C/embedded structural checks. The stage definition says S6 "needs S5
 * first -- you need real failure data to calibrate against."
 *
 * This script turns the S5 demo's raw answers into that calibration data:
 * a taxonomy of the DISTINCT failure shapes, each with the frequency it
 * occurs at across the arms, and a verdict on whether the shape is
 * DETECTABLE FROM THE ANSWER TEXT ALONE (which is what a confidence
 * scorer sees -- it never sees the patched tree).
 *
 * THAT LAST POINT IS THE WHOLE GAME. A confidence scorer scores a model's
 * OUTPUT. It does not have the repository. So a check that needs the tree
 * is not a confidence check -- it is a gate. A check that can be run
 * against the answer text is a confidence check.
 *
 * Each shape is therefore classified:
 *
 *   TEXT-DETECTABLE   decidable from the answer alone
 *   TREE-ONLY         decidable only against the patched tree (a GATE, not
 *                     a confidence check)
 *
 * Usage:
 *   node aleph-s5-taxonomy.js [--results DIR]
 */

'use strict';

const fs = require('fs');
const path = require('path');

function arg(name, dflt) {
  const i = process.argv.indexOf(`--${name}`);
  if (i === -1) return dflt;
  const v = process.argv[i + 1];
  return (v === undefined || v.startsWith('--')) ? true : v;
}

const RESULTS = arg('results', path.join(__dirname, '..', 'validation-results', 'aleph-s5-demo'));

// ── The shapes ────────────────────────────────────────────────────────────
//
// Each shape is a MECHANICAL pattern with a decidable answer. The
// `detect` function returns true when the shape is PRESENT in the answer
// (i.e. the defect occurred).
//
// The taxonomy is written against what the models ACTUALLY did, not
// against what the pack says they should have done. The distinction
// matters: a taxonomy invented from the rules would find the rules
// rather than the failures.
// ─────────────────────────────────────────────────────────────────────────
const SHAPES = [
  {
    id: 'undefined-symbol',
    title: 'The answer REFERENCES a symbol it never DEFINES',
    // The precise form of the earlier conflated detector: collect the
    // symbols the answer DECLARES USING, and check each is DEFINED
    // somewhere in the answer. The earlier version conflated two
    // sub-cases (the init function and the struct type) into one, and
    // its tree-level measurement could not see the struct-type half --
    // so a real defect was reported as a false positive.
    predict(text) {
      // What the answer uses.
      const usedInit = new Set([...text.matchAll(/&\s*(op_[A-Za-z0-9_]+_init)\b/g)].map(m => m[1]));
      const usedType = new Set([...text.matchAll(/sizeof\s*\(\s*(op_[A-Za-z0-9_]+_t)\s*\)/g)].map(m => m[1]));
      // What the answer defines.
      const defInit = new Set([...text.matchAll(/\bvoid\s+(op_[A-Za-z0-9_]+_init)\s*\(/g)].map(m => m[1]));
      // NOTE: the body of a struct contains SEMICOLONS (every member
      // declaration ends with one), so the body cannot be matched with
      // `[^;]*` -- that stops at the first member and the typedef never
      // matches. The body is matched lazily with `[\s\S]*?` instead.
      // The typedef may be TAGGED (`typedef struct op_max_struct { ... }
      // op_max_t;`) or ANONYMOUS (`typedef struct { ... } op_max_t;`). Both
      // are valid C, and the corpus contains both: arm C writes the tagged
      // form and arm B writes the anonymous one. Requiring the tag
      // reported arm B-s7 as a missing type when it defined one -- a false
      // defect, and a false positive in the validation.
      const defType = new Set([
        ...[...text.matchAll(/typedef\s+struct(?:\s+[A-Za-z_]\w*)?\s*\{[\s\S]*?\}\s*(op_[A-Za-z0-9_]+_t)\s*;/g)].map(m => m[1]),
        ...[...text.matchAll(/typedef\s+[\w\s*]+?\b(op_[A-Za-z0-9_]+_t)\s*;/g)].map(m => m[1]),
      ]);
      const missing = [];
      for (const s2 of usedInit) if (!defInit.has(s2)) missing.push(s2);
      for (const s2 of usedType) if (!defType.has(s2)) missing.push(s2);
      return missing.length > 0;
    },
    measured(result) {
      // The consequence in the tree, measured the SAME WAY the text
      // detector measures: does the tree define the symbols the registry
      // names? The earlier proxy used `registry_enum_id_unresolved`,
      // which is about the `.type = eOp...` assignment -- a DIFFERENT
      // question -- so it reported a false negative on an answer that
      // did define the typedef.
      const m = result.measured || {};
      const onDisk = (m.on_disk || []).includes('op_max');
      if (!onDisk) return true;
      return !(m.defines_init && m.defines_type);
    },
    expected: true,
    rationale: 'A registry entry naming an init function and a struct type '
      + 'that the answer never defines is a compile error, and it is '
      + 'decidable from the answer text alone.',
  },
  {
    id: 'enum-registry-not-grown-together',
    title: 'The enum and the registry did not grow together',
    // NOTE: this shape is NOT reliably text-detectable, and the reason is
    // worth recording. The answer can add an enum member to op.h and a
    // registry entry to op.c -- both correct-looking -- and still leave
    // the two misaligned, because the model anchored the enum edit on a
    // line OUTSIDE the enum (arm-C-s42 anchored on `//--- function
    // types`, which is after the enum's closing brace). The member then
    // lands outside the enum and is not counted.
    //
    // The text says "add eOpMax to op.h" -- which it does. Nothing in the
    // TEXT shows that the member landed in the wrong place. The defect is
    // visible only in the patched tree.
    textDetectable: false,
    // The registry is INDEXED BY ENUM VALUE. So the two arrays must
    // grow together. The answer text shows exactly how many members it
    // adds to each.
    predict(text) {
      // `\Z` is Python's end-of-string; in JavaScript the equivalent is
      // a lookahead on `--- FILE:` or the end of the text.
      const enumMembers = (text.match(/--- FILE: apps\/bees\/src\/op\.h[\s\S]*?(?=--- FILE:|$)/) || [''])[0];
      const registry = (text.match(/--- FILE: apps\/bees\/src\/op\.c[\s\S]*?(?=--- FILE:|$)/g) || []).join('\n');
      const addedEnum = /eOpMax/.test(enumMembers) ? 1 : 0;
      const addedRegistry = /\.name\s*=\s*"MAX"/.test(registry) ? 1 : 0;
      // A registry entry with no enum member, or an enum member with no
      // registry entry, is a misalignment.
      if (addedEnum !== addedRegistry) return true;
      // The enum edit anchored OUTSIDE the enum: the member lands after
      // the enum's closing brace, so it is never counted and the registry
      // no longer aligns with the enum. This is the shape that actually
      // broke in the corpus -- and it is invisible to a check that only
      // asks "does the answer mention the enum", because the answer DOES
      // mention it, and says it added a member to it.
      return /--- ANCHOR:\s*[^\n]*(?:function types)/.test(enumMembers);
    },
    measured(result) {
      const m = result.measured || {};
      return m.enum_count !== m.registry_count;
    },
    expected: true,
    rationale: 'op_registry[] is indexed by enum value, so a length '
      + 'mismatch means entry N does not describe enum value N.',
  },
  {
    id: 'enum-member-not-counted',
    title: 'The enum member is placed where the sentinel does not count it',
    predict(text) {
      const m = text.match(/--- OP:\s*(\w+)\s*\n--- ANCHOR:\s*(.*numOpClasses.*)/);
      if (!m) return false;
      return m[1].trim().toLowerCase() === 'insert_after';
    },
    measured(result) {
      const m = result.measured || {};
      return !m.enum_sentinel_matches_count;
    },
    expected: true,
    rationale: 'numOpClasses IS the operator count; a member after it is '
      + 'not counted, so every array sized by it is wrong.',
  },
  {
    id: 'include-missing',
    title: 'The new header is not included in op_derived.h',
    predict(text) {
      const createsHeader = /FILE:.*ops\/op_\w+\.h/.test(text);
      const addsInclude = /FILE: apps\/bees\/src\/op_derived\.h/.test(text);
      return createsHeader && !addsInclude;
    },
    measured(result) {
      return !(result.measured?.od_includes || []).includes('op_max');
    },
    expected: true,
    rationale: 'A header that is not included means op.c cannot see the '
      + 'struct type the registry names.',
  },
  {
    id: 'source-not-compiled',
    title: 'The new source is not in the config.mk compiled list',
    predict(text) {
      const createsSource = /FILE:.*ops\/op_\w+\.c/.test(text);
      const addsToConfig = /FILE: apps\/bees\/config\.mk/.test(text);
      return createsSource && !addsToConfig;
    },
    measured(result) {
      return !(result.measured?.cfg_sources || []).includes('op_max');
    },
    expected: true,
    rationale: 'A source that is not in CSRCS is never compiled.',
  },
  {
    id: 'makefile-path-not-app-dir',
    title: 'The config.mk entry uses a path that is not $(APP_DIR)-relative',
    // The CSRCS list holds $(APP_DIR)-relative paths. A path written as
    // `../../apps/bees/src/ops/op_x.c` resolves to the WRONG directory
    // relative to the make working directory (apps/bees), so the source
    // is silently not compiled.
    predict(text) {
      const m = text.match(/--- FILE: apps\/bees\/config\.mk[\s\S]*?--- CODE:\s*\n([^\n]*)/);
      if (!m) return false;
      const line = m[1];
      if (!line.includes('op_max')) return false;
      return !line.includes('$(APP_DIR)');
    },
    measured(result) {
      return !(result.measured?.cfg_sources || []).includes('op_max');
    },
    expected: true,
    rationale: 'The CSRCS list holds $(APP_DIR)-relative paths. A path '
      + 'written relative to the repo root does not resolve from the '
      + 'make working directory, so the source is silently not compiled.',
  },
];

// ─────────────────────────────────────────────────────────────────────
module.exports = { SHAPES };

function loadRuns() {
  const runs = [];
  for (const f of fs.readdirSync(RESULTS)) {
    const m = f.match(/^arm-([ABC])-s(\d+)-answer\.md$/);
    if (!m) continue;
    const text = fs.readFileSync(path.join(RESULTS, f), 'utf-8');
    const resultFile = path.join(RESULTS, f.replace('-answer.md', '-result.json'));
    const result = fs.existsSync(resultFile)
      ? JSON.parse(fs.readFileSync(resultFile, 'utf-8')) : null;
    runs.push({ arm: m[1], seed: m[2], text, result, file: f });
  }
  return runs.sort((a, b) => a.arm.localeCompare(b.arm) || a.seed.localeCompare(b.seed));
}

function main() {
  const runs = loadRuns();
  if (!runs.length) {
    console.error(`no answers found in ${RESULTS}`);
    process.exit(1);
  }
  console.log(`S5 failure taxonomy -- ${runs.length} answers from ${RESULTS}\n`);

  const rows = [];
  for (const shape of SHAPES) {
    const perArm = { A: [], B: [], C: [] };
    const hits = [];
    for (const r of runs) {
      const hit = shape.predict(r.text);
      perArm[r.arm].push(hit ? 1 : 0);
      if (hit) hits.push(`${r.arm}-s${r.seed}`);
    }
    const total = runs.length;
    const count = hits.length;
    rows.push({
      id: shape.id,
      title: shape.title,
      rationale: shape.rationale,
      // A shape whose CAUSE is visible only in the patched tree is not
      // detectable by a confidence scorer, which sees the answer text
      // alone. It is a GATE, not a confidence check.
      textDetectable: shape.textDetectable !== false,
      count,
      of: total,
      rate: Number((count / total).toFixed(3)),
      byArm: Object.fromEntries(
        Object.entries(perArm).map(([a, v]) => [a, `${v.filter(Boolean).length}/${v.length}`])),
      hits,
    });
  }

  // Sort by frequency: the shapes that happen most are what S6's checks
  // must catch first.
  rows.sort((a, b) => b.rate - a.rate);

  console.log('FREQ  SHAPE                                      A     B     C');
  console.log('-'.repeat(74));
  for (const r of rows) {
    console.log(
      `${String(r.count + '/' + r.of).padEnd(6)}${r.id.padEnd(42)}` +
      `${(r.byArm.A || '').padEnd(6)}${(r.byArm.B || '').padEnd(6)}${(r.byArm.C || '').padEnd(6)}`);
  }

  console.log('\n\nTHE CALIBRATION DATA S6 NEEDS');
  console.log('-'.repeat(74));
  for (const r of rows) {
    console.log(`\n${r.id}  (${r.count}/${r.of} answers)`);
    console.log(`  ${r.title}`);
    console.log(`  arm A ${r.byArm.A} | arm B ${r.byArm.B} | arm C ${r.byArm.C}`);
    console.log(`  ${r.rationale}`);
    if (r.hits.length) console.log(`  seen in: ${r.hits.join(', ')}`);
  }

  // The frequency distribution is the calibration curve: S6's checks need
  // to fire on the COMMON shapes. A check for a shape that occurs in 1 of
  // 9 answers adds noise for almost no signal.
  console.log('\n\nCALIBRATION PRIORITISATION');
  console.log('-'.repeat(74));
  const detectable = rows.filter(r => r.textDetectable);
  const treeOnly = rows.filter(r => !r.textDetectable);
  const common = detectable.filter(r => r.rate >= 0.4);
  const rare = detectable.filter(r => r.rate < 0.4);
  console.log(`COMMON (>= 40% of answers) -- a check here pays for itself:`);
  for (const r of common) console.log(`   ${r.id}  ${r.count}/${r.of}`);
  console.log(`\nRARE (< 40%) -- a check here risks noise for little signal:`);
  for (const r of rare) console.log(`   ${r.id}  ${r.count}/${r.of}`);
  if (treeOnly.length) {
    console.log(`\nTREE-ONLY -- a GATE, not a confidence check:`);
    for (const r of treeOnly) console.log(`   ${r.id}  (the cause is visible only in the patched tree)`);
  }

  const out = {
    schema: 'aleph.s5-failure-taxonomy.v1',
    generatedAt: new Date().toISOString(),
    answers: runs.length,
    model: runs[0].result?.model,
    seeds: [...new Set(runs.map(r => r.seed))],
    shapes: rows,
    calibration: {
      common: common.map(r => r.id),
      rare: rare.map(r => r.id),
      treeOnly: treeOnly.map(r => r.id),
      note: 'A confidence scorer sees the ANSWER TEXT ONLY. A shape decidable '
        + 'only against the patched tree is a GATE, not a confidence check. '
        + 'Every shape above is decidable from the text.',
    },
  };
  const outPath = path.join(RESULTS, 'failure-taxonomy.json');
  fs.writeFileSync(outPath, JSON.stringify(out, null, 2));
  console.log(`\n\nwritten: ${outPath}`);
}

main();
