#!/usr/bin/env python3
"""
Generate synthetic training examples for the Syntaxis Worker: Loom domain.

The worker learns to perform actual generation tasks for The Loom:
  - draft scenes with frontmatter and dramatic structure
  - revise scenes against specific feedback
  - summarize continuity / arc checks
  - produce corpus-style passages from a brief
  - explain or rank corpus matches

Each example is a chat-style JSON object compatible with mlx_lm / Ollama.
"""

import argparse
import json
import random
import textwrap
from pathlib import Path
from typing import Any

random.seed(42)

DEFAULT_COUNT = 60

PROJECTS = [
    ("quarry", "Quarry", 12, 8, 3, ["9", "10", "11"]),
    ("underlight", "Underlight", 24, 18, 5, ["20", "21", "22", "23"]),
    ("foldback", "Fold Back", 6, 4, 1, ["5", "6"]),
    ("the-keep", "The Keep", 9, 7, 2, ["8", "9"]),
    ("silverfall", "Silverfall", 15, 11, 4, ["12", "13", "14", "15"]),
    ("bone-orchard", "Bone Orchard", 8, 5, 2, ["6", "7", "8"]),
    ("echo-district", "Echo District", 10, 7, 3, ["8", "9", "10"]),
    ("haven-lost", "Haven Lost", 20, 14, 6, ["15", "16", "17", "18", "19", "20"]),
]

CHARACTER_POOLS = [
    ["alice", "bram", "cara", "dorian"],
    ["mira", "soren", "ellis", "nora"],
    ["kade", "lyra", "thane", "juno"],
    ["cobalt", "vesper", "harrow", "iris"],
    ["solene", "dax", "rivet", "fenn"],
    ["cassian", "vela", "moth", "pike"],
    ["ember", "orin", "silas", "tess"],
    ["iona", "garrick", "niamh", "boris"],
]

SCENE_SEEDS = [
    {
        "mood": "tense",
        "setting": "a shuttered foundry at night",
        "action": "two characters exchange a dangerous package",
        "sensory": "oil, rust, distant thunder",
    },
    {
        "mood": "melancholy",
        "setting": "an empty train platform in winter",
        "action": "a goodbye that no one finishes",
        "sensory": "snow, iron, stale coffee",
    },
    {
        "mood": "urgent",
        "setting": "a flooded archive below the city",
        "action": "retrieving a single document before the water rises",
        "sensory": "ink, wet stone, failing electric light",
    },
    {
        "mood": "eerie",
        "setting": "a lighthouse keeper's quarters",
        "action": "a radio signal answers before it is sent",
        "sensory": "salt, brass, static",
    },
    {
        "mood": "warm",
        "setting": "a kitchen after a long absence",
        "action": "an apology made while peeling apples",
        "sensory": "cinnamon, woodsmoke, cracked linoleum",
    },
    {
        "mood": "frantic",
        "setting": "a market square at dawn",
        "action": "a chase that ends in a butcher's stall",
        "sensory": "blood oranges, sawdust, animal heat",
    },
]

FEEDBACK_TOPICS = [
    "make the dialogue sharper and cut the exposition",
    "deepen the sensory details and tighten the opening",
    "fix the POV drift in the second half",
    "add more tension before the reversal",
    "reduce the number of dialogue tags",
    "bring the subtext to the surface without stating it outright",
    "shorten the scene by a third while keeping the emotional beat",
    "shift the scene from summary into moment-by-moment action",
]

CORPUS_QUERIES = [
    ("dialogue tags that convey hesitation", "show how characters hesitate"),
    ("sensory details for rain", "describe a rainstorm"),
    ("first-person unreliable narration", "write an unreliable narrator"),
    ("opening hook for a chase scene", "start a chase scene"),
    ("body language for suppressed anger", "show anger without saying it"),
    ("description of a crowded market", "set a scene in a busy market"),
    ("fight scene pacing", "write a fight scene"),
    ("romantic tension subtext", "write a scene with romantic tension"),
    ("grief shown through action", "portray a grieving character"),
    ("magic system exposition", "explain a magic system in prose"),
    ("horror atmosphere", "make a scene feel creepy"),
    ("comic timing in dialogue", "write a witty exchange"),
]


