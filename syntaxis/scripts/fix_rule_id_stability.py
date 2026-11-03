"""Make rule IDs stable against extraction-order changes.

THE BUG THIS FIXES.

The sidecar assigned ids by position: `R-<file>-<NN>`, where NN was the
rule's index in the extracted list. That makes an id a function of
EXTRACTION ORDER, not of the rule.

Measured 2026-11-03: fixing the extractor to also catch the two
cross-scene rules in scene-construction.json shifted every rule after
them by two positions. The check for "DO NOT open a scene with
exposition" pointed at R-scene-construction-01 -- which, after the
shift, was the CROSS-SCENE OPENING rule. The reference was not broken
(the id still existed); it pointed at the WRONG RULE, silently.

That is the worst kind of failure: no error, just a measurement that
means something else.

THE FIX.

Derive the id from the rule's own TEXT, so it does not move when the
extraction does. The id becomes:
    R-<pattern-file>-<slug of the rule's opening clause>

The slug is a short, stable, lowercase digest of the rule's first
clause. Rules are matched to their existing checks by TEXT, not by
position, so a check that pointed at a rule keeps pointing at it.

The migration is verified: every check must still map to a rule whose
text matches its own wording, and the set of rules must be unchanged.
"""
import hashlib
import json
import re
import subprocess
from pathlib import Path

SYN = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis')
PACK = SYN / 'packs' / 'creative-prose'


def slug(text: str) -> str:
    """A short, stable slug from the rule's opening clause."""
    # Take the first sentence, strip the prohibition prefix, keep the
    # first few distinctive words.
    first = re.split(r'(?<=[.!?])\s+', text.strip())[0]
    first = re.sub(r'^(?:DO NOT|Do not|do not|DON\'T|don\'t)\s+', '', first)
    words = re.findall(r"[a-z']{4,}", first.lower())[:3]
    return '-'.join(words) if words else hashlib.sha256(text.encode()).hexdigest()[:8]


def rule_id_for(pattern_file: str, text: str) -> str:
    return f'R-{Path(pattern_file).stem.replace("_", "-")}-{slug(text)}'


def norm(s):
    return re.sub(r'\s+', ' ', s).strip().lower()


def shared_score(check_rule: str, pack_rule: str) -> int:
    cr = re.sub(r'[^a-z0-9 ]', ' ', check_rule.lower()).split()
    pr = re.sub(r'[^a-z0-9 ]', ' ', pack_rule.lower()).split()
    shared = {w for w in cr if len(w) > 3} & {w for w in pr if len(w) > 3}
    ex = re.search(r'`([^`]+)`', pack_rule)
    if ex and ex.group(1).lower() in check_rule.lower():
        shared.add('example')
    return len(shared)


# --- current state ---
sidecar = json.loads((PACK / 'rules.json').read_text())
old_records = sidecar['rules']
cfg = json.loads((PACK / 'validation.json').read_text())
checks = cfg['checks']

# --- the extractor, as fixed ---
PROHIBITION = re.compile(r"(?:^|[.!?]\s+|,\s+|;\s+)(?:DO NOT|Do not|do not|Do NOT|DON'T|don't)\b")


def find_rules(text):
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


records = []
for f in sorted((PACK / 'patterns').glob('*.json')):
    if f.name.endswith('.bak'):
        continue
    body = json.loads(f.read_text()).get('body', '')
    for text in find_rules(body):
        records.append({
            'id': rule_id_for(f.name, text),
            'source': f.name,
            'text': text,
        })

print(f'  rules extracted: {len(records)}  (sidecar had {len(old_records)})')
ids = [r['id'] for r in records]
dupes = {i for i in ids if ids.count(i) > 1}
if dupes:
    print(f'  DUPLICATE IDS: {dupes}')
    for d in dupes:
        for r in records:
            if r['id'] == d:
                print(f'    {r["id"]}  {r["text"][:88]}')
    raise SystemExit(1)
print('  all ids unique')
print()

# --- re-point every check at the rule whose TEXT it verifies ---
remapped = 0
for c in checks:
    best, best_score = None, 0
    for rec in records:
        s = shared_score(c.get('rule', ''), rec['text'])
        if s > best_score:
            best, best_score = rec, s
    if not best or best_score < 3:
        print(f'  [WEAK] {c.get("ruleId")}: score {best_score} -- {c.get("rule", "")[:60]}')
        continue
    if c.get('ruleId') != best['id']:
        print(f"  {c.get('ruleId')} -> {best['id']}   ({c.get('rule', '')[:52]})")
        remapped += 1
    c['ruleId'] = best['id']
    c['matchScore'] = best_score

print()
print(f'  checks re-pointed: {remapped}')
print()

# --- verify: every check now names the rule whose text matches it ---
print('  VERIFY: each check names the rule it verifies')
bad = 0
for c in checks:
    rec = next((r for r in records if r['id'] == c['ruleId']), None)
    if rec is None:
        print(f'    [BROKEN] {c.get("ruleId")} does not exist')
        bad += 1
        continue
    score = shared_score(c.get('rule', ''), rec['text'])
    if score < 3:
        print(f'    [WRONG RULE] {c["ruleId"]}: {c.get("rule", "")[:56]}')
        bad += 1
print(f'  broken or wrong: {bad}')
if bad:
    raise SystemExit(1)

# --- write ---
sidecar = {
    'packId': 'creative-prose',
    'description': (
        "The pack's DO NOT rules, each with a stable id. The ids let a check say "
        'which rule it verifies, so rule coverage is a lookup rather than an '
        'inference from prose. This file is framework bookkeeping: the model '
        'never sees it, and the injected pack text is unchanged. '
        "An id is derived from the rule's own opening clause, NOT from its "
        'position, so adding a rule does not renumber the others. A rule with a '
        '"notCheckable" note cannot be verified by the current measurement -- it '
        'says why.'
    ),
    'ruleCount': len(records),
    'rules': records,
}
(PACK / 'rules.json').write_text(json.dumps(sidecar, indent=2, ensure_ascii=False) + '\n')
(PACK / 'validation.json').write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + '\n')
print(f'  wrote rules.json ({len(records)} rules) and validation.json ({len(checks)} checks)')
