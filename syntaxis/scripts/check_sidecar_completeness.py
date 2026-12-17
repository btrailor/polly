#!/usr/bin/env python3
"""Does the rules.json sidecar capture EVERY rule the pack states?

The sidecar lists the pack's DO NOT rules. This compares that list
against the rules extracted from the INJECTED pack text -- the text the
model actually sees -- so the coverage denominator is right. A coverage
number computed over a subset is not a coverage number.

WHY BOTH SIDES USE THE CANONICAL EXTRACTOR
------------------------------------------

The first version of this script compared the sidecar against a
boundary-blind regex, `re.search(r'DO NOT\\s+(.+)', line, re.I)`, applied
to each line of the injected text. That regex matches "DO NOT" ANYWHERE
in a line, including mid-sentence prose.

MEASURED 2026-11-05 (aleph-bees): the regex counted 44 rules where the
sidecar had 43. The phantom 44th was this sentence from the pack's own
prose:

    The Aleph firmware is built inside a single Docker image called
    `aleph-builder`. It already contains both the AVR32 and Blackfin
    toolchains, so you do not build or pull a separate toolchain image.

"so you do not build or pull" is not a rule. It is a fact about the
build image. The regex promoted it to a rule because the word appeared.

That is the same class of error as the keyword-scoring failure the
sidecar exists to prevent: a matcher that cannot tell a RULE from a
sentence that CONTAINS A PROHIBITION. The canonical extractor
(`build_rules_sidecar.find_rules`) requires the prohibition to START a
clause, and it joins wrapped lines so a rule is the whole block.

So both sides of this comparison now use the canonical extractor: once
over the pattern files (which is how the sidecar was built) and once
over the injected text (which is what the model sees). If the two
disagree, the injection or the sidecar is defective -- and the
difference is reported by rule TEXT, not by a score.

Usage:
    python3 scripts/check_sidecar_completeness.py [--pack NAME]
"""
import argparse
import json
import re
import sys
from pathlib import Path

SYN = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis')
sys.path.insert(0, str(SYN / 'scripts'))
from pack_resolver import resolve_pack  # noqa: E402
from build_rules_sidecar import find_rules  # noqa: E402

_ap = argparse.ArgumentParser(description=__doc__)
_ap.add_argument('--pack', default='creative-prose',
                 help='pack name or path (default: creative-prose)')
_args = _ap.parse_args()

PACK = resolve_pack(_args.pack)
if not PACK.is_dir():
    print(f'ERROR: no such pack: {PACK}', file=sys.stderr)
    sys.exit(2)


def norm(s):
    """Canonical form for comparing two rule texts.

    Whitespace is the only thing that legitimately differs between the
    rule as it appears in the pattern body and the rule as it appears in
    the injected text (line wrapping).
    """
    return re.sub(r'\s+', ' ', s).strip().lower()


# The injected text: what the model actually sees.
import subprocess  # noqa: E402

out = subprocess.run(
    ['node', '-e',
     "const {SyntaxisRuntime}=require(process.argv[1]);"
     "process.stdout.write(new SyntaxisRuntime(process.argv[2]).load().inject());",
     str(SYN / 'runtime' / 'js' / 'syntaxis-runtime'), str(PACK)],
    capture_output=True, text=True, timeout=120)
if out.returncode != 0:
    print(f'ERROR: injection failed:\n{out.stderr}', file=sys.stderr)
    sys.exit(2)
injected = out.stdout

injected_rules = find_rules(injected)

# The pattern bodies: where the sidecar was built from.
body_rules = []
for f in sorted((PACK / 'patterns').glob('*.json')):
    if f.name.endswith('.bak'):
        continue
    body = json.loads(f.read_text()).get('body', '')
    body_rules.extend(find_rules(body))

sidecar = json.loads((PACK / 'rules.json').read_text())
sidecar_rules = sidecar['rules']
sidecar_texts = [r['text'] for r in sidecar_rules]

print(f'  pack:                        {PACK.name}')
print(f'  canonical extractor, bodies: {len(body_rules)} rules')
print(f'  canonical extractor, injected:{len(injected_rules):>3} rules')
print(f'  sidecar:                     {len(sidecar_texts)} rules')
print()

sidecar_norm = {norm(t): t for t in sidecar_texts}
body_norm = {norm(t): t for t in body_rules}
injected_norm = {norm(t): t for t in injected_rules}


def report(label, source_norm, other_norm):
    missing = [t for n, t in source_norm.items() if n not in other_norm]
    print(f'  {label}: {len(missing)}')
    for t in missing:
        print(f'    {t[:110]}')
    print()
    return missing


missing_from_sidecar = report(
    'in the INJECTED text but NOT in the sidecar', injected_norm, sidecar_norm)
missing_from_injected = report(
    'in the SIDECAR but NOT in the injected text', sidecar_norm, injected_norm)
missing_from_sidecar_vs_bodies = report(
    'in the pattern BODIES but NOT in the sidecar', body_norm, sidecar_norm)

# Are there rules in the pattern BODIES that the extractor catches and
# the sidecar misses? That is a sidecar defect. Reported above.
# Are there prohibitions in the bodies that are NOT rules at all -- the
# prose sentences the boundary-blind regex used to count? Listing the
# count shows the gap between "occurrences of the word" and "rules".
print('  prohibition-word occurrences in the raw pattern bodies:')
for f in sorted((PACK / 'patterns').glob('*.json')):
    if f.name.endswith('.bak'):
        continue
    b = json.loads(f.read_text()).get('body', '')
    upper = len(re.findall(r'(?<![A-Za-z])DO NOT\b', b))
    mixed = len(re.findall(r'(?<![A-Za-z])Do not\b', b))
    lower = len(re.findall(r'(?<![A-Za-z])do not\b', b))
    if upper or mixed or lower:
        total = upper + mixed + lower
        ruled = len(find_rules(b))
        print(f'    {f.name:<32} "DO NOT" x{upper:<3} "Do not" x{mixed:<3} '
              f'"do not" x{lower:<3} -> {ruled} actual rule(s)')

print()
ok = not (missing_from_sidecar or missing_from_injected
          or missing_from_sidecar_vs_bodies)
if ok:
    print('  PASS: the sidecar and the injected text state the same rules.')
else:
    print('  FAIL: the sidecar and the injected text disagree.')
sys.exit(0 if ok else 1)