def make_project_info(slug: str, title: str, outline: int, drafted: int, final: int,
                      pending: list[str], chars: list[str], extra: dict | None = None) -> dict:
    scenes = []
    for i in range(1, drafted + 1):
        scenes.append({
            "file": f"scene-{i:02d}.md",
            "scene": i,
            "title": f"{title} scene {i}",
            "status": "final" if i <= final else "draft",
            "pov": random.choice(["protagonist"] + chars[:2]),
            "words": 1800 + i * 50,
        })
    info = {
        "slug": slug,
        "path": f"/Volumes/polly-workspace/vault/Projects/The Loom/Stories/{title}",
        "scenes": scenes,
        "scene_count": len(scenes),
        "outline_scenes": outline,
        "pending_scenes": pending,
        "character_count": len(chars),
        "characters": chars,
        "has_world_bible": True,
        "world_bible_entries": random.randint(12, 45),
    }
    if extra:
        info.update(extra)
    return info


def loom_system_prompt(task: str) -> str:
    return textwrap.dedent(f"""\
        You are a fiction-writing assistant for The Loom, a long-form prose project manager.
        Task: {task}
        Rules:
        1. Write in clean Markdown with YAML frontmatter when generating scenes.
        2. Preserve project slug, scene number, title, POV, and word-count target in frontmatter.
        3. Use sensory detail, subtext, and scene-level structure (inciting beat, rising action, climax, fallout).
        4. Do not summarize the scene or add a separate synopsis unless asked.
        5. Keep prose consistent with the project state and prior scenes described by the user.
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
            "id": f"loom-{domain}-{task}-{random.getrandbits(32):08x}",
        },
    }


def generate_scene_example(project: tuple, chars: list[str]) -> dict:
    slug, title, outline, drafted, final, pending = project
    scene_num = int(pending[0]) if pending else drafted + 1
    seed = random.choice(SCENE_SEEDS)
    prev_scene = next((s for s in reversed(make_project_info(slug, title, outline, drafted, final, pending, chars)["scenes"]) if s["status"] == "final"), None)
    prev_summary = f"Scene {prev_scene['scene']} ended on: {prev_scene['title']}." if prev_scene else "This is the opening scene."

    system = loom_system_prompt("generate a scene draft")
    user = textwrap.dedent(f"""\
        Project: {title} ({slug})
        Scene: {scene_num} of {outline}
        Target words: ~2000
        POV: {random.choice(chars[:2] + ['protagonist'])}
        Prior context: {prev_summary}
        Seed: {seed['mood']} mood; setting: {seed['setting']}; action: {seed['action']}; sensory palette: {seed['sensory']}.

        Draft the scene with YAML frontmatter and body Markdown.
    """)

    assistant = textwrap.dedent(f"""\
        ---
        project: {slug}
        scene: {scene_num}
        title: "{title} scene {scene_num}"
        pov: {random.choice(chars[:2] + ['protagonist'])}
        words: 2000
        status: draft
        ---

        The foundry smelled of {seed['sensory'].split(',')[0].strip()} and old iron. {chars[0].capitalize()} paused at the door, the package pressing against her ribs, and listened to the rain start against the corrugated roof. Somewhere in the dark beyond the lathes, {chars[1]} was waiting.

        [Scene body continues for approximately 2000 words, structured around the inciting beat, rising action, climax, and fallout.]

        She set the package on the bench and stepped back. "Tell {chars[2]} this is the last time," she said. The silence that followed was louder than the thunder.
    """)
    return make_example("loom", "generate_scene", system, user, assistant, project=slug)


def revise_scene_example(project: tuple, chars: list[str]) -> dict:
    slug, title, outline, drafted, final, pending = project
    if drafted < 2:
        return generate_scene_example(project, chars)
    scene = random.randint(2, min(drafted, 5))
    feedback = random.choice(FEEDBACK_TOPICS)
    system = loom_system_prompt("revise a scene against feedback")
    user = textwrap.dedent(f"""\
        Project: {title} ({slug})
        Scene: {scene}
        Feedback: {feedback}
        Existing draft word count: ~1900

        Return the revised scene with updated frontmatter and a brief change note at the end.
    """)
    assistant = textwrap.dedent(f"""\
        ---
        project: {slug}
        scene: {scene}
        title: "{title} scene {scene} (revised)"
        pov: {random.choice(chars[:2])}
        words: 1850
        status: draft
        revision_note: "Applied feedback: {feedback}"
        ---

        [Revised scene body.]

        **Change note:** Cut two paragraphs of exposition in the opening, replaced dialogue tags with action beats, and deepened sensory description in the climax.
    """)
    return make_example("loom", "revise_scene", system, user, assistant, project=slug)


def summarize_continuity_example(project: tuple, chars: list[str]) -> dict:
    slug, title, outline, drafted, final, pending = project
    info = make_project_info(slug, title, outline, drafted, final, pending, chars)
    system = loom_system_prompt("summarize continuity and arc status")
    user = textwrap.dedent(f"""\
        Project: {title} ({slug})
        Scenes: {info['scene_count']} drafted of {outline} outlined
        Finalized: {final}
        Pending: {', '.join(pending) or 'none'}
        Characters: {', '.join(chars)}

        Provide a concise continuity summary: what is consistent, what risks exist, and what to address before the next scene.
    """)
    issues = random.sample([
        f"{chars[0]}'s motivation in scene 2 is not reinforced in scene 4",
        "the weather continuity between scenes 3 and 5 needs checking",
        "a secondary location introduced in scene 1 is never revisited",
        f"{chars[2]} disappears for too many consecutive scenes",
    ], k=random.randint(1, 2))
    issues_text = "\n        - ".join(issues)
    assistant = textwrap.dedent(f"""\
        ## Continuity Summary: {title}

        **Status:** Green with two watchpoints.

        **Consistent:** POV discipline across finalized scenes; character voice in dialogue remains stable; timeline matches outline ordering.

        **Risks:**
        - {issues_text}

        **Recommended before scene {pending[0] if pending else outline + 1}:**
        1. Reinforce {chars[0]}'s stakes in the prior-scene callback.
        2. Verify the location continuity note from scene 1.
    """)
    return make_example("loom", "summarize_continuity", system, user, assistant, project=slug)


def corpus_style_example(_project: tuple, _chars: list[str]) -> dict:
    query, goal = random.choice(CORPUS_QUERIES)
    system = loom_system_prompt("produce a corpus-style passage from a brief")
    user = textwrap.dedent(f"""\
        Corpus query: "{query}"
        Goal: {goal}

        Write a short passage that could serve as an example match from the corpus. 150-250 words, self-contained.
    """)
    assistant = textwrap.dedent(f"""\
        The rain had turned the market into a river of umbrellas. {random.choice(['Mira', 'Cobalt', 'Solene'])} pressed through the crowd, shoulder brushing a fishmonger's stall, and caught the smell of blood oranges and sawdust. Someone shouted behind her—too close. She ducked left, between two canvas awnings, and saw the butcher's block ahead. The chase ended there, in a spray of woodchips and a knife that caught the light before it caught her sleeve.

        [Additional prose to reach ~200 words while demonstrating {query}.]
    """)
    return make_example("loom", "corpus_style_passage", system, user, assistant)


def explain_match_example(_project: tuple, _chars: list[str]) -> dict:
    query, _goal = random.choice(CORPUS_QUERIES)
    system = loom_system_prompt("explain why a corpus passage matches a query")
    user = textwrap.dedent(f"""\
        Query: "{query}"
        Passage: a short excerpt about a market chase ending in a butcher's stall, with sensory details of blood oranges and sawdust.

        Explain why this passage matches the query. Keep it to 3-5 bullets.
    """)
    assistant = textwrap.dedent(f"""\
        **Why this passage matches "{query}":**

        - Uses physical action beats (pressing, ducking, brushing) to advance the scene instead of dialogue tags.
        - Anchors tension in setting details: canvas awnings, butcher's block, knife catching light.
        - Maintains forward momentum through short, rhythmic sentences.
        - Ends on a sensory image (woodchips, light on blade) rather than explanation.
    """)
    return make_example("loom", "explain_corpus_match", system, user, assistant)


GENERATORS = [
    generate_scene_example,
    revise_scene_example,
    summarize_continuity_example,
    corpus_style_example,
    explain_match_example,
]


def generate(count: int) -> list[dict]:
    examples = []
    for i in range(count):
        project, chars = random.choice(list(zip(PROJECTS, CHARACTER_POOLS)))
        gen = random.choice(GENERATORS)
        examples.append(gen(project, chars))
    return examples


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=DEFAULT_COUNT)
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--project-dir", type=Path, default=None,
                        help="Optional path to a Loom project directory (currently used only for metadata context)")
    parser.add_argument("--metadata-json", type=Path, default=None,
                        help="Optional JSON file with project metadata")
    parser.add_argument("--seed", type=int, default=42)
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    random.seed(args.seed)

    # If a metadata JSON is supplied, we could enrich examples; for now we just log it.
    if args.metadata_json:
        if not args.metadata_json.exists():
            print(f"WARN: metadata JSON not found: {args.metadata_json}", file=__import__("sys").stderr)

    examples = generate(args.count)

    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("w", encoding="utf-8") as f:
            for ex in examples:
                f.write(json.dumps(ex, ensure_ascii=False) + "\n")
        print(f"Wrote {len(examples)} Loom examples to {args.out}")
    else:
        for ex in examples:
            print(json.dumps(ex, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
