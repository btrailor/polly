import json
from pathlib import Path

p = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis/packs/creative-prose/validation.json')
cfg = json.loads(p.read_text())

# Each prompt declares a target word count in its own text. The cap is
# derived from that so BOTH arms are held to the same length and the
# comparison is fair by construction.
#
# English prose runs ~0.75 words per token; headroom of ~25% lets the
# model reach its target without being truncated mid-sentence.
CAPS = {1: 400, 2: 550, 3: 700}

for i, prompt in enumerate(cfg['prompts'], 1):
    cap = CAPS.get(i)
    if cap:
        prompt['numPredict'] = cap
        prompt['targetWords'] = {1: 250, 2: 350, 3: 450}[i]

p.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + '\n')

print('  per-prompt caps added:')
for prompt in cfg['prompts']:
    print(f"    {prompt['label'][:45]:<45} numPredict={prompt.get('numPredict')} "
          f"targetWords={prompt.get('targetWords')}")
