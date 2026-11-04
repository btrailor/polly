// The A/B verdict, as ONE function.
//
// WHY THIS IS A SEPARATE FILE (measured 2026-11-04):
//
// The verdict's metric choice was the subject of a bug that a test
// passed straight through. The bug: the verdict chose its metric by
// the arms' length skew -- the raw count when the lengths were within
// 15%, the rate otherwise. So a report printed
//
//   | **Violations per 100 sentences** |  1.65 |  1.88 |
//
// in its own headline and then said
//
//   **INCONCLUSIVE** - Both runs produced the same violations (7.00)
//
// because the raw counts tied at 7 vs 7 while the sentence counts
// differed (424 vs 372). The report contradicted itself.
//
// The test that guarded this asserted that the runner's SOURCE
// CONTAINED the string "Math.abs(lengthSkew - 1) > 0.15". It passed
// while the behaviour was wrong, and it had to be edited when the
// behaviour was corrected -- a test that pins the implementation
// rather than the decision fails on the fix and passes on the bug.
//
// The replacement that DIDN'T work reconstructed the logic inside the
// test file. Broken again by deliberately reintroducing the bug, the
// behavioural assertions still passed -- because the test was
// exercising its OWN copy, not the runner's. A mirror of the logic is
// not the logic.
//
// SO THE LOGIC LIVES HERE, ONCE. The runner imports it. The test
// imports it. Breaking THIS file breaks both, which is the property
// the old test lacked.
//
// THE METRIC IS ALWAYS VIOLATIONS PER 100 SENTENCES. A sentence is a
// chance to break a rule, so the rate is the fair comparison whatever
// each arm wrote. The raw count is still reported, because it is the
// number a human quotes.
//
// Usage:
//   const { computeVerdict } = require('./verdict_metric');

'use strict';

/**
 * Decide the A/B verdict.
 *
 * @param {object} input
 * @param {number} input.vA  violations, with-pack arm
 * @param {number} input.vB  violations, bare arm
 * @param {number} input.sA  sentences, with-pack arm
 * @param {number} input.sB  sentences, bare arm
 * @param {number} input.wA  words, with-pack arm
 * @param {number} input.wB  words, bare arm
 * @returns {{label:string, aMetric:number, bMetric:number, pct:number,
 *            lengthSkew:number, metricName:string,
 *            totalViolationsA:number, totalViolationsB:number}}
 */
function computeVerdict({ vA, vB, sA, sB, wA, wB }) {
  const totalViolationsA = vA;
  const totalViolationsB = vB;

  const per100SentA = (100 * totalViolationsA) / Math.max(1, sA);
  const per100SentB = (100 * totalViolationsB) / Math.max(1, sB);

  // Informational: how much more prose the with-pack arm wrote. It is
  // reported, never used to choose the metric.
  const lengthSkew = wA / Math.max(1, wB);

  // THE METRIC. Always the rate.
  const aMetric = per100SentA;
  const bMetric = per100SentB;
  const metricName = 'violations per 100 sentences';

  let label;
  if (aMetric < bMetric) label = 'PASS';
  else if (aMetric === bMetric) label = 'INCONCLUSIVE';
  else label = 'FAIL';

  const pct = bMetric > 0 ? Math.round((1 - aMetric / bMetric) * 100) : 0;

  return {
    label,
    aMetric,
    bMetric,
    pct,
    lengthSkew,
    metricName,
    totalViolationsA,
    totalViolationsB,
  };
}

module.exports = { computeVerdict };
