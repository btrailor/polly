"""Introduce the original verdict bug, so a test's ability to catch it can be measured.

MEASURED 2026-11-04: the A/B verdict chose its metric by the arms'
length skew -- the raw count when the lengths were within 15%, the rate
otherwise. So a report printed "1.65 vs 1.88 violations per 100
sentences" in its own headline and then said INCONCLUSIVE, because the
raw counts tied at 7 vs 7.

THE TEST THAT PASSED STRAIGHT THROUGH IT asserted the runner's SOURCE
CONTAINED the string "Math.abs(lengthSkew - 1) > 0.15". It passed while
the behaviour was wrong, and it had to be edited when the behaviour was
corrected -- a test that pins the implementation rather than the
decision fails on the fix and passes on the bug.

THE FIRST REPLACEMENT WAS ALSO INSUFFICIENT. It reconstructed the
verdict logic inside the test file. Deliberately reintroducing the bug
left every behavioural assertion passing, because the test exercised
its own copy. A mirror of the logic is not the logic.

THE LOGIC NOW LIVES ONCE, in scripts/verdict_metric.js. The runner
imports it and the test imports it, so breaking it breaks both. This
script breaks THAT file, which is the only place the bug can live now.

Usage:
    python3 scripts/break_verdict_metric.py       # introduce the bug
    python3 scripts/break_verdict_metric.py --fix # restore the correct code
"""

import sys
from pathlib import Path

MODULE = Path(__file__).resolve().parent.parent / 'scripts' / 'verdict_metric.js'

CORRECT = """  const aMetric = per100SentA;
  const bMetric = per100SentB;
  const metricName = 'violations per 100 sentences';

  let label;
  if (aMetric < bMetric) label = 'PASS';
  else if (aMetric === bMetric) label = 'INCONCLUSIVE';
  else label = 'FAIL';"""

BUGGY = """  const useRate = Math.abs(lengthSkew - 1) > 0.15;
  const aMetric = useRate ? per100SentA : totalViolationsA;
  const bMetric = useRate ? per100SentB : totalViolationsB;
  const metricName = useRate ? 'violations per 100 sentences' : 'violations';

  let label;
  if (aMetric < bMetric) label = 'PASS';
  else if (aMetric === bMetric) label = 'INCONCLUSIVE';
  else label = 'FAIL';"""


def main() -> int:
    src = MODULE.read_text()
    if '--fix' in sys.argv:
        if BUGGY in src:
            MODULE.write_text(src.replace(BUGGY, CORRECT, 1))
            print('  restored the correct verdict metric')
        else:
            print('  already correct (no bug present)')
        return 0

    if CORRECT in src:
        MODULE.write_text(src.replace(CORRECT, BUGGY, 1))
        print('  BUG INTRODUCED: the verdict now gates its metric on length skew')
        return 0

    if BUGGY in src:
        print('  bug already present')
        return 0

    print('  could not find the anchor in verdict_metric.js')
    return 1


if __name__ == '__main__':
    sys.exit(main())
