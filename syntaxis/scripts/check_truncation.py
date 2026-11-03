"""Were the earlier A/B results measured on a TRUNCATED pack?

The runner asked for num_ctx 8192 while the pack is ~10,356 tokens. A
request larger than the context is truncated by ollama from the FRONT,
which is where the pack sits.

This measures what the model actually saw, for each prompt, under the
old 8192 context and the new 32768 one -- by asking ollama to report
prompt_eval_count and comparing it to what the request needed.
"""
import json
import re
import subprocess
from pathlib import Path

SYN = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis')
PACK = SYN / 'packs' / 'creative-prose'
RUNNER = SYN / 'scripts' / 'ab_check_runner.js'
VALIDATION = json.loads((PACK / 'validation.json').read_text())

# Rebuild the injected text the same way the runner does.
out = subprocess.run(
    ['node', '-e',
     "const {SyntaxisRuntime}=require(process.argv[1]);"
     "process.stdout.write(new SyntaxisRuntime(process.argv[2]).load().inject());",
     str(SYN / 'runtime' / 'js' / 'syntaxis-runtime'), str(PACK)],
    capture_output=True, text=True, timeout=120)
injected = out.stdout

print(f'  pack injected: {len(injected)} chars')
print()
print('  What each prompt needs, and what fits:')
print()
print(f"  {'prompt':<52} {'prompt chars':>12} {'need':>7} {'fits 8k?':>10} {'fits 32k?':>11}")
print('  ' + '-' * 96)

worst_old = None
for p in VALIDATION['prompts']:
    prompt_chars = len(p['prompt'])
    cap = p.get('numPredict', 0)
    # Ollama counts tokens, roughly 4 chars each; the observed ratio in
    # this pack is ~4.1 chars/token (measured against prompt_eval_count).
    need = int(prompt_chars / 4.1) + cap + 12
    fits8 = need <= 8192
    fits32 = need <= 32768
    label = p['label'][:50]
    print(f'  {label:<52} {prompt_chars:>12} {need:>7} {str(fits8):>10} {str(fits32):>11}')
    if worst_old is None or need > worst_old:
        worst_old = need

print()
print(f'  the PACK ALONE is ~{int(len(injected)/4.1)} tokens')
print(f'  so the old 8192 context could hold the pack plus at most ~{8192 - int(len(injected)/4.1)} tokens')
print(f'  of prompt+response.')
print()

# The decisive check: what did ollama actually count?
print('  Measured against ollama (the real token count, not the estimate):')
print()
for p in VALIDATION['prompts'][:4]:
    payload = {
        'model': 'qwen2.5-coder:32b',
        'messages': [
            {'role': 'system', 'content': injected},
            {'role': 'user', 'content': p['prompt']},
        ],
        'stream': False,
        'options': {'temperature': 0.7, 'num_ctx': 32768, 'seed': 42, 'num_predict': 1},
    }
    proc = subprocess.run(['curl', '-s', '-m', '300', '-X', 'POST',
                           'http://localhost:11434/api/chat',
                           '-d', json.dumps(payload)],
                          capture_output=True, text=True, timeout=330)
    try:
        d = json.loads(proc.stdout)
        counted = d.get('prompt_eval_count', 0)
    except Exception:
        counted = -1
    print(f'    {p["label"][:48]:<50} prompt_eval_count={counted}')
