"""Two defects in the A/B's own check set, and what they cost.

DEFECT 1 — a phantom check.
  check 11 verifies "DO NOT reach for a stock comparison or phrase where
  a concrete detail would do." That rule DOES NOT EXIST in the pack
  (searched every pattern body). So the bare arm is being marked down
  for a rule the pack never states, while the with-pack arm gets no
  benefit from it. The check inflates the bare arm's violation count and
  therefore inflates the pack's apparent win.

DEFECT 2 — double counting.
  checks 3 and 10 both target R-prose-style-02 (adverbs on dialogue
  tags). check 3 is a PATTERN (flags every occurrence); check 10 is a
  MAX-COUNT with limit 1 (flags when there is more than one). A text
  with two adverb tags trips check 3 twice AND check 10 once = 3
  violations for what is, in the pack's terms, one problem.

This measures the verdict with the defects and without them.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

SYN = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis')
R = SYN / 'reports'
PACK = SYN / 'packs' / 'creative-prose'
RUNNER = SYN / 'scripts' / 'ab_check_runner.js'


def grab(lines, i):
    body, inside = [], False
    while i < len(lines):
        l = lines[i]
        if l.strip().startswith('```'):
            if not inside:
                inside = True
                i += 1
                continue
            break
        if inside:
            body.append(l)
        i += 1
    return '\n'.join(body), i


def arms(name):
    lines = (R / name).read_text().split('\n')
    out, i = [], 0
    while i < len(lines):
        if lines[i].startswith('### Run A (with pack)'):
            a, i = grab(lines, i + 1)
            while i < len(lines) and not lines[i].startswith('### Run B (bare)'):
                i += 1
            b, i = grab(lines, i + 1)
            out.append((a, b))
        else:
            i += 1
    return out


def sents(t):
    return max(1, len([s for s in re.split(r'(?<=[.!?])\s+', t) if s.strip()]))


def run_checks(text, checks, tag):
    """Run a specific check list over text."""
    tmpcfg = PACK / 'validation.json'
    orig = tmpcfg.read_text()
    cfg = json.loads(orig)
    cfg['checks'] = checks
    tmpcfg.write_text(json.dumps(cfg, indent=2, ensure_ascii=False))
    try:
        inp = Path(f'/tmp/_abcheck_{tag}.txt')
        inp.write_text(text)
        proc = subprocess.run(
            ['node', str(RUNNER), '--pack', str(PACK), '--input', str(inp), '--json'],
            capture_output=True, text=True, timeout=120)
        if proc.returncode != 0:
            return None
        data = json.loads(proc.stdout)
        return data.get('violations', [])
    finally:
        tmpcfg.write_text(orig)


ALL_CHECKS = json.loads((PACK / 'validation.json').read_text())['checks']
# The phantom: its rule text is absent from the pack.
PHANTOM = [c for c in ALL_CHECKS if 'stock comparison' in c.get('rule', '')]
# The duplicate: the max-count check on the adverb rule.
DUP = [c for c in ALL_CHECKS if c.get('ruleId') == 'R-prose-style-02'
       and c.get('kind') == 'max-count']

print('  phantom checks (rule absent from pack):', [c['rule'][:48] for c in PHANTOM])
print('  duplicate max-count checks:', [c['rule'][:48] for c in DUP])
print()

RUNS = [
    ('BEFORE (no cap)', 'creative-prose-ab-validation-2026-11-03.md'),
    ('AFTER  (no cap)', 'creative-prose-ab-validation-2026-11-03-postfix.md'),
    ('CAPPED (per-prompt)', 'creative-prose-ab-validation-2026-11-03-lengthcapped.md'),
]

VARIANTS = [
    ('as-is (with defects)', ALL_CHECKS),
    ('phantom removed', [c for c in ALL_CHECKS if c not in PHANTOM]),
    ('phantom + dup removed', [c for c in ALL_CHECKS if c not in PHANTOM and c not in DUP]),
]

print(f"  {'run':<22} {'variant':<24} {'A per100s':>9} {'B per100s':>9}  verdict")
print('  ' + '-' * 78)

for label, fname in RUNS:
    pairs = arms(fname)
    for vlabel, checks in VARIANTS:
        tot = {}
        for side, idx in (('A', 0), ('B', 1)):
            v = s = 0
            for n, pair in enumerate(pairs):
                viols = run_checks(pair[idx], checks, f'{side}{n}')
                if viols is None:
                    continue
                v += len(viols)
                s += sents(pair[idx])
            tot[side] = (v, s, 100 * v / max(1, s))
        a, b = tot['A'], tot['B']
        verdict = 'pack WINS' if a[2] < b[2] else ('tie' if a[2] == b[2] else 'pack LOSES')
        ratio = b[2] / a[2] if a[2] else float('inf')
        print(f'  {label:<22} {vlabel:<24} {a[2]:>9.2f} {b[2]:>9.2f}  {verdict} ({ratio:.1f}x)')
    print()
