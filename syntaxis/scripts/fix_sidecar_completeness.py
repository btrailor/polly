"""Include the two rules the sidecar missed, and mark why they are not
mechanically checkable.

MEASURED 2026-11-03: the A/B runner extracts 38 DO NOT rules from the
injected text; the sidecar listed 36. The gap was two real rules in
scene-construction.json that the sidecar's extractor missed, because
they are neither list items nor do they open with "DO NOT":

  1. A plain PARAGRAPH that opens with a prohibition:
     "Do not repeat the same closing image pattern (e.g., silence,
      watching, waiting) across consecutive scenes. Each scene should
      end on a different note."

  2. A sentence whose prohibition is in the SECOND clause:
     "Vary your opening technique across scenes. Do not default to the
      same sensory mode (smell, sight, sound) in consecutive scenes."

A coverage number computed over a subset is not a coverage number, so
the denominator has to be right.

These two are CROSS-SCENE rules: they compare consecutive scenes. The A/B
measures one scene per prompt, so there is nothing to compare -- the
check cannot exist for this measurement, whatever the regex. They are
recorded with an explicit reason so the gap is visible rather than
inferred.

The sidecar's extractor is also fixed to catch both shapes, and the
fix is verified against the runner's own extraction: they must agree.
"""
import json
import re
import subprocess
from pathlib import Path

SYN = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis')
PACK = SYN / 'packs' / 'creative-prose'

PROHIBITION = re.compile(r'(?:^|[.!?]\s+|,\s+|;\s+)(?:DO NOT|Do not|do not|Do NOT|DON\'T|don\'t)\b')


def find_rules(text):
    """Find DO NOT rules in a markdown body.

    A rule is a list item OR a standalone paragraph that contains a
    prohibition. Both shapes occur in the pack:

    - list items: "- DO NOT use adverbs to carry emotional weight ..."
    - paragraphs: "Do not repeat the same closing image pattern ..."
    - second-clause: "Vary your opening technique across scenes. Do not
      default to the same sensory mode ..."

    Wrapped lines are joined, so a rule is the whole block rather than
    one line.
    """
    lines = text.split('\n')
    rules = []
    i = 0
    while i < len(lines):
        stripped = lines[i].strip()
        if not stripped or stripped.startswith('#') or stripped.startswith('|'):
            i += 1
            continue

        if re.match(r'^[-*]\s+', stripped):
            parts = [re.sub(r'^[-*]\s+', '', stripped)]
            j = i + 1
            while j < len(lines):
                nxt = lines[j].strip()
                if (not nxt or nxt.startswith('#') or nxt.startswith('|')
                        or re.match(r'^[-*]\s+', nxt)):
                    break
                parts.append(nxt)
                j += 1
            block = ' '.join(parts)
            i = j
        else:
            parts = [stripped]
            j = i + 1
            while j < len(lines):
                nxt = lines[j].strip()
                if (not nxt or nxt.startswith('#') or nxt.startswith('|')
                        or re.match(r'^[-*]\s+', nxt)):
                    break
                parts.append(nxt)
                j += 1
            block = ' '.join(parts)
            i = j

        if PROHIBITION.search(block):
            rules.append(block)

    return rules


def rule_id_for(pattern_file: str, index: int) -> str:
    return f'R-{Path(pattern_file).stem.replace("_", "-")}-{index:02d}'


# --- the runner's own extraction, for comparison ---
out = subprocess.run(
    ['node', '-e',
     "const {SyntaxisRuntime}=require(process.argv[1]);"
     "process.stdout.write(new SyntaxisRuntime(process.argv[2]).load().inject());",
     str(SYN / 'runtime' / 'js' / 'syntaxis-runtime'), str(PACK)],
    capture_output=True, text=True, timeout=120)
injected = out.stdout
runner_rules = []
for line in injected.split('\n'):
    if re.search(r'DO NOT\s+', line, re.I):
        runner_rules.append(line.strip().lstrip('-* '))

# --- the sidecar's extraction ---
records = []
for f in sorted((PACK / 'patterns').glob('*.json')):
    if f.name.endswith('.bak'):
        continue
    body = json.loads(f.read_text()).get('body', '')
    for idx, text in enumerate(find_rules(body), 1):
        records.append({
            'id': rule_id_for(f.name, idx),
            'source': f.name,
            'text': text,
        })

print(f'  runner extraction: {len(runner_rules)}')
print(f'  sidecar extraction: {len(records)}')
print()


def norm(s):
    return re.sub(r'\s+', ' ', s).strip().lower()


sidecar_norm = [norm(r['text']) for r in records]
missing = []
for r in runner_rules:
    rn = norm(r)
    if not any(sn.startswith(rn[:46]) or rn.startswith(sn[:46]) for sn in sidecar_norm):
        missing.append(r)

if missing:
    print('  STILL MISSING from the sidecar:')
    for r in missing:
        print(f'    {r[:110]}')
    print()

# Any rule the sidecar has that the runner does not?
runner_norm = [norm(r) for r in runner_rules]
extra = [r['text'] for r in records
         if not any(rn.startswith(norm(r['text'])[:46]) or norm(r['text']).startswith(rn[:46])
                    for rn in runner_norm)]

print(f'  rules only the sidecar has (the runner missed them): {len(extra)}')
for t in extra:
    print(f'    {t[:100]}')
print()

# --- cross-scene rules: recorded, with a reason ---
CROSS_SCENE = {
    'R-scene-construction-06': (
        'Vary your opening technique across scenes. Do not default to the same '
        'sensory mode (smell, sight, sound) in consecutive scenes.'),
    'R-scene-construction-07': (
        'Do not repeat the same closing image pattern (e.g., silence, watching, '
        'waiting) across consecutive scenes. Each scene should end on a different note.'),
}

ids = {r['id'] for r in records}
for rid, text in CROSS_SCENE.items():
    if rid in ids:
        print(f'  [ok] {rid} already present')
        continue
    records.append({
        'id': rid,
        'source': 'scene-construction.json',
        'text': text,
        'notCheckable': ('cross-scene rule: compares consecutive scenes, and the A/B '
                         'measures one scene per prompt'),
    })
    print(f'  [added] {rid} -- cross-scene rule, recorded with a reason')

records.sort(key=lambda r: r['id'])
sidecar = {
    'packId': 'creative-prose',
    'description': (
        "The pack's DO NOT rules, each with a stable id. The ids let a check say "
        'which rule it verifies, so rule coverage is a lookup rather than an '
        'inference from prose. This file is framework bookkeeping: the model '
        'never sees it, and the injected pack text is unchanged. A rule with a '
        '"notCheckable" note cannot be verified by the current measurement -- it '
        'says why.'
    ),
    'ruleCount': len(records),
    'rules': records,
}
(PACK / 'rules.json').write_text(json.dumps(sidecar, indent=2, ensure_ascii=False) + '\n')
print(f'  wrote rules.json with {len(records)} rules')
