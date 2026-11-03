"""Summarize a partially-written A/B report.

The runner writes each prompt's section as it completes, so a run that is
cut short leaves valid measurements with no summary. Re-deriving the
summary from the completed sections is better than discarding the work --
but ONLY if the report says plainly which prompts are missing, so a
partial run is never read as a complete one.

This reads the per-prompt sections, recomputes the summary and verdict
with the same formulas the runner uses, and writes the result as a
separate file. It does NOT overwrite the runner's report.
"""
import argparse
import re
import sys
from pathlib import Path


def parse(path: Path):
    text = path.read_text()
    prompts = []

    # Each prompt section: "## Prompt N: <label>" ... "### Run A ..." ...
    # "**DO NOT violations:** X" ... "### Run B ..." ... "**DO NOT violations:** Y"
    sections = re.split(r'^## Prompt \d+: ', text, flags=re.M)[1:]
    for sec in sections:
        label = sec.split('\n', 1)[0].strip()
        a_m = re.search(r'### Run A \(with pack\)(.*?)### Run B \(bare\)', sec, re.S)
        if not a_m:
            continue
        a_block = a_m.group(1)
        b_block = sec[a_m.end():]

        def viol(block):
            m = re.search(r'\*\*DO NOT violations:\*\*\s*(\d+)', block)
            return int(m.group(1)) if m else None

        def words(block):
            m = re.search(r'```\n(.*?)\n```', block, re.S)
            return len(m.group(1).split()) if m else 0

        def sents(block):
            m = re.search(r'```\n(.*?)\n```', block, re.S)
            if not m:
                return 0
            return len([s for s in re.split(r'(?<=[.!?])\s+', m.group(1)) if s.strip()])

        va, vb = viol(a_block), viol(b_block)
        if va is None or vb is None:
            continue
        prompts.append({
            'label': label,
            'violA': va, 'violB': vb,
            'wordsA': words(a_block), 'wordsB': words(b_block),
            'sentsA': sents(a_block), 'sentsB': sents(b_block),
        })
    return prompts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--report', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--expected', type=int, default=None,
                    help='how many prompts the run was supposed to measure')
    args = ap.parse_args()

    path = Path(args.report)
    prompts = parse(path)
    if not prompts:
        print('ERROR: no complete prompt sections found', file=sys.stderr)
        return 1

    vA = sum(p['violA'] for p in prompts)
    vB = sum(p['violB'] for p in prompts)
    sA = sum(p['sentsA'] for p in prompts)
    sB = sum(p['sentsB'] for p in prompts)
    wA = sum(p['wordsA'] for p in prompts)
    wB = sum(p['wordsB'] for p in prompts)

    rA = 100 * vA / max(1, sA)
    rB = 100 * vB / max(1, sB)
    wA100 = 100 * vA / max(1, wA)
    wB100 = 100 * vB / max(1, wB)
    skew = wA / max(1, wB)

    out = []
    out.append('# A/B Summary (re-derived from a partially written report)\n')
    out.append(f'**Source report:** `{path.name}`')
    out.append(f'**Prompts measured:** {len(prompts)}'
               + (f' of {args.expected}' if args.expected else ''))
    if args.expected and len(prompts) < args.expected:
        out.append(f'**INCOMPLETE RUN — {args.expected - len(prompts)} prompt(s) were not measured.** '
                   f'The verdict below covers only the measured prompts.')
    out.append('')
    out.append('| Metric | With Pack (A) | Bare (B) |')
    out.append('|--------|---------------|----------|')
    out.append(f'| Total DO NOT violations | {vA} | {vB} |')
    out.append(f'| **Violations per 100 sentences** | **{rA:.2f}** | **{rB:.2f}** |')
    out.append(f'| Violations per 100 words | {wA100:.2f} | {wB100:.2f} |')
    out.append(f'| Output words | {wA} | {wB} |')
    out.append(f'| Output sentences | {sA} | {sB} |')
    out.append('')
    out.append(f'Length skew (with-pack / bare words): {skew:.2f}x')
    out.append('')
    out.append('| Prompt | Violations A | Violations B |')
    out.append('|--------|-------------|-------------|')
    for p in prompts:
        out.append(f'| {p["label"]} | {p["violA"]} | {p["violB"]} |')
    out.append('')

    if rA < rB:
        pct = round((1 - rA / rB) * 100)
        out.append(f'**PASS** — violations per 100 sentences: {rA:.2f} (with pack) vs {rB:.2f} (bare), '
                   f'a {pct}% reduction.')
    elif rA == rB:
        out.append(f'**INCONCLUSIVE** — both arms at {rA:.2f} violations per 100 sentences.')
    else:
        out.append(f'**FAIL** — violations per 100 sentences: {rA:.2f} (with pack) vs {rB:.2f} (bare).')
    out.append('')
    out.append(f'**Caveat:** {len(prompts)} prompt(s).'
               + (' This run is INCOMPLETE.' if args.expected and len(prompts) < args.expected else ''))

    text = '\n'.join(out) + '\n'
    Path(args.out).write_text(text)
    print(text)
    return 0


if __name__ == '__main__':
    sys.exit(main())
