"""Census the inference cost of every conductor action.

Answers two different questions about each action, because conflating them is
the main design trap in this area:

  - FLOW AXIS: does the *flow* consult a model to produce a value?
  - COST AXIS:  does the step's *command* cause inference internally?

A step can be `script` on the flow axis and still be the most expensive step
in the pipeline, because its command calls a model on its own.

Path-aware, not file-level grep: `worldbuild.py` defines `generate_content()`
but its `--list-domains` path returns before that is reachable.

Usage:
    python3 census_costs.py
"""
import json
import re
from pathlib import Path

CONDUCTOR = Path(__file__).resolve().parent
LOOM = Path.home() / '.openclaw/workspace/projects/the-loom/scripts'
STORY = CONDUCTOR / 'domains' / 'story-idea' / 'helpers'

GEN = re.compile(r'/v1/chat/completions')
EMB = re.compile(r'/v1/embeddings')


def find_script(fname):
    for base in (LOOM, STORY, CONDUCTOR / 'domains' / 'story-idea'):
        p = base / fname
        if p.exists():
            return p
    return None


def internal_inference(execute, fname, path):
    """Path-aware: check the actual call path, not just the file."""
    if fname is None:
        return 'none'
    # worldbuild.py --list-domains prints keys and returns 0 (worldbuild.py:816-821)
    # BEFORE generate_content() is reachable (:747). Special-case it.
    if fname == 'worldbuild.py' and '--list-domains' in execute:
        return 'none'
    if path is None:
        return 'none'
    txt = path.read_text(errors='replace')
    if GEN.search(txt):
        return 'generative'
    if EMB.search(txt):
        return 'embed'
    return 'none'


rows = []
for dom in ['loom', 'story-idea', 'norns']:
    m = json.loads((CONDUCTOR / 'domains' / dom / 'manifest.json').read_text())
    for a in m['actions']:
        if a['id'] == 'done':
            continue
        exe = a.get('execute', '')
        mm = re.search(r'([\w\-.]+\.py)', exe)
        fname = mm.group(1) if mm else None
        path = find_script(fname) if fname else None
        rows.append({
            'domain': dom, 'action': a['id'],
            'script': fname or '(inline)',
            'internal': internal_inference(exe, fname, path),
        })

print(f"{'domain':<11} {'action':<20} {'script':<24} internal")
print("-" * 76)
for r in rows:
    print(f"{r['domain']:<11} {r['action']:<20} {r['script']:<24} {r['internal']}")

from collections import Counter
c = Counter(r['internal'] for r in rows)
print()
print("INTERNAL INFERENCE (what the step's script costs):")
for k in ('none', 'embed', 'generative'):
    print(f"  {k:<12} {c.get(k, 0)}")
print(f"  {'TOTAL':<12} {sum(c.values())}")
print()
no_gen = c.get('none', 0) + c.get('embed', 0)
print(f"steps costing NO generative model: {no_gen} of {sum(c.values())}")
print(f"steps costing generative inference: {c.get('generative', 0)}")
print(f"steps costing embedding inference : {c.get('embed', 0)}")
print()
print("=== Does the generative script let the CALLER choose the model? ===")
for script, label in (('scene-dispatcher.py', 'loom.generate_scene / revise_scene'),
                       ('revision-pipeline.py', 'loom.revise_quality'),
                       ('worldbuild.py', 'story-idea.build_world_domain'),
                       ('idea-init.py', 'story-idea.capture_idea')):
    p = find_script(script)
    if not p:
        print(f"  {script:<24} NOT FOUND")
        continue
    txt = p.read_text(errors='replace')
    # Look for ANY add_argument that declares a model override. A script may
    # expose more than one (revision-pipeline.py has --analysis-model and
    # --revision-model), so match them all rather than just --model.
    flags = re.findall(r'add_argument\(\s*"(--[a-z-]*model[a-z-]*)"', txt)
    if not flags:
        flags = re.findall(r'add_argument\(\s*"(--model)"', txt)
    hardcoded = [l.strip() for l in txt.splitlines()
                 if re.match(r'\s*(GEN_MODEL|OLLAMA_MODEL|GEN_MODEL_NAME)\s*=', l)]
    flag_str = ', '.join(flags) if flags else ''
    print(f"  {script:<24} model flag: {'YES' if flags else 'NO '}"
          f"{'  (' + flag_str + ')' if flag_str else ''}")
    for h in hardcoded:
        print(f"      {h}")
