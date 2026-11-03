"""Does num_ctx change the token count? i.e. was the pack truncated?"""
import json
import subprocess
from pathlib import Path

SYN = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis')
PACK = SYN / 'packs' / 'creative-prose'

out = subprocess.run(
    ['node', '-e',
     "const {SyntaxisRuntime}=require(process.argv[1]);"
     "process.stdout.write(new SyntaxisRuntime(process.argv[2]).load().inject());",
     str(SYN / 'runtime' / 'js' / 'syntaxis-runtime'), str(PACK)],
    capture_output=True, text=True, timeout=120)
injected = out.stdout
print(f'  pack chars: {len(injected)}')

PROMPT = 'Write a short scene in which something goes wrong.'


def ask(num_ctx):
    payload = {
        'model': 'qwen2.5-coder:32b',
        'messages': [
            {'role': 'system', 'content': injected},
            {'role': 'user', 'content': PROMPT},
        ],
        'stream': False,
        'options': {'temperature': 0.7, 'num_ctx': num_ctx, 'seed': 42, 'num_predict': 2},
    }
    proc = subprocess.run(['curl', '-s', '-m', '600', '-X', 'POST',
                           'http://localhost:11434/api/chat',
                           '-d', json.dumps(payload)],
                          capture_output=True, text=True, timeout=640)
    try:
        d = json.loads(proc.stdout)
    except Exception:
        return None, proc.stdout[:200]
    return d.get('prompt_eval_count'), None


print()
print('  prompt_eval_count at each num_ctx:')
for nc in (8192, 16384, 32768):
    count, err = ask(nc)
    if count is None:
        print(f'    num_ctx={nc:<6} FAILED {err}')
    else:
        print(f'    num_ctx={nc:<6} prompt_eval_count={count}')
