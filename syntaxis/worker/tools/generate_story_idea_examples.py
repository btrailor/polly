#!/usr/bin/env python3
"""
Generate synthetic training examples for the Syntaxis Worker: story-idea domain.

The worker learns to perform actual generation tasks for story-idea workflows:
  - turn raw premises into structured premise briefs
  - write world-bible domain entries
  - outline story-structure beats
  - revise premises and elevate stakes
"""

import argparse
import json
import random
import textwrap
from pathlib import Path

random.seed(42)

DEFAULT_COUNT = 55

IDEAS = [
    ("A clockmaker discovers that the town's church clock controls the flow of time, and someone is tampering with it.", "The Clockmaker's Secret", "the-clockmakers-secret"),
    ("Two rival cartographers chart a continent that rearranges itself every full moon.", "Mapmakers of the Shifting Land", "mapmakers-of-the-shifting-land"),
    ("A retired assassin opens a tea shop; her former employer wants her back for one last job.", "The Tea House Contract", "the-tea-house-contract"),
    ("A lighthouse keeper receives radio signals from a ship that sank twenty years ago.", "The Lighthouse Frequency", "the-lighthouse-frequency"),
    ("A city where memories can be mortgaged starts calling in its debts.", "The Memory Exchange", "the-memory-exchange"),
    ("An archivist finds a book that writes itself based on the reader's regrets.", "The Registrum", "the-registrum"),
    ("A messenger can only deliver letters that have not yet been written.", "The Unwritten Post", "the-unwritten-post"),
    ("A blacksmith forges swords from fallen stars; each blade curses its wielder with a different virtue.", "Starfall Smithy", "starfall-smithy"),
    ("A composer writes a symphony that makes anyone who hears it weep for a lost love they never had.", "The False Lover's Suite", "the-false-lovers-suite"),
    ("A mortician realizes the dead are trying to vote in the next election.", "The Quiet Constituency", "the-quiet-constituency"),
]

WORLD_DOMAINS = [
    ("genre", "Genre conventions and tonal promises"),
    ("geography", "Landscapes, climates, and places of power"),
    ("societies", "Factions, classes, and governance"),
    ("culture", "Languages, customs, arts, and taboos"),
    ("history", "Wars, treaties, catastrophes, and golden ages"),
    ("myth", "Legends, prophecies, and creation stories"),
    ("religion", "Gods, rituals, heresies, and afterlives"),
    ("magic", "Systems, costs, limits, and sources of power"),
    ("technology", "Tools, transport, and material constraints"),
    ("collapse", "How the world fails or is failing"),
    ("tropes", "Expected patterns and how to subvert them"),
]

STORY_BEATS = [
    ("hook", "the opening image or question that arrests the reader"),
    ("inciting", "the event that disrupts the protagonist's stable world"),
    ("first_plot_point", "the point of no return where the protagonist commits"),
    ("midpoint", "the false victory or revelation that recontextualizes the story"),
    ("climax", "the final confrontation that tests the protagonist's transformation"),
    ("resolution", "the new equilibrium and emotional payoff"),
]


def story_system_prompt(task: str) -> str:
    return textwrap.dedent(f"""\
        You are a story-development assistant for the story-idea pipeline in Syntaxis.
        Task: {task}
        Rules:
        1. Keep prose clear, specific, and immediately useful for later Loom drafting.
        2. Use concise Markdown sections and bullet lists.
        3. For premise briefs, include logline, central conflict, stakes, and possible opening.
        4. For world-bible entries, ground details in the specific premise rather than generic fantasy tropes.
        5. For story beats, state the narrative function and give one concrete scene idea.
    """)


def make_example(domain: str, task: str, system: str, user: str, assistant: str,
                 source: str = "synthetic", project: str | None = None) -> dict:
    return {
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
            {"role": "assistant", "content": assistant},
        ],
        "metadata": {
            "domain": domain,
            "task": task,
            "source": source,
            "project": project,
            "id": f"story-idea-{domain}-{task}-{random.getrandbits(32):08x}",
        },
    }


def capture_idea_example() -> dict:
    premise, title, slug = random.choice(IDEAS)
    system = story_system_prompt("capture a story idea as a premise brief")
    user = textwrap.dedent(f"""\
        Capture the following story idea as a structured premise brief.

        Idea: {premise}
        Suggested title: {title}
        Slug: {slug}
        Form: novel
    """)
    assistant = textwrap.dedent(f"""\
        # {title}

        **Slug:** {slug}
        **Form:** novel

        ## Logline
        {premise}

        ## Central conflict
        The protagonist must act before an external force completes a transformation that will erase the old order, while their own safety depends on remaining invisible.

        ## Stakes
        Personal: the protagonist's livelihood and closest relationships.
        Public: the community's shared memory or survival.

        ## Possible opening
        A small, precise image that establishes the protagonist's ordinary skill and the first sign that the rule they rely on is bending.

        ## Tags
        {random.choice(['mystery', 'fantasy', 'literary', 'speculative'])}, {random.choice(['magic', 'memory', 'time', 'identity'])}
    """)
    return make_example("story-idea", "capture_idea", system, user, assistant, project=slug)


