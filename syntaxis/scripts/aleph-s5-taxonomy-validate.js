#!/usr/bin/env node
/**
 * VALIDATE the S5 failure taxonomy against ground truth.
 *
 * A taxonomy is only worth anything if its predictions AGREE with what
 * the patched tree actually shows. A shape detector that fires on
 * everything is a noise generator; one that fires on nothing is dead
 * weight. Both are worse than no detector, because the router would
 * escalate on noise.
 *
 * So this script cross-checks each answer two ways:
 *
 *   PREDICTED   what the taxonomy says, from the ANSWER TEXT alone
 *   MEASURED    what the patched TREE actually shows, from the aleph
 *               domain's own parser
 *
 * and reports the agreement. A shape whose detector does not predict the
 * measured outcome is marked UNRELIABLE, and it does not belong in a
 * confidence scorer.
 *
 * Usage:
 *   node aleph-s5-taxonomy-validate.js [--results DIR]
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

// ── The shapes, each with a PREDICTION and a MEASUREMENT ────────────────
//
// The measurement is derived from the PATCHED TREE's result JSON, which
// the demo harness computed with the aleph domain's own parser. So the
// ground truth is not this script's opinion -- it is the same measurement
// the domain's gates use.
//
// `predict(text)`   -> did the answer TEXT show the shape?
// `measured(result)`-> did the patched TREE show the consequence?
// `expected`       -> when the shape is present, the tree SHOULD show the
//                     consequence. This is the causal claim being tested.
// ────────────────────────────────────────────────────────────────────────
const { SHAPES } = require('./aleph-s5-taxonomy.js');

function main() {
  const runs = [];
  for (const f of fs.readdirSync(RESULTS)) {
    const m = f.match(/^arm-([ABC])-s(\d+)-answer\.md$/);
    if (!m) continue;
    const text = fs.readFileSync(path.join(RESULTS, f), 'utf-8');
    const rf = path.join(RESULTS, f.replace('-answer.md', '-result.json'));
    if (!fs.existsSync(rf)) continue;
    runs.push({
      arm: m[1], seed: m[2], text,
      result: JSON.parse(fs.readFileSync(rf, 'utf-8')),
      label: `${m[1]}-s${m[2]}`,
    });
  }
  if (!runs.length) {
    console.error(`no answers in ${RESULTS}`);
    process.exit(1);
  }

  console.log(`Taxonomy validation -- ${runs.length} answers, ${SHAPES.length} shapes\n`);

  const report = [];
  for (const shape of SHAPES) {
    const rows = runs.map(r => {
      const predicted = shape.predict(r.text);
      const measured = shape.measured(r.result);
      return {
        label: r.label, arm: r.arm,
        predicted, measured,
        // The shape's CAUSAL claim: if the text showed the shape, the tree
        // should show the consequence.
        agrees: predicted === measured,
        consistent: predicted ? measured : true,
      };
    });

    const predictedCount = rows.filter(r => r.predicted).length;
    const measuredCount = rows.filter(r => r.measured).length;
    const falsePositives = rows.filter(r => r.predicted && !r.measured);
    const falseNegatives = rows.filter(r => !r.predicted && r.measured);
    // Precision: of the answers the detector flagged, how many really had it.
    const precision = predictedCount
      ? Number(((predictedCount - falsePositives.length) / predictedCount).toFixed(3))
      : null;
    // Recall: of the answers that really had it, how many were flagged.
    const recall = measuredCount
      ? Number(((measuredCount - falseNegatives.length) / measuredCount).toFixed(3))
      : null;

    const reliable = falsePositives.length === 0 && falseNegatives.length === 0;

    report.push({
      id: shape.id, title: shape.title, rationale: shape.rationale,
      predictedCount, measuredCount,
      precision, recall, reliable,
      falsePositives: falsePositives.map(r => r.label),
      falseNegatives: falseNegatives.map(r => r.label),
      perRun: rows,
    });
  }

  console.log('SHAPE                                  PRE  MEAS  PREC  RECL  RELIABLE');
  console.log('-'.repeat(78));
  for (const r of report) {
    console.log(
      `${r.id.padEnd(40)}${String(r.predictedCount).padStart(3)}  ` +
      `${String(r.measuredCount).padStart(4)}  ` +
      `${String(r.precision ?? 'n/a').padStart(4)}  ${String(r.recall ?? 'n/a').padStart(4)}  ` +
      `${r.reliable ? 'YES' : 'no'}`);
  }

  console.log('\n\nDETAIL');
  console.log('-'.repeat(78));
  for (const r of report) {
    console.log(`\n${r.id}`);
    console.log(`  ${r.title}`);
    console.log(`  predicted ${r.predictedCount}, measured ${r.measuredCount}`);
    console.log(`  precision ${r.precision ?? 'n/a'}, recall ${r.recall ?? 'n/a'}`);
    console.log(`  ${r.reliable ? 'RELIABLE -- the text detector predicts the tree outcome'
      : 'UNRELIABLE -- the text detector does not predict the tree outcome'}`);
    if (r.falsePositives.length) console.log(`  false positives: ${r.falsePositives.join(', ')}`);
    if (r.falseNegatives.length) console.log(`  false negatives: ${r.falseNegatives.join(', ')}`);
  }

  const reliable = report.filter(r => r.reliable);
  const unreliable = report.filter(r => !r.reliable);
  const treeOnly = report.filter(r => r.textDetectable === false);

  console.log('\n\nVERDICT');
  console.log('-'.repeat(78));
  console.log(`RELIABLE shapes (usable as confidence checks): ${reliable.length}`);
  for (const r of reliable) console.log(`   ${r.id}  (${r.predictedCount}/${report[0].perRun.length})`);
  console.log(`\nUNRELIABLE shapes (must NOT ship as confidence checks): ${unreliable.length}`);
  for (const r of unreliable) console.log(`   ${r.id}  fp=${r.falsePositives.length} fn=${r.falseNegatives.length}`);

  console.log(`\nTREE-ONLY shapes (a GATE, not a confidence check): ${treeOnly.length}`);
  for (const r of treeOnly) {
    console.log(`   ${r.id}`);
    console.log(`     the CAUSE is visible only in the patched tree -- the answer`);
    console.log(`     text is correct-looking. A confidence scorer sees the text`);
    console.log(`     alone, so it cannot see this defect at all.`);
  }

  const out = {
    schema: 'aleph.s5-taxonomy-validation.v1',
    generatedAt: new Date().toISOString(),
    answers: runs.length,
    shapes: report,
    reliable: reliable.map(r => r.id),
    unreliable: unreliable.map(r => r.id),
    treeOnly: treeOnly.map(r => r.id),
    treeOnlyReason: 'The answer can be correct-looking and still leave the '
      + 'tree wrong, because the model anchored the edit outside the '
      + 'collection it meant to extend. The defect is visible only in the '
      + 'patched tree, so it is a GATE and not a confidence check. The '
      + 'conductor domain already has the gates that catch it.',
    note: 'A confidence scorer sees the ANSWER TEXT ONLY. A shape whose '
      + 'text detector does not predict the patched tree is not a usable '
      + 'confidence check: it would escalate on noise or miss real defects.',
  };
  const outPath = path.join(RESULTS, 'taxonomy-validation.json');
  fs.writeFileSync(outPath, JSON.stringify(out, null, 2));
  console.log(`\n\nwritten: ${outPath}`);
}

main();
