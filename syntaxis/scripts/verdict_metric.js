/**
 * A/B verdict logic for the Syntaxis runner.
 *
 * This module exists as a separate file so that the A/B verdict is
 * defined in exactly one place. The runner (`run-ab-validation.js`)
 * imports it to produce the report verdict, and the regression test
 * (`test_ab_length.js`) imports it to assert on the actual decision.
 * Keeping the logic in one shared module prevents the test from
 * drifting away from the runner's behaviour.
 *
 * `computeVerdict` compares the two arms on violations per 100
 * sentences, normalising by sentence count so that arms producing
 * different amounts of text are still compared fairly. It also returns
 * the raw violation counts and length skew as supplementary data for
 * the report, but those values never influence the verdict label.
 *
 * Usage:
 *   const { computeVerdict } = require('./verdict_metric');
 */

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