def build_world_domain_example() -> dict:
    premise, title, slug = random.choice(IDEAS)
    domain, domain_desc = random.choice(WORLD_DOMAINS)
    system = story_system_prompt("write a world-bible domain entry")
    user = textwrap.dedent(f"""\
        Story: {title} ({slug})
        Premise: {premise}
        World-bible domain: {domain}
        Domain purpose: {domain_desc}

        Write the world-bible entry for `{domain}`. Two to four short sections, grounded in the premise.
    """)
    assistant = textwrap.dedent(f"""\
        ## {domain.capitalize()}

        ### Overview
        {domain_desc}. In *{title}*, this domain shapes how characters make choices under pressure and what resources they believe they can trust.

        ### Key detail
        {random.choice([
            "A single artifact or location is treated as both sacred and dangerous.",
            "Social rules here are enforced by rumor rather than law.",
            "The system is visibly fraying: old answers work less well each year.",
            "Power is tied to a sensory skill that takes years to develop and seconds to lose."
        ])}

        ### Implications for the story
        - The protagonist's expertise in this domain is what gets them noticed.
        - An antagonist controls the choke point the protagonist needs to pass.
        - A taboo in this domain creates the central moral choice of the second act.
    """)
    return make_example("story-idea", "build_world_domain", system, user, assistant, project=slug)


def story_structure_beat_example() -> dict:
    premise, title, slug = random.choice(IDEAS)
    beat, beat_desc = random.choice(STORY_BEATS)
    system = story_system_prompt("write a story-structure beat")
    user = textwrap.dedent(f"""\
        Story: {title} ({slug})
        Premise: {premise}
        Beat: {beat}
        Beat function: {beat_desc}

        Give a concrete scene idea for this beat.
    """)
    assistant = textwrap.dedent(f"""\
        **Beat:** {beat}
        **Function:** {beat_desc}

        **Scene idea for *{title}*:**

        The protagonist is in the place they thought was safest. A small object—one they have handled a hundred times—behaves in a way that should be impossible. Instead of calling for help, they test it twice more, confirming the rule they trusted is broken.

        **Outcome:** By the end of the scene the protagonist has made an irreversible choice: hide the anomaly or expose it.
    """)
    return make_example("story-idea", "write_structure_beat", system, user, assistant, project=slug)


def revise_premise_example() -> dict:
    premise, title, slug = random.choice(IDEAS)
    notes = random.choice([
        "raise the personal stakes so the protagonist has something concrete to lose in the first chapter",
        "make the antagonist's motivation sympathetic, not purely evil",
        "add a ticking clock that forces decisions before the midpoint",
        "sharpen the opening image so it contains the story's central metaphor",
    ])
    system = story_system_prompt("revise a premise brief")
    user = textwrap.dedent(f"""\
        Revise the following premise brief.

        Original: {premise}
        Revision note: {notes}
    """)
    assistant = textwrap.dedent(f"""\
        # {title} (revised)

        ## Revised logline
        {premise} Now the protagonist has only days to act, and the first person they suspect is the one they most need to trust.

        ## What changed
        - Added a ticking clock that forces decisions before the midpoint.
        - Gave the antagonist a sympathetic motive: they are trying to save someone the protagonist also loves.
        - Tied the opening image to the central metaphor so the first scene reframes the final one.

        ## New stakes
        If the protagonist succeeds, they keep the community intact but lose their mentor's faith. If they fail, the community survives but the protagonist can no longer live in it.
    """)
    return make_example("story-idea", "revise_premise", system, user, assistant, project=slug)


def list_world_domains_example() -> dict:
    premise, title, slug = random.choice(IDEAS)
    system = story_system_prompt("list world-bible domains")
    user = textwrap.dedent(f"""\
        Story: {title} ({slug})
        What world-bible domains should be built first? List the top five in priority order with one-sentence justifications.
    """)
    domains = random.sample(WORLD_DOMAINS, k=5)
    lines = "\n".join(f"{i+1}. **{d}** — {desc.split(' and ')[0]}." for i, (d, desc) in enumerate(domains))
    assistant = textwrap.dedent(f"""\
        ## Priority world-bible domains for *{title}*

        {lines}

        Start with whichever domain creates the most immediate obstacles for the protagonist; the others can be filled in as beats demand them.
    """)
    return make_example("story-idea", "list_world_domains", system, user, assistant, project=slug)


GENERATORS = [
    capture_idea_example,
    build_world_domain_example,
    story_structure_beat_example,
    revise_premise_example,
    list_world_domains_example,
]


def generate(count: int) -> list[dict]:
    examples = []
    for i in range(count):
        gen = random.choice(GENERATORS)
        examples.append(gen())
    return examples


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=DEFAULT_COUNT)
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--metadata-json", type=Path, default=None,
                        help="Optional JSON file with story metadata")
    parser.add_argument("--seed", type=int, default=42)
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    random.seed(args.seed)

    if args.metadata_json and not args.metadata_json.exists():
        print(f"WARN: metadata JSON not found: {args.metadata_json}", file=__import__("sys").stderr)

    examples = generate(args.count)

    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("w", encoding="utf-8") as f:
            for ex in examples:
                f.write(json.dumps(ex, ensure_ascii=False) + "\n")
        print(f"Wrote {len(examples)} story-idea examples to {args.out}")
    else:
        for ex in examples:
            print(json.dumps(ex, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
