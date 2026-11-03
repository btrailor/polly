"""Review each remaining 'teaches it' hit and judge it by hand.

The self-consistency checker flags a hit as a problem when it is not
inside a prohibition. That is a SCREEN, not a verdict -- some patterns
are too broad to distinguish an example from prose that merely shares a
word. This prints each hit with enough context to judge it.
"""
import json
import re
import subprocess
from pathlib import Path

SYN = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis')
PACK = SYN / 'packs' / 'creative-prose'
REPORTS = SYN / 'reports'

cfg = json.loads((PACK / 'validation.json').read_text())

# Pull the injected text the same way the checker does.
out = subprocess.run(
    ['node', '-e',
     "const {SyntaxisRuntime}=require(process.argv[1]);"
     "process.stdout.write(new SyntaxisRuntime(process.argv[2]).load().inject());",
     str(SYN / 'runtime' / 'js' / 'syntaxis-runtime'), str(PACK)],
    capture_output=True, text=True, timeout=120)
injected = out.stdout


def flags(c):
    f = c.get('flags', 'gi') or 'gi'
    v = 0
    if 'i' in f: v |= re.I
    if 'm' in f: v |= re.M
    if 's' in f: v |= re.S
    return v


def classify(text, index):
    line_start = text.rfind('\n', 0, index) + 1
    line = text[line_start:index]
    if re.match(r'^\s*[-*]\s+', line):
        end = text.find('\n', line_start)
        end = len(text) if end == -1 else end
        block = text[line_start:end]
        cursor = end
        while cursor < len(text):
            nxt_end = text.find('\n', cursor + 1)
            nxt = text[cursor + 1:len(text) if nxt_end == -1 else nxt_end]
            if not nxt.strip() or re.match(r'^\s*[-*#]', nxt):
                break
            block += ' ' + nxt.strip()
            cursor = len(text) if nxt_end == -1 else nxt_end
        if re.match(r'^\s*[-*]\s*(\*\*)?do not\b', block.lower()):
            return True, block
        return False, block
    p_start = text.rfind('\n\n', 0, index)
    p_start = 0 if p_start == -1 else p_start + 2
    p_end = text.find('\n\n', index)
    p_end = len(text) if p_end == -1 else p_end
    return False, text[p_start:p_end]


print('  Each remaining affirmative hit, with its block:\n')
for c in cfg['checks']:
    if not c.get('pattern'):
        continue
    try:
        rx = re.compile(c['pattern'], flags(c))
    except re.error as e:
        print(f'  [bad pattern] {c.get("ruleId")}: {e}')
        continue
    for m in rx.finditer(injected):
        negated, block = classify(injected, m.start())
        if negated:
            continue
        print(f'  --- {c.get("ruleId")}  match={m.group(0)!r}')
        print(f'      rule: {c.get("rule", "")[:90]}')
        print(f'      block: {" ".join(block.split())[:190]}')
        print()
