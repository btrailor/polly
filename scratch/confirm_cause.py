import re
from pathlib import Path

report = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis/reports/creative-prose-ab-validation-2026-11-03.md')
lines = report.read_text().split('\n')


def output(start_line, end_line):
    out = []
    inside = False
    for i in range(start_line - 1, min(end_line, len(lines))):
        l = lines[i]
        if l.strip().startswith('```'):
            if not inside:
                inside = True
                continue
            break
        if inside:
            out.append(l)
    return '\n'.join(out)


A2 = output(126, 186)
B2 = output(195, 226)

# The mechanism: the pack says "use 'said' as the default attribution. It is
# invisible." The model obeys "use said" but then adds a modifier to say
# HOW it was said -- because a bare "said" loses the emotional colour the
# scene needs. The rule tells it to prefer 'said' but never tells it that
# the emotion belongs in the DIALOGUE and the ACTION, not in the tag.
#
# Count: dialogue tags with a -ly modifier, vs bare 'said'.

def tag_stats(text):
    with_mod = re.findall(r'\b(said|replied|asked|answered|shouted|whispered|murmured)\s+\w+ly\b', text, re.I)
    bare = re.findall(r'\b(said|replied|asked)\b(?!\s+\w+ly)', text, re.I)
    all_ly = re.findall(r'\b[A-Za-z]+ly\b', text)
    return with_mod, bare, all_ly

for label, text in (('RUN A (with pack)', A2), ('RUN B (bare)', B2)):
    wm, bare, all_ly = tag_stats(text)
    print(f'  {label}:')
    print(f'    dialogue tag + -ly modifier : {len(wm)}  {wm}')
    print(f'    bare said/replied/asked    : {len(bare)}')
    print(f'    total -ly words            : {len(all_ly)}')
    print()

# The two distinctive adverbs the pack's own rule names:
# "Whispered" over "said quietly" (word choice) and the DO NOT on adverbs.
print('=== is the pack recommending the adverbs it forbids? ===')
print('  prose-style word choice: "Whispered" over "said quietly."')
print('  -> a model following that advice ADDS an adverb to the tag.')
print()
print('=== the pack also says "use said as the default attribution. It is invisible." ===')
print('  -> "invisible" invites the model to strip the tag down, and then to')
print('     compensate by adding the adverb back.')
