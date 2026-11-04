#!/usr/bin/env python3
"""Extract the verdict from an A/B report as JSON.

The infer step should reason over numbers, not prose. This pulls the
summary table out of the report and emits it as JSON, along with the
things that qualify the verdict: the sample size, the length control that
was applied, and whether the run was complete.

A report with failures in it is reported as incomplete rather than as a
clean result.
"""
import argparse
import json
import re
import sys
from pathlib import Path


def parse_report(path: Path):
    text = path.read_text()
    out = {'report': str(path), 'perPrompt': []}

    def grab_row(label):
        # "| **Violations per 100 sentences** | **0.95** | **2.44** |"
        m = re.search(rf'\|\s*\**{re.escape(label)}\**\s*\|\s*\**([\d.]+)\**\s*\|\s*\**([\d.]+)\**\s*\|', text)
        if m:
            return float(m.group(1)), float(m.group(2))
        return None

    def grab_cell(label):
        m = re.search(rf'\|\s*\**{re.escape(label)}\**\s*\|\s*\**([\d.]+)\**\s*\|', text)
        return float(m.group(1)) if m else None

    per_sent = grab_row('Violations per 100 sentences')
    per_word = grab_row('Violations per 100 words')
    if per_sent:
        out['per100Sentences'] = {'withPack': per_sent[0], 'bare': per_sent[1]}
    if per_word:
        out['per100Words'] = {'withPack': per_word[0], 'bare': per_word[1]}

    out['totalViolations'] = {
        'withPack': grab_cell('Total DO NOT violations'),
    }
    m = re.search(r'\|\s*Total DO NOT violations\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|', text)
    if m:
        out['totalViolations'] = {'withPack': int(m.group(1)), 'bare': int(m.group(2))}

    out['outputWords'] = {
        'withPack': grab_cell('Output words'),
    }
    m = re.search(r'\|\s*Output words\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|', text)
    if m:
        out['outputWords'] = {'withPack': int(m.group(1)), 'bare': int(m.group(2))}

    out['outputSentences'] = {
        'withPack': grab_cell('Output sentences'),
    }
    m = re.search(r'\|\s*Output sentences\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|', text)
    if m:
        out['outputSentences'] = {'withPack': int(m.group(1)), 'bare': int(m.group(2))}

    # The length control that was actually applied.
    m = re.search(r'\*\*Length control:\*\*\s*(.+)', text)
    out['lengthControl'] = m.group(1).strip() if m else None

    # Completeness.
    out['incomplete'] = 'INCOMPLETE RUN' in text
    m = re.search(r'\*\*INCOMPLETE RUN[^\n]*', text)
    out['incompleteNote'] = m.group(0).strip('*') if m else None

    # The verdict line. Two formats: the runner's ("**PASS** — ...") and
    # the re-derived summary's ("**PASS** — violations per 100 sentences:
    # ...").
    m = re.search(r'\*\*(PASS|FAIL|INCONCLUSIVE)\*\*\s*[—-]+\s*(.+)', text)
    if m:
        out['verdict'] = m.group(1)
        out['verdictText'] = m.group(2).strip()
    else:
        out['verdict'] = None

    # RECOMPUTE the verdict from the numbers and compare.
    #
    # MEASURED 2026-11-03: the report's own headline said the pack was
    # ahead (1.65 vs 1.88 violations per 100 sentences) while its
    # verdict line said INCONCLUSIVE, because the runner had decided to
    # use the raw count (7 vs 7) on that run. The runner's verdict logic
    # is fixed, but a report is a FILE: it can be old, hand-edited, or
    # written by a different tool. So this reader does not trust the
    # verdict line -- it recomputes it from the metric table and reports
    # both, flagging a disagreement.
    #
    # The recomputed verdict is what the review note should use.
    ps = out.get('per100Sentences')
    if ps and ps.get('withPack') is not None and ps.get('bare') is not None:
        a, b = ps['withPack'], ps['bare']
        if a < b:
            derived = 'PASS'
        elif a > b:
            derived = 'FAIL'
        else:
            derived = 'INCONCLUSIVE'
        out['verdictDerived'] = derived
        out['verdictAgrees'] = (out.get('verdict') == derived)
        if not out['verdictAgrees']:
            out['verdictMismatch'] = (
                f"the report's verdict line says {out.get('verdict')}, but "
                f"{a} vs {b} violations per 100 sentences derives {derived}"
            )

    # Sample size.
    m = re.search(r'\*\*Caveat:\*\*\s*(\d+)\s+prompt', text)
    out['sampleSize'] = int(m.group(1)) if m else None

    # The per-prompt numbers. Scope the search to the per-prompt table so
    # the summary table's rows ("| Total DO NOT violations | 1 | 2 |") are
    # not counted as prompts.
    m = re.search(r'###\s*Per-prompt comparison(.*?)(?=\n###|\n##|\Z)', text, re.S)
    if m:
        table = m.group(1)
        for r in re.findall(r'^\|\s*(?!Prompt\s*\|)(?!-)([^|]+?)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|',
                            table, re.M):
            out['perPrompt'].append({
                'label': r[0].strip(),
                'withPack': int(r[1]),
                'bare': int(r[2]),
            })
    out['measuredPrompts'] = len(out['perPrompt'])
    if out['sampleSize'] is None:
        out['sampleSize'] = out['measuredPrompts']

    # A re-derived summary has no "## Summary" heading and no
    # "### Per-prompt comparison" table in the runner's shape. Detect it
    # and parse its shape -- but ONLY if the runner's table was not
    # found, or both branches append and the prompt count doubles.
    if not out.get('perPrompt'):
        m = re.search(r'\*\*Prompts measured:\*\*\s*(\d+)(?:\s*of\s*(\d+))?', text)
        if m:
            out['measuredPrompts'] = int(m.group(1))
            if m.group(2):
                out['expectedPrompts'] = int(m.group(2))
        out['incomplete'] = 'INCOMPLETE RUN' in text
        m = re.search(r'\|\s*Prompt\s*\|\s*Violations A\s*\|\s*Violations B\s*\|', text)
        if m:
            table = text[m.start():]
            for r in re.findall(r'^\|\s*(?!Prompt\s*\|)(?!-)([^|]+?)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|',
                                table, re.M):
                out['perPrompt'].append({
                    'label': r[0].strip(),
                    'withPack': int(r[1]),
                    'bare': int(r[2]),
                })
        out['measuredPrompts'] = len(out['perPrompt']) or out.get('measuredPrompts', 0)
        if out.get('sampleSize') is None:
            out['sampleSize'] = out['measuredPrompts']

    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--report', required=True)
    args = ap.parse_args()

    path = Path(args.report)
    if not path.is_absolute():
        path = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis') / path
    if not path.exists():
        print(f'ERROR: report not found: {path}', file=sys.stderr)
        return 1

    out = parse_report(path)

    ps = out.get('per100Sentences')
    if ps:
        a, b = ps['withPack'], ps['bare']
        ratio = (b / a) if a else float('inf')
        print(f'  per 100 sentences: with-pack {a}, bare {b}'
              + (f'  ({ratio:.1f}x)' if a else ''))
    print(f'  prompts measured: {out.get("measuredPrompts")}')
    print(f'  incomplete: {out.get("incomplete")}')
    print(f'  verdict (as written in the report): {out.get("verdict")}')
    if out.get('verdictDerived'):
        print(f'  verdict (recomputed from the numbers): {out["verdictDerived"]}')
    if out.get('verdictMismatch'):
        print(f'  MISMATCH: {out["verdictMismatch"]}')

    print(json.dumps(out))
    return 0


if __name__ == '__main__':
    sys.exit(main())
