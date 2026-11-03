"""Fix the pack's self-conflict: its EXAMPLES teach what its RULES forbid.

MEASURED 2026-11-03. The pack trips 7 of its own 11 declared checks.
The prose-style instruction was fixed on 2026-11-03 (the "use 'said' as
the default attribution" / "Whispered over 'said quietly'" / "do not use
adverbs" trio). But that fix changed the INSTRUCTIONS only. The EXAMPLES
were never checked, and they still teach the violation:

  dialogue-craft.json, "Attribution":
    - "she said" — neutral, default.
    - "she said quietly" — volume matters to the scene.      <-- teaches it
    - "she said, not looking at him" — the physical action carries subtext.

  prose-style.json, "Word choice":
    "Whispered" over "said quietly" — but only when the manner IS
    the point.                                                    <-- teaches it

Two examples are concrete; the rule that forbids them is abstract. The
model copies the example. That is why the with-pack arm violates the
adverb rule MORE than the bare arm (3 prompts vs 1) even though the
bare arm was never told the rule at all.

THE FIX: rewrite the examples so they show the ACTION BEAT the pack's
own rule points to ("Put the weight in the verb or in the action beat
instead: 'Stop it,' she said, her jaw tight."). The pack already knows
the right answer -- it states it in the rule. The examples just never
caught up.

Also removes the trailing full stop from the newly-added stock-comparison
rule so it matches the pack's list style.
"""
import json
import re
from pathlib import Path

PACK = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis/packs/creative-prose')


def patch(fname, old, new, label):
    p = PACK / 'patterns' / fname
    d = json.loads(p.read_text())
    body = d['body']
    if old not in body:
        print(f'  [SKIP] {label}: anchor not found')
        return False
    d['body'] = body.replace(old, new, 1)
    p.write_text(json.dumps(d, indent=2, ensure_ascii=False) + '\n')
    print(f'  [fixed] {label}')
    return True


# --- 1. dialogue-craft: the "she said quietly" example ---
patch(
    'dialogue-craft.json',
    """  Use attribution variations only when they add information:
  - "she said" — neutral, default.
  - "she said quietly" — volume matters to the scene.
  - "she said, not looking at him" — the physical action carries subtext.
  - Omit attribution entirely when the speaker is clear from context or when
    the rhythm of rapid exchange benefits from no tags.""",
    """  Use attribution variations only when they add information:
  - "she said" — neutral, default.
  - "she said, not looking at him" — the physical action carries subtext.
  - "she said, and set the cup down too hard" — the action beat carries the
    feeling. This is how you show volume, anger, or urgency: the body does
    the work, not a modifier on the tag.
  - Omit attribution entirely when the speaker is clear from context or when
    the rhythm of rapid exchange benefits from no tags.

  NEVER put a manner adverb on the tag. "She said quietly" and "he said
  angrily" are exactly what the prose-style rule forbids — the pack
  contradicts itself here if it lists them as examples. Put the weight in
  the verb or in the action beat: "Stop it," she said, her jaw tight.""",
    'dialogue-craft attribution examples',
)

# --- 2. prose-style: the "Whispered over said quietly" example ---
patch(
    'prose-style.json',
    """  1. **Prefer the concrete to the abstract.** "Shattered" over "broken."
     "Whispered" over "said quietly" — but only when the manner IS the
     point. If you are reaching for a mannered verb to colour an
     otherwise neutral line, that is the adverb problem wearing a
     different hat: use a plain verb and an action beat instead.""",
    """  1. **Prefer the concrete to the abstract.** "Shattered" over "broken."
     A strong VERB carries the manner on its own: "she whispered" over
     "she said quietly" — but never a manner ADVERB on a speech tag. If
     you are reaching for a mannered adverb to colour an otherwise
     neutral line, that is the adverb problem wearing a different hat:
     use a plain verb and an action beat instead. "Stop it," she said, her
     jaw tight. The manner is in the action, not in the tag.""",
    'prose-style word-choice example',
)

# --- 3. the stock-comparison rule: match the pack's list style ---
patch(
    'prose-style.json',
    "- DO NOT reach for a stock comparison or phrase where a concrete detail would do.\n",
    "- DO NOT reach for a stock comparison or phrase where a concrete detail\n  would do.\n",
    'stock-comparison rule formatting',
)
