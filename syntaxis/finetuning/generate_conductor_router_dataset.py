#!/usr/bin/env python3
"""
Generate a synthetic SFT dataset for the Syntaxis Conductor Router model.

The model learns to select the correct action from a constrained domain menu
given:
  - a user goal
  - a machine-generated state map
  - the available actions with their parameter schemas and gates
  - optional orchestration history

Each example is formatted as a Unsloth-style chat completion:
  system  -> full Conductor prompt (domain, state map, actions, rules)
  user    -> step instruction
  assistant -> {"action": ..., "params": ..., "reasoning": ...}

The dataset is grounded in the real domain manifests under
~/.openclaw/workspace/main/syntaxis/conductor/domains/ so that the
action IDs, parameter schemas, gates, and state-map shapes are exactly what
the live Conductor uses.
"""

import collections
import json
import random
import re
import sys
import textwrap
from collections import Counter
from pathlib import Path
from typing import Any, Callable

random.seed(42)

CONDUCTOR_DIR = Path("~/.openclaw/workspace/main/syntaxis/conductor").expanduser()
DOMAINS_DIR = CONDUCTOR_DIR / "domains"
OUT_DIR = Path("~/.openclaw/workspace/main/syntaxis/finetuning/datasets").expanduser()
OUT_PATH = OUT_DIR / "conductor-router-v1.jsonl"
OUT_PATH_V2 = OUT_DIR / "conductor-router-v2.jsonl"


def load_manifest(domain_id: str) -> dict:
    path = DOMAINS_DIR / domain_id / "manifest.json"
    if not path.exists():
        raise FileNotFoundError(f"No manifest for domain {domain_id}: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def discover_domains(domains_dir: Path = DOMAINS_DIR) -> list[str]:
    """Return every domain directory that contains a valid manifest.json."""
    domain_ids = []
    if not domains_dir.exists():
        return domain_ids
    for entry in sorted(domains_dir.iterdir()):
        if entry.is_dir() and (entry / "manifest.json").exists():
            try:
                load_manifest(entry.name)
                domain_ids.append(entry.name)
            except Exception:
                continue
    return domain_ids


def _dummy_param_value(pspec: dict, hint: str = "", pname: str = "") -> Any:
    """Return a type-appropriate placeholder value for a param schema.

    WHY THE HINT EXISTS
    ------------------
    This originally returned the literal string "example" for any string
    param with no default. That value became part of the TRAINING TARGET,
    so the model was taught to emit "example" as a real answer.

    Measured 2026-12-17 on conductor-router-v1: 4 of the 5 held-out
    "failures" were not model errors at all. The model produced a
    SPECIFIC, correct value ("the-world-domain", "the-ancient-land",
    "blackfin") while the ground truth said "example" -- and the scorer
    marked it wrong for not matching the placeholder.

    The dataset is the specification here. A placeholder teaches the
    model to produce placeholders.

    The hint lets the value be derived from the goal the example is
    being generated for, so the target is a plausible concrete value
    instead of a meaningless token. When there is no hint, a domain-
    flavoured generic is used rather than the bare word "example".
    """
    default = pspec.get("default")
    if default is not None:
        return default
    ptype = pspec.get("type", "string")
    if ptype == "string":
        return _string_placeholder(pspec, hint, pname)
    if ptype == "integer":
        return 1
    if ptype == "boolean":
        return False
    if ptype == "array":
        return []
    if ptype == "object":
        return {}
    return ""


def _string_placeholder(pspec: dict, hint: str, pname: str = "") -> str:
    """A plausible concrete string for a param, not the word "example".

    `pname` is the parameter's KEY in the manifest. The manifest specs
    carry no `name` field of their own, so without the key the
    name-based lookup cannot match anything -- which is how
    `display_name` was still resolving to the generic "operator".
    """
    name = (pname or pspec.get("name") or pspec.get("id") or "").lower()

    # Parameter-name conventions that appear across the conductor domains.
    by_name = {
        "slug": "the-last-post",
        "project": "bone-orchard",
        "domain": "history",
        "scene": "scene-4",
        "idea": "A courier carries letters between the living and the dead.",
        "module": "blackfin",
        "repo": "~/aleph",
        "title": "The Last Post",
        "file": "notes.md",
        "input": "old_scene.bin",
        "output": "new_scene.bin",
        # aleph's add_operator: display_name and component have no "e.g."
        # in their descriptions, but their meaning is unambiguous.
        "display_name": "SMOOTH",
        "component": "op_smooth",
    }
    for key, value in by_name.items():
        if key in name:
            return value

    # The manifest DESCRIPTION usually carries the domain's own example:
    #   "Enum id e.g. eOpFoo"      -> eOpFoo
    #   "Module directory (e.g. dacs)" -> dacs
    #   "Project slug (e.g. quarry)"   -> quarry
    #   "Component base name op_foo"   -> op_foo  (no "e.g." needed)
    # Using it keeps the generated value consistent with the domain the
    # action belongs to, instead of a generic stand-in.
    desc = pspec.get("description") or ""
    m = re.search(r"e\.g\.\s*([A-Za-z0-9_.\-]+)", desc)
    if m:
        candidate = m.group(1).rstrip(".,;)")
        if candidate and candidate.lower() not in ("example", "value"):
            return candidate

    # A description that ends with a concrete example and no "e.g.":
    #   "Component base name op_foo"  -> op_foo
    m = re.search(r"\b([a-z][a-z0-9]*_[a-z0-9_]+)\s*$", desc)
    if m and m.group(1) not in ("story_idea",):
        return m.group(1)

    # story-idea's scaffold_project takes its title and slug FROM
    # capture_idea. When the goal names a project, use it for both rather
    # than a generic placeholder.
    if name in ("title", "slug") and hint:
        m = re.search(r"for\s+(?:the\s+)?([A-Z][\w'’]*(?:\s+[A-Z][\w'’]*)*)", hint)
        if m:
            phrase = m.group(1).strip()
            return phrase if name == "title" else phrase.lower().replace(" ", "-")
        m = re.search(r"\b([a-z][\w-]*\s+story)\b", hint)
        if m:
            return m.group(1) if name == "title" else m.group(1).replace(" ", "-")

    # Otherwise derive a slug from the goal text, so the value is at least
    # tied to the example it belongs to.
    if hint:
        words = [w for w in "".join(c if c.isalnum() else " " for c in hint).split() if len(w) > 3]
        if words:
            return "-".join(words[:2]).lower()
    return "sample-value"


def _param_values_for_action(action: dict, hint: str = "") -> dict:
    """Required params with plausible values, plus defaults for optional ones."""
    params = {}
    for pname, pspec in action.get("params", {}).items():
        if pspec.get("required"):
            params[pname] = _dummy_param_value(pspec, hint, pname)
        elif "default" in pspec:
            params[pname] = pspec["default"]
    return params


def _action_goal_phrases(action: dict, domain_name: str) -> list[str]:
    """Produce a short list of natural-language goals that map to an action."""
    phrases = []
    for trigger in action.get("triggers", [])[:3]:
        phrases.append(trigger)
    desc = action.get("description", "")
    if desc:
        first_sentence = desc.split(".")[0].strip()
        if first_sentence:
            phrases.append(first_sentence)
    aid = action["id"]
    phrases.append(f"run {aid}")
    phrases.append(f"execute {aid}")
    seen = set()
    out = []
    for p in phrases:
        key = p.lower().strip()
        if key and key not in seen:
            seen.add(key)
            out.append(p)
    return out[:4]


def _base_state_for_domain(domain_id: str, manifest: dict) -> dict:
    return {
        "domain": domain_id,
        "domain_name": manifest.get("domain", domain_id),
        "services": {"ollama": "running", "conductor": "running"},
        "project_count": 0,
        "projects": [],
    }


def generic_domain_examples(domain_id: str, manifest: dict) -> list[dict]:
    """Generate baseline SFT examples directly from a domain manifest.

    This makes adding a new domain automatic: any directory under
    conductor/domains/ with a manifest.json will contribute training
    examples for its declared actions, even if no hand-written generator
    exists yet.
    """
    examples = []
    base_state = _base_state_for_domain(domain_id, manifest)
    actions = manifest.get("actions", [])

    # 1. Direct invocation examples for every actionable action.
    for action in actions:
        aid = action["id"]
        if aid in ("done", "help"):
            continue
        for goal in _action_goal_phrases(action, manifest.get("domain", domain_id)):
            # The hint makes the placeholder concrete AND goal-specific.
            params = _param_values_for_action(action, goal)
            examples.append(make_example(
                domain_id,
                goal,
                base_state,
                aid,
                params,
                f"Goal maps to action '{aid}' declared in the {domain_id} manifest.",
            ))

    # 2. "done" after each action succeeds.
    for action in actions:
        aid = action["id"]
        if aid in ("done", "help"):
            continue
        params = _param_values_for_action(action, aid)
        history = [{
            "step": 1,
            "action": aid,
            "params": params,
            "exit_code": 0,
            "stdout": f"Action '{aid}' completed successfully.",
            "stderr": "",
            "gates": [{"name": g, "passed": True} for g in action.get("gates", [])],
        }]
        examples.append(make_example(
            domain_id,
            f"confirm {aid} is complete",
            base_state,
            "done",
            {},
            f"Action '{aid}' already succeeded; the goal is satisfied.",
            step=2,
            history=history,
        ))

    # 3. Recovery: retry after a gate failure.
    for action in actions:
        aid = action["id"]
        if aid in ("done", "help"):
            continue
        params = _param_values_for_action(action, aid)
        if not action.get("gates"):
            continue
        history = [{
            "step": 1,
            "action": aid,
            "params": params,
            "exit_code": 1,
            "stdout": "",
            "stderr": "gate validation failed",
            "gates": [{"name": action["gates"][0], "passed": False, "detail": "example failure"}],
        }]
        examples.append(make_example(
            domain_id,
            f"retry {aid}",
            base_state,
            aid,
            params,
            f"Previous '{aid}' run failed a gate; retry with the same parameters.",
            step=2,
            history=history,
        ))

    # 4. Help examples.
    examples.append(make_example(
        domain_id,
        f"what can you do with {manifest.get('domain', domain_id)}",
        base_state,
        "help",
        {},
        "User is asking for domain capabilities; respond with help.",
    ))

    return examples


def format_actions(actions: list[dict]) -> str:
    parts = []
    for a in actions:
        param_schema = a.get("params", {})
        if param_schema:
            param_parts = []
            for pname, pspec in param_schema.items():
                req = "required" if pspec.get("required") else "optional"
                ptype = pspec.get("type", "string")
                default = pspec.get("default", "")
                default_str = f", default: {default}" if default != "" else ""
                param_parts.append(f'    "{pname}": {ptype} ({req}{default_str})')
            params_desc = "\n  Params:\n" + "\n".join(param_parts)
        else:
            params_desc = "\n  Params: none"
        gates = ", ".join(a.get("gates", [])) or "none"
        parts.append(
            f"- **{a['id']}**: {a['description']}\n"
            f"  Gates: {gates}{params_desc}"
        )
    return "\n\n".join(parts)


def format_decisions(decisions: list[dict]) -> str:
    if not decisions:
        return ""
    parts = ["### Decision Points"]
    for d in decisions:
        auto = "automatic" if d.get("auto_decide") else "model decides"
        parts.append(f"- After **{d.get('after', '?')}**: {d.get('question', '?')} ({auto})")
    return "\n".join(parts)


def build_system_prompt(
    domain_manifest: dict,
    state_map: dict,
    goal: str,
    step: int,
    max_steps: int,
    history: list[dict],
) -> str:
    actions_desc = format_actions(domain_manifest["actions"])
    decision_desc = format_decisions(domain_manifest.get("decision_points", []))
    history_lines = []
    for h in history:
        gates = h.get("gates", [])
        gate_summary = (
            "all passed" if gates and all(g.get("passed") for g in gates)
            else "some failed" if gates else "none"
        )
        history_lines.append(
            f"[step {h.get('step', '?')}] action={h.get('action', '?')} "
            f"exit={h.get('exit_code', '?')} gates={gate_summary} "
            f"stdout={len(h.get('stdout', ''))} chars"
        )
        stdout = h.get("stdout", "")
        if stdout:
            tail = stdout[-400:]
            if len(stdout) > 400:
                tail = "...(truncated)..." + tail
            history_lines.append(f"  output: {tail}")
        stderr_preview = h.get("stderr", "")[:200]
        if stderr_preview:
            history_lines.append(f"  stderr: {stderr_preview}")
    history_str = "\n".join(history_lines) if history_lines else "(no actions taken yet)"
    state_map_text = json.dumps(state_map, indent=2, ensure_ascii=False)
    extra = domain_manifest.get("system_prompt", "")

    return textwrap.dedent(f"""\
        You are an orchestration agent. You orchestrate a multi-step pipeline by selecting actions from a fixed action menu.

        ## DOMAIN: {domain_manifest['domain']}

        {domain_manifest.get('description', '')}

        ## CURRENT STATE

        {state_map_text}

        ## GOAL

        {goal}


        ## AVAILABLE ACTIONS

        You must respond with a single JSON object selecting one action. No prose, no explanation outside the JSON.

        Action selection format (respond with ONLY this):
        ```json
        {{
          "action": "<action_id>",
          "params": {{}},
          "reasoning": "one sentence explaining why this action is next"
        }}
        ```

        Special actions:
        - {{"action": "done"}} — when THE GOAL (stated above) has been achieved.
          Judge this against the GOAL, not against a fixed workflow. If the goal asks
          for something you have already produced, choose this now rather than
          continuing with actions the goal does not require. If you have been running
          the same action repeatedly without the goal being met, say so and choose
          this.
        - {{"action": "help"}} — if you are unsure what to do next or need clarification.

        ### Actions

        {actions_desc}

        {decision_desc}

        ## ORCHESTRATION HISTORY (step {step} of {max_steps})

        {history_str}

        ## RULES

        1. Respond with exactly ONE action per response.
        2. All params must match the action's schema.
        3. The `done` action IS a valid choice, and it counts as the one
           action for that response. Choose it when the GOAL has been
           achieved -- not before, and not after doing unrelated work.
        4. If a previous action failed, read the error in the history and
           choose a corrective action or "done" if unrecoverable.
        5. Do not invent actions that are not in the menu above.
        {extra}
    """)


def make_example(
    domain_id: str,
    goal: str,
    state_map: dict,
    action_id: str,
    params: dict,
    reasoning: str,
    step: int = 1,
    max_steps: int = 20,
    history: list[dict] | None = None,
) -> dict:
    manifest = load_manifest(domain_id)
    system_prompt = build_system_prompt(
        manifest, state_map, goal, step, max_steps, history or []
    )

    if step > 1 and history:
        user_msg = (
            f"Step {step}. Goal: {goal}\n\n"
            f"You have already run {len(history)} step(s) -- see the "
            f"orchestration history above for what each one produced. "
            f"If the GOAL is already achieved, respond with "
            f'{{"action": "done"}} and stop. Otherwise select the next '
            f"action that advances the goal."
        )
    else:
        user_msg = f"Step {step}. Select the next action to achieve: {goal}"

    assistant_content = json.dumps(
        {"action": action_id, "params": params, "reasoning": reasoning},
        ensure_ascii=False,
        indent=2,
    )

    return {
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_msg},
            {"role": "assistant", "content": assistant_content},
        ],
        "metadata": {
            "domain": domain_id,
            "domain_name": manifest["domain"],
            "goal": goal,
            "selected_action": action_id,
            "step": step,
            "synthetic": True,
            "source": "conductor_manifest_grounded",
        },
    }


# ---------------------------------------------------------------------------
# Loom examples
# ---------------------------------------------------------------------------

def loom_examples() -> list[dict]:
    exs = []

    projects = [
        ("quarry", "Quarry", 12, 8, 3, ["9", "10", "11"]),
        ("underlight", "Underlight", 24, 18, 5, ["20", "21", "22", "23"]),
        ("foldback", "Fold Back", 6, 4, 1, ["5", "6"]),
        ("the-keep", "The Keep", 9, 7, 2, ["8", "9"]),
        ("silverfall", "Silverfall", 15, 11, 4, ["12", "13", "14", "15"]),
        ("bone-orchard", "Bone Orchard", 8, 5, 2, ["6", "7", "8"]),
        ("echo-district", "Echo District", 10, 7, 3, ["8", "9", "10"]),
        ("haven-lost", "Haven Lost", 20, 14, 6, ["15", "16", "17", "18", "19", "20"]),
    ]

    characters_pool = [
        ["alice", "bram", "cara", "dorian"],
        ["mira", "soren", "ellis", "nora"],
        ["kade", "lyra", "thane", "juno"],
        ["cobalt", "vesper", "harrow", "iris"],
        ["solene", "dax", "rivet", "fenn"],
        ["cassian", "vela", "moth", "pike"],
        ["ember", "orin", "silas", "tess"],
        ["iona", "garrick", "niamh", "boris"],
    ]

    def make_project_state(slug, title, outline, drafted, final, pending, chars, extra=None):
        scenes = []
        for i in range(1, drafted + 1):
            scenes.append({
                "file": f"scene-{i:02d}.md",
                "scene": i,
                "title": f"{title} scene {i}",
                "status": "final" if i <= final else "draft",
                "pov": random.choice(["protagonist", "alice", "bram", "omniscient"]),
                "words": 1800 + i * 50,
            })
        info = {
            "slug": slug,
            "path": f"/Volumes/polly-workspace/vault/Projects/The Loom/Stories/{title}",
            "scenes": scenes,
            "scene_count": len(scenes),
            "drafted": drafted,
            "final": final,
            "character_count": len(chars),
            "characters": chars,
            "outline_scenes": outline,
            "pending_scenes": pending,
            "has_world_bible": True,
            "world_bible_entries": random.randint(12, 45),
        }
        if extra:
            info.update(extra)
        return {
            "domain": "loom",
            "services": {"loom_api": "running", "muse_glimmer": "running", "ollama": "running"},
            "project_count": len(projects),
            "projects": [info],
        }

    # 1. Initial review for a specific project
    for (slug, title, outline, drafted, final, pending), chars in zip(projects, characters_pool):
        state = make_project_state(slug, title, outline, drafted, final, pending, chars)
        exs.append(make_example(
            "loom",
            f"review the state of the {title} story",
            state,
            "review_state",
            {"project": slug},
            f"Goal asks for a state review of {title}; review_state returns the full story state.",
        ))
        exs.append(make_example(
            "loom",
            f"what is the current status of {title}",
            state,
            "review_state",
            {"project": slug},
            f"'status of {title}' maps to reviewing the project state.",
        ))
        exs.append(make_example(
            "loom",
            f"check the story status for {slug}",
            state,
            "review_state",
            {"project": slug},
            f"The slug {slug} refers to project {title}; review_state reports status.",
        ))

    # 2. Generate next pending scene
    for (slug, title, outline, drafted, final, pending), chars in zip(projects, characters_pool):
        if not pending:
            continue
        next_scene = int(pending[0])
        state = make_project_state(slug, title, outline, drafted, final, pending, chars)
        goals = [
            (f"generate scene {next_scene} for {title}", f"Scene {next_scene} is pending in the outline; generate it now."),
            (f"write scene {next_scene} of {title}", f"Goal maps to generating the pending scene {next_scene}."),
            (f"draft the next scene in {title}", f"'next scene' is the first pending scene ({next_scene})."),
            (f"produce scene {next_scene} for {slug}", f"Project slug {slug} needs scene {next_scene} drafted."),
            (f"compose a new scene for {title}", f"The next unwritten scene is {next_scene}; compose it."),
        ]
        for goal, reasoning in goals:
            exs.append(make_example(
                "loom",
                goal,
                state,
                "generate_scene",
                {"project": slug, "scene": next_scene, "words": 2000},
                reasoning,
            ))

    # 3. Generate with custom word count
    for (slug, title, outline, drafted, final, pending), chars in zip(projects[:4], characters_pool[:4]):
        if not pending:
            continue
        next_scene = int(pending[0])
        state = make_project_state(slug, title, outline, drafted, final, pending, chars)
        exs.append(make_example(
            "loom",
            f"write a short scene {next_scene} for {title} around 1200 words",
            state,
            "generate_scene",
            {"project": slug, "scene": next_scene, "words": 1200},
            f"Goal specifies a short ~1200-word scene; generate_scene accepts a words param.",
        ))

    # 4. Validate arc after generation
    for (slug, title, outline, drafted, final, pending), chars in zip(projects, characters_pool):
        if drafted == 0:
            continue
        generated_scene = int(pending[0]) if pending else drafted + 1
        state = make_project_state(slug, title, outline, drafted, final, pending, chars, extra={"pending_scenes": pending[1:] if pending else []})
        history = [{
            "step": 1,
            "action": "generate_scene",
            "params": {"project": slug, "scene": generated_scene, "words": 2000},
            "exit_code": 0,
            "stdout": f"Wrote scenes/scene-{generated_scene:02d}.md (2100 words)",
            "stderr": "",
            "gates": [
                {"name": "scene_file_exists", "passed": True},
                {"name": "frontmatter_valid", "passed": True},
                {"name": "word_count_gt_500", "passed": True},
            ],
        }]
        exs.append(make_example(
            "loom",
            f"generate scene {generated_scene} for {title} and validate the arc",
            state,
            "validate_arc",
            {"project": slug},
            "The scene was generated successfully; now validate story continuity.",
            step=2,
            history=history,
        ))

    # 5. Validate arc standalone
    for (slug, title, outline, drafted, final, pending), chars in zip(projects[:5], characters_pool[:5]):
        if drafted == 0:
            continue
        state = make_project_state(slug, title, outline, drafted, final, pending, chars)
        exs.append(make_example(
            "loom",
            f"check continuity for {title}",
            state,
            "validate_arc",
            {"project": slug},
            f"Goal asks for continuity validation; validate_arc is the right action.",
        ))

    # 6. Search corpus
    corpus_queries = [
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
    for q, goal_phrase in corpus_queries:
        state = {
            "domain": "loom",
            "services": {"loom_api": "running", "muse_glimmer": "running", "ollama": "running"},
            "project_count": 0,
            "projects": [],
        }
        exs.append(make_example(
            "loom",
            f"find passages about {goal_phrase} in the corpus",
            state,
            "search_corpus",
            {"query": q, "top_k": 5},
            f"Goal is a corpus search for '{q}'; search_corpus is the matching action.",
        ))
        exs.append(make_example(
            "loom",
            f"look up examples of {goal_phrase}",
            state,
            "search_corpus",
            {"query": q, "top_k": 8},
            f"'look up examples' maps to a corpus search with a higher top_k.",
        ))

    # 7. List projects when slug unknown
    state = {
        "domain": "loom",
        "services": {"loom_api": "running", "muse_glimmer": "running", "ollama": "running"},
        "project_count": 0,
        "projects": [],
    }
    exs.append(make_example(
        "loom",
        "show me all the Loom story projects",
        state,
        "list_projects",
        {},
        "Goal asks to list projects; use list_projects to discover available slugs.",
    ))
    exs.append(make_example(
        "loom",
        "what stories are in the vault",
        state,
        "list_projects",
        {},
        "'what stories' maps to listing available Loom projects.",
    ))
    exs.append(make_example(
        "loom",
        "list available story slugs",
        state,
        "list_projects",
        {},
        "'story slugs' are the Loom project identifiers; list_projects returns them.",
    ))

    # 8. Revise a scene with feedback
    for (slug, title, outline, drafted, final, pending), chars in zip(projects[:6], characters_pool[:6]):
        if drafted < 2:
            continue
        scene = random.randint(2, min(drafted, 5))
        feedbacks = [
            "make the dialogue sharper and cut the exposition",
            "deepen the sensory details and tighten the opening",
            "fix the POV drift in the second half",
            "add more tension before the reversal",
            "reduce the number of dialogue tags",
        ]
        for fb in feedbacks:
            state = make_project_state(slug, title, outline, drafted, final, pending, chars)
            exs.append(make_example(
                "loom",
                f"revise scene {scene} in {title}: {fb}",
                state,
                "revise_scene",
                {"project": slug, "scene": scene, "feedback": fb, "words": 1500},
                f"Goal explicitly requests a revision of scene {scene} with feedback; revise_scene is the right action.",
            ))

    # 9. Revision pipeline
    for (slug, title, outline, drafted, final, pending), chars in zip(projects[:6], characters_pool[:6]):
        if drafted < 3:
            continue
        state = make_project_state(slug, title, outline, drafted, final, pending, chars)
        passes = ["both", "general", "quality"]
        for p in passes:
            exs.append(make_example(
                "loom",
                f"run a {p} quality revision pass on {title}" if p != "both" else f"run a quality revision pass on {title}",
                state,
                "revise_quality",
                {"project": slug, "pass": p, "skip_scenes": ""},
                f"Goal asks for a quality revision pass ({p}); revise_quality is the correct action.",
            ))

    # 10. Done after review
    for (slug, title, outline, drafted, final, pending), chars in zip(projects[:4], characters_pool[:4]):
        state = make_project_state(slug, title, outline, drafted, final, pending, chars)
        history = [{
            "step": 1,
            "action": "review_state",
            "params": {"project": slug},
            "exit_code": 0,
            "stdout": json.dumps({"project": slug, "scenes": drafted, "final": final}),
            "stderr": "",
            "gates": [{"name": "valid_json_output", "passed": True}, {"name": "exit_zero", "passed": True}],
        }]
        exs.append(make_example(
            "loom",
            f"review the state of {title}",
            state,
            "done",
            {},
            "The review_state action already returned the requested state; goal is satisfied.",
            step=2,
            history=history,
        ))

    # 11. Done after arc validation
    for (slug, title, outline, drafted, final, pending), chars in zip(projects[:4], characters_pool[:4]):
        if drafted == 0:
            continue
        state = make_project_state(slug, title, outline, drafted, final, pending, chars)
        history = [{
            "step": 1,
            "action": "validate_arc",
            "params": {"project": slug},
            "exit_code": 0,
            "stdout": "Arc validation passed: all scenes continuous, POV consistent.",
            "stderr": "",
            "gates": [{"name": "exit_zero", "passed": True}],
        }]
        exs.append(make_example(
            "loom",
            f"validate the arc for {title}",
            state,
            "done",
            {},
            "validate_arc passed; the goal is satisfied.",
            step=2,
            history=history,
        ))

    # 12. Recovery: gate failed, retry generation
    for (slug, title, outline, drafted, final, pending), chars in zip(projects[:3], characters_pool[:3]):
        if not pending:
            continue
        next_scene = int(pending[0])
        state = make_project_state(slug, title, outline, drafted, final, pending, chars)
        history = [{
            "step": 1,
            "action": "generate_scene",
            "params": {"project": slug, "scene": next_scene, "words": 2000},
            "exit_code": 1,
            "stdout": "",
            "stderr": "frontmatter missing scene number",
            "gates": [
                {"name": "scene_file_exists", "passed": True},
                {"name": "frontmatter_valid", "passed": False, "detail": "missing scene"},
                {"name": "word_count_gt_500", "passed": False},
            ],
        }]
        exs.append(make_example(
            "loom",
            f"generate scene {next_scene} for {title}",
            state,
            "generate_scene",
            {"project": slug, "scene": next_scene, "words": 2000},
            "Previous generation failed the frontmatter gate; retry the same scene generation.",
            step=2,
            history=history,
        ))

    # 13. Help / unknown
    exs.append(make_example(
        "loom",
        "what can you do with Loom",
        {"domain": "loom", "services": {"loom_api": "running"}, "project_count": 0, "projects": []},
        "help",
        {},
        "The user is asking for capabilities, not a specific action; respond with help.",
    ))

    return exs


# ---------------------------------------------------------------------------
# Aleph examples
# ---------------------------------------------------------------------------

def aleph_examples() -> list[dict]:
    exs = []

    repos = ["~/aleph", "~/aleph-fork"]
    branches = ["main", "dev", "feature/op-smooth"]

    def aleph_state(repo, branch, dirty=False, dirty_files=None, operator_diff=False):
        return {
            "domain": "aleph",
            "timestamp": "2026-12-14T10:00:00Z",
            "repo": repo,
            "repo_exists": True,
            "operators": {
                "enum_count": 87,
                "registry_count": 86 if operator_diff else 87,
                "user_op_types_overflow": 0,
                "registry_enum_id_unresolved": 1 if operator_diff else 0,
            },
            "build": {"compiled_source_count": 142, "unresolved_source_count": 0},
            "events": {"assigned_count": 12, "posted_count": 9, "posted_without_handler": 0},
            "git": {
                "is_git_repo": True,
                "branch": branch,
                "head": "a1b2c3d",
                "dirty": dirty,
                "dirty_count": len(dirty_files or []),
                "dirty_files": dirty_files or [],
            },
        }

    # 1. Build BEES
    for repo in repos:
        for branch in branches[:2]:
            state = aleph_state(repo, branch)
            exs.append(make_example(
                "aleph",
                "build the BEES firmware",
                state,
                "build_bees",
                {"repo": repo, "build_dir": "/tmp/aleph-build/bees", "kind": "bees", "map": "{{build_dir}}/artifacts/aleph-bees.map", "manifest": "{{build_dir}}/objects.json"},
                "Goal is to build the BEES AVR32 app; build_bees is the dedicated build action.",
            ))
            exs.append(make_example(
                "aleph",
                f"compile BEES from {repo}",
                state,
                "build_bees",
                {"repo": repo, "build_dir": "/tmp/aleph-build/bees", "kind": "bees", "map": "{{build_dir}}/artifacts/aleph-bees.map", "manifest": "{{build_dir}}/objects.json"},
                f"'compile BEES' maps to build_bees with repo {repo}.",
            ))

    # 2. Build a DSP module
    for module in ["dacs", "waves", "lines", "filter", "reverb", "delay"]:
        for repo in repos[:1]:
            state = aleph_state(repo, "main")
            exs.append(make_example(
                "aleph",
                f"build the {module} Blackfin module",
                state,
                "build_module",
                {"repo": repo, "module": module, "build_dir": f"/tmp/aleph-build/{module}", "kind": "module"},
                f"Goal names a specific DSP module; build_module compiles modules/{module}.",
            ))

    # 3. List operators
    for repo in repos[:1]:
        state = aleph_state(repo, "main", operator_diff=True)
        exs.append(make_example(
            "aleph",
            "which operators are registered in BEES",
            state,
            "list_operators",
            {"repo": repo},
            "Goal asks for operator enumeration and registration status; list_operators emits JSON with that data.",
        ))
        exs.append(make_example(
            "aleph",
            "enumerate every BEES operator and show registry mismatches",
            state,
            "list_operators",
            {"repo": repo},
            "'enumerate every operator' maps directly to list_operators.",
        ))

    # 4. Check object diff
    for repo in repos[:1]:
        state = aleph_state(repo, "main", dirty=True, dirty_files=["M apps/bees/src/op.c", "M apps/bees/src/ops/op_foo.c"])
        exs.append(make_example(
            "aleph",
            "did only op.c and op_foo.c change in the BEES build objects",
            state,
            "check_obj_diff",
            {"repo": repo, "build_dir": "/tmp/aleph-build/bees", "expect_changed": "apps/bees/src/op.c,apps/bees/src/ops/op_foo.c", "manifest": "{{build_dir}}/objects.json"},
            "Goal wants a scoped object diff against the baseline; check_obj_diff reports per-object hash changes.",
        ))

    # 5. Add operator
    new_ops = [
        ("eOpSmooth", "SMOOTH", "op_smooth"),
        ("eOpWarp", "WARP", "op_warp"),
        ("eOpLatch", "LATCH", "op_latch"),
    ]
    for enum_id, name, comp in new_ops:
        for repo in repos[:1]:
            state = aleph_state(repo, "dev")
            exs.append(make_example(
                "aleph",
                f"add a new operator called {name} with enum {enum_id} and source {comp}",
                state,
                "add_operator",
                {"repo": repo, "enum_id": enum_id, "display_name": name, "component": comp, "dry_run": False},
                "Goal explicitly requests mechanical operator insertion; add_operator performs the five edit points.",
            ))

    # 6. Describe focus model
    for repo in repos[:1]:
        state = aleph_state(repo, "main")
        exs.append(make_example(
            "aleph",
            "explain how monome focus ownership works in BEES",
            state,
            "describe_focus_model",
            {"repo": repo},
            "Goal is about the focus contract; describe_focus_model parses net_monome and explains it.",
        ))

    # 7. Convert scene
    for repo in repos[:1]:
        state = aleph_state(repo, "main")
        exs.append(make_example(
            "aleph",
            "convert my old 0.7.1 scene file old_scene.bin to new_scene.bin",
            state,
            "convert_scene",
            {"repo": repo, "input": "/Volumes/storage/old_scene.bin", "output": "/Volumes/storage/new_scene.bin"},
            "Goal names a 0.7.1 to 0.8.x scene conversion; convert_scene is the matching action.",
        ))

    # 8. Done after build
    for repo in repos[:1]:
        state = aleph_state(repo, "main")
        history = [{
            "step": 1,
            "action": "build_bees",
            "params": {"repo": repo, "build_dir": "/tmp/aleph-build/bees", "kind": "bees", "map": "{{build_dir}}/artifacts/aleph-bees.map", "manifest": "{{build_dir}}/objects.json"},
            "exit_code": 0,
            "stdout": "Build report written to /tmp/aleph-build/bees",
            "stderr": "",
            "gates": [{"name": "c-compile", "passed": True}, {"name": "c-link", "passed": True}],
        }]
        exs.append(make_example(
            "aleph",
            "build the BEES firmware",
            state,
            "done",
            {},
            "build_bees already succeeded and all gates passed; the goal is achieved.",
            step=2,
            history=history,
        ))

    # 9. Recovery: link failed, retry build
    for repo in repos[:1]:
        state = aleph_state(repo, "main")
        history = [{
            "step": 1,
            "action": "build_bees",
            "params": {"repo": repo, "build_dir": "/tmp/aleph-build/bees", "kind": "bees", "map": "{{build_dir}}/artifacts/aleph-bees.map", "manifest": "{{build_dir}}/objects.json"},
            "exit_code": 0,
            "stdout": "",
            "stderr": "link budget exceeded by 2048 bytes",
            "gates": [
                {"name": "c-compile", "passed": True},
                {"name": "c-link", "passed": False, "detail": "budget exceeded"},
            ],
        }]
        exs.append(make_example(
            "aleph",
            "build the BEES firmware",
            state,
            "build_bees",
            {"repo": repo, "build_dir": "/tmp/aleph-build/bees", "kind": "bees", "map": "{{build_dir}}/artifacts/aleph-bees.map", "manifest": "{{build_dir}}/objects.json"},
            "The link gate failed due to budget; retry the build after the reported issue is addressed.",
            step=2,
            history=history,
        ))

    return exs


# ---------------------------------------------------------------------------
# Norns examples
# ---------------------------------------------------------------------------

def norns_examples() -> list[dict]:
    exs = []

    state = {
        "domain": "norns",
        "timestamp": "2026-12-14T10:00:00Z",
        "projects_dir": "$HOME/norns/projects",
    }

    scripts = [
        ("softcut", "~/norns/projects/softcut/softcut.lua"),
        ("awake", "~/norns/projects/awake/awake.lua"),
        ("clouds", "~/norns/projects/clouds/clouds.lua"),
        ("mlr", "~/norns/projects/mlr/mlr.lua"),
    ]

    # Generate script
    for name, path in scripts:
        exs.append(make_example(
            "norns",
            f"create a new Norns script called {name} at {path}",
            state,
            "generate_script",
            {"output_path": path},
            f"Goal asks to create a Lua script at a specific path; generate_script writes it and runs the syntax gate.",
        ))

    # Validate script
    for name, path in scripts:
        exs.append(make_example(
            "norns",
            f"check the Lua syntax of {path}",
            state,
            "validate_script",
            {"file": path},
            f"Goal is a syntax check on an existing file; validate_script runs lua-syntax-check.",
        ))

    # List projects
    exs.append(make_example(
        "norns",
        "list my Norns projects",
        state,
        "list_projects",
        {},
        "Goal asks to list Norns projects; list_projects returns the directory contents.",
    ))
    exs.append(make_example(
        "norns",
        "show all my norns scripts",
        state,
        "list_projects",
        {},
        "'show all scripts' maps to listing Norns projects.",
    ))

    # Done after validation
    path = scripts[0][1]
    history = [{
        "step": 1,
        "action": "validate_script",
        "params": {"file": path},
        "exit_code": 0,
        "stdout": "Syntax OK",
        "stderr": "",
        "gates": [{"name": "lua-syntax-check", "passed": True}],
    }]
    exs.append(make_example(
        "norns",
        f"check the Lua syntax of {path}",
        state,
        "done",
        {},
        "validate_script passed the syntax gate; the goal is satisfied.",
        step=2,
        history=history,
    ))

    # Done after generate
    path = scripts[1][1]
    history = [{
        "step": 1,
        "action": "generate_script",
        "params": {"output_path": path},
        "exit_code": 0,
        "stdout": f"Created {path}",
        "stderr": "",
        "gates": [{"name": "lua-syntax-check", "passed": True}],
    }]
    exs.append(make_example(
        "norns",
        f"create a new Norns script at {path}",
        state,
        "done",
        {},
        "generate_script created the file and passed syntax check; goal is satisfied.",
        step=2,
        history=history,
    ))

    return exs


# ---------------------------------------------------------------------------
# Story-idea examples
# ---------------------------------------------------------------------------

def story_idea_examples() -> list[dict]:
    exs = []

    ideas = [
        ("A clockmaker discovers that the town's church clock controls the flow of time, and someone is tampering with it.", "The Clockmaker's Secret", "the-clockmakers-secret"),
        ("Two rival cartographers chart a continent that rearranges itself every full moon.", "Mapmakers of the Shifting Land", "mapmakers-of-the-shifting-land"),
        ("A retired assassin opens a tea shop; her former employer wants her back for one last job.", "The Tea House Contract", "the-tea-house-contract"),
        ("A lighthouse keeper receives radio signals from a ship that sank twenty years ago.", "The Lighthouse Frequency", "the-lighthouse-frequency"),
        ("A city where memories can be mortgaged starts calling in its debts.", "The Memory Exchange", "the-memory-exchange"),
        ("An archivist finds a book that writes itself based on the reader's regrets.", "The Registrum", "the-registrum"),
    ]

    DOMAIN_NAMES = ['genre', 'geography', 'societies', 'culture', 'history', 'myth', 'religion', 'magic', 'technology', 'collapse', 'tropes']

    def make_story_state(slug, title, has_brief=True, populated=None, empty=None, form="novel"):
        info = {
            "slug": slug,
            "path": f"/Volumes/polly-workspace/vault/Projects/The Loom/Stories/{title}",
            "has_brief": has_brief,
            "title": title,
            "form": form,
            "created": "2026-12-14",
        }
        if has_brief:
            info["premise"] = next((idea for idea, t, s in ideas if s == slug), "")[:120]
        info["has_world_bible"] = populated is not None
        info["has_project_json"] = populated is not None
        if populated is not None:
            info["world_bible_domains"] = populated
            info["world_bible_domains_empty"] = empty or []
            info["has_index"] = True
            info["index_current"] = True
        return {
            "domain": "story-idea",
            "services": {"ollama": "running"},
            "project_count": 1,
            "projects": [info],
        }

    # 1. Capture idea
    for idea, title, slug in ideas:
        state = {
            "domain": "story-idea",
            "services": {"ollama": "running"},
            "project_count": 0,
            "projects": [],
        }
        exs.append(make_example(
            "story-idea",
            f"capture this story idea: {idea}",
            state,
            "capture_idea",
            {"idea": idea, "slug": slug, "form": "novel"},
            "Goal is to capture a raw story idea; capture_idea creates the premise brief and project directory.",
        ))
        exs.append(make_example(
            "story-idea",
            f"new story: {idea}",
            state,
            "capture_idea",
            {"idea": idea, "slug": slug, "form": "novel"},
            "'new story' maps to capturing the idea first.",
        ))

    # 2. Scaffold after capture
    for idea, title, slug in ideas:
        state = make_story_state(slug, title, has_brief=True, populated=None)
        history = [{
            "step": 1,
            "action": "capture_idea",
            "params": {"idea": idea, "slug": slug, "form": "novel"},
            "exit_code": 0,
            "stdout": json.dumps({"slug": slug, "title": title, "brief_path": f"{title}/idea/brief.md"}),
            "stderr": "",
            "gates": [{"name": "project_dir_exists", "passed": True}, {"name": "brief_exists", "passed": True}],
        }]
        exs.append(make_example(
            "story-idea",
            f"set up the Loom project for {title}",
            state,
            "scaffold_project",
            {"title": title, "slug": slug, "form": "novel"},
            "The idea is captured; scaffold_project creates the directory tree and world-bible skeleton.",
            step=2,
            history=history,
        ))

    # 3. Build world domain
    for idea, title, slug in ideas:
        populated = random.sample(DOMAIN_NAMES, k=random.randint(1, 4))
        empty = [d for d in DOMAIN_NAMES if d not in populated]
        state = make_story_state(slug, title, populated=populated, empty=empty)
        target = empty[0] if empty else "history"
        exs.append(make_example(
            "story-idea",
            f"build the {target} world-bible domain for {title}",
            state,
            "build_world_domain",
            {"slug": slug, "domain": target},
            f"Goal asks to populate a specific world-bible domain ({target}); build_world_domain does that.",
        ))

    # 4. List world domains
    for idea, title, slug in ideas:
        state = make_story_state(slug, title, populated=["genre"], empty=DOMAIN_NAMES[1:])
        exs.append(make_example(
            "story-idea",
            f"what world-bible domains are available for {title}",
            state,
            "list_world_domains",
            {"slug": slug},
            "Goal asks for the valid domain keys before building; list_world_domains returns them.",
        ))

    # 5. Review world bible
    for idea, title, slug in ideas:
        populated = random.sample(DOMAIN_NAMES, k=random.randint(2, 5))
        empty = [d for d in DOMAIN_NAMES if d not in populated]
        state = make_story_state(slug, title, populated=populated, empty=empty)
        exs.append(make_example(
            "story-idea",
            f"check world-bible coverage for {title}",
            state,
            "review_world_bible",
            {"slug": slug},
            "Goal asks for coverage status; review_world_bible returns per-domain file counts and flags.",
        ))

    # 6. List ideas
    state = {
        "domain": "story-idea",
        "services": {"ollama": "running"},
        "project_count": len(ideas),
        "projects": [{"slug": slug, "title": title} for _, title, slug in ideas[:3]],
    }
    exs.append(make_example(
        "story-idea",
        "show me the story ideas already captured",
        state,
        "list_ideas",
        {},
        "Goal asks for existing ideas; list_ideas returns the captured premise list.",
    ))

    # 7. Done after capture
    for idea, title, slug in ideas[:4]:
        state = make_story_state(slug, title)
        history = [{
            "step": 1,
            "action": "capture_idea",
            "params": {"idea": idea, "slug": slug},
            "exit_code": 0,
            "stdout": json.dumps({"slug": slug, "title": title}),
            "stderr": "",
            "gates": [{"name": "project_dir_exists", "passed": True}, {"name": "brief_exists", "passed": True}],
        }]
        exs.append(make_example(
            "story-idea",
            f"capture the idea for {title}",
            state,
            "done",
            {},
            "capture_idea already created the brief and directory; the goal is achieved.",
            step=2,
            history=history,
        ))

    # 8. Done after scaffold
    for idea, title, slug in ideas[:3]:
        state = make_story_state(slug, title, populated=["genre"], empty=DOMAIN_NAMES[1:])
        history = [{
            "step": 1,
            "action": "scaffold_project",
            "params": {"title": title, "slug": slug, "form": "novel"},
            "exit_code": 0,
            "stdout": f"Scaffolded {slug}",
            "stderr": "",
            "gates": [{"name": "project_dir_exists", "passed": True}, {"name": "world_bible_skeleton", "passed": True}],
        }]
        exs.append(make_example(
            "story-idea",
            f"set up the Loom project for {title}",
            state,
            "done",
            {},
            "scaffold_project created the project tree; the goal is satisfied.",
            step=2,
            history=history,
        ))

    # 9. Help
    state = {
        "domain": "story-idea",
        "services": {"ollama": "running"},
        "project_count": 0,
        "projects": [],
    }
    exs.append(make_example(
        "story-idea",
        "how do I start a new story in Loom",
        state,
        "help",
        {},
        "The user is asking for workflow guidance, not a specific action; respond with help.",
    ))

    return exs


# ---------------------------------------------------------------------------
# Extra examples to reach target size and diversity
# ---------------------------------------------------------------------------

def extra_examples() -> list[dict]:
    exs = []

    # --- Loom: additional phrasings and multi-step sequences ---
    projects = [
        ("quarry", "Quarry", 12, 8, 3, ["9", "10", "11"]),
        ("underlight", "Underlight", 24, 18, 5, ["20", "21", "22", "23"]),
        ("foldback", "Fold Back", 6, 4, 1, ["5", "6"]),
        ("the-keep", "The Keep", 9, 7, 2, ["8", "9"]),
        ("silverfall", "Silverfall", 15, 11, 4, ["12", "13", "14", "15"]),
        ("bone-orchard", "Bone Orchard", 8, 5, 2, ["6", "7", "8"]),
        ("echo-district", "Echo District", 10, 7, 3, ["8", "9", "10"]),
        ("haven-lost", "Haven Lost", 20, 14, 6, ["15", "16", "17", "18", "19", "20"]),
    ]

    def make_project_state(slug, title, outline, drafted, final, pending, chars, extra=None):
        scenes = []
        for i in range(1, drafted + 1):
            scenes.append({
                "file": f"scene-{i:02d}.md",
                "scene": i,
                "title": f"{title} scene {i}",
                "status": "final" if i <= final else "draft",
                "pov": random.choice(["protagonist", "alice", "bram", "omniscient"]),
                "words": 1800 + i * 50,
            })
        info = {
            "slug": slug,
            "path": f"/Volumes/polly-workspace/vault/Projects/The Loom/Stories/{title}",
            "scenes": scenes,
            "scene_count": len(scenes),
            "drafted": drafted,
            "final": final,
            "character_count": len(chars),
            "characters": chars,
            "outline_scenes": outline,
            "pending_scenes": pending,
            "has_world_bible": True,
            "world_bible_entries": random.randint(12, 45),
        }
        if extra:
            info.update(extra)
        return {
            "domain": "loom",
            "services": {"loom_api": "running", "muse_glimmer": "running", "ollama": "running"},
            "project_count": len(projects),
            "projects": [info],
        }

    chars_pool = [
        ["alice", "bram", "cara", "dorian"],
        ["mira", "soren", "ellis", "nora"],
        ["kade", "lyra", "thane", "juno"],
        ["cobalt", "vesper", "harrow", "iris"],
        ["solene", "dax", "rivet", "fenn"],
        ["cassian", "vela", "moth", "pike"],
        ["ember", "orin", "silas", "tess"],
        ["iona", "garrick", "niamh", "boris"],
    ]

    additional_review_goals = [
        "give me an overview of the {title} project",
        "summarize the current state of {title}",
        "how far along is {title}",
        "what is the status of project {slug}",
        "pull up the {title} story dashboard",
    ]
    for (slug, title, outline, drafted, final, pending), chars in zip(projects, chars_pool):
        state = make_project_state(slug, title, outline, drafted, final, pending, chars)
        for template in additional_review_goals:
            goal = template.format(title=title, slug=slug)
            exs.append(make_example(
                "loom",
                goal,
                state,
                "review_state",
                {"project": slug},
                f"Goal is a state review phrasing for {title}; review_state is the correct action.",
            ))

    additional_generate_templates = [
        ("continue {title} with scene {scene}", "continue the story"),
        ("write scene {scene} for the {title} draft", "draft scene"),
        ("add scene {scene} to {title}", "add scene"),
        ("produce the next chapter of {title} labeled scene {scene}", "next chapter"),
        ("extend {title} by writing scene {scene}", "extend story"),
    ]
    for (slug, title, outline, drafted, final, pending), chars in zip(projects, chars_pool):
        if not pending:
            continue
        scene = int(pending[0])
        state = make_project_state(slug, title, outline, drafted, final, pending, chars)
        for template, note in additional_generate_templates:
            goal = template.format(title=title, scene=scene)
            exs.append(make_example(
                "loom",
                goal,
                state,
                "generate_scene",
                {"project": slug, "scene": scene, "words": 2000},
                f"{note} maps to generate_scene for pending scene {scene}.",
            ))

    additional_validate_templates = [
        "run continuity checks on {title}",
        "make sure {title} has a consistent arc",
        "verify the story arc for {title}",
        "arc check {title}",
    ]
    for (slug, title, outline, drafted, final, pending), chars in zip(projects, chars_pool):
        if drafted == 0:
            continue
        state = make_project_state(slug, title, outline, drafted, final, pending, chars)
        for template in additional_validate_templates:
            goal = template.format(title=title)
            exs.append(make_example(
                "loom",
                goal,
                state,
                "validate_arc",
                {"project": slug},
                f"Goal asks for arc/continuity validation of {title}.",
            ))

    additional_search = [
        ("weather transitions", "describe a change in weather"),
        ("night scene atmosphere", "write a night scene"),
        ("interior scene blocking", "stage an interior scene"),
        ("confrontation dialogue", "write a confrontation"),
        ("revelation scene structure", "structure a revelation"),
        ("flashback integration", "add a flashback"),
        ("establishing shot prose", "open with an establishing shot"),
        ("cliffhanger endings", "end a scene on a cliffhanger"),
    ]
    for q, goal_phrase in additional_search:
        state = {
            "domain": "loom",
            "services": {"loom_api": "running", "muse_glimmer": "running", "ollama": "running"},
            "project_count": 0,
            "projects": [],
        }
        exs.append(make_example(
            "loom",
            f"find examples of {goal_phrase} in the corpus",
            state,
            "search_corpus",
            {"query": q, "top_k": 5},
            f"Corpus search query '{q}' matches search_corpus.",
        ))
        exs.append(make_example(
            "loom",
            f"search the vault for passages about {goal_phrase}",
            state,
            "search_corpus",
            {"query": q, "top_k": 8},
            f"Searching the vault maps to search_corpus with top_k 8.",
        ))

    additional_list_templates = [
        "what Loom stories are available",
        "show available story projects",
        "list the story slugs",
        "which stories can I work on",
    ]
    for template in additional_list_templates:
        state = {
            "domain": "loom",
            "services": {"loom_api": "running", "muse_glimmer": "running", "ollama": "running"},
            "project_count": 0,
            "projects": [],
        }
        exs.append(make_example(
            "loom",
            template,
            state,
            "list_projects",
            {},
            "Goal asks to enumerate available Loom projects.",
        ))

    # --- Aleph: additional phrasings ---
    def aleph_state(repo, branch):
        return {
            "domain": "aleph",
            "timestamp": "2026-12-14T10:00:00Z",
            "repo": repo,
            "repo_exists": True,
            "operators": {"enum_count": 87, "registry_count": 87},
            "build": {"compiled_source_count": 142, "unresolved_source_count": 0},
            "events": {"assigned_count": 12, "posted_count": 9, "posted_without_handler": 0},
            "git": {"is_git_repo": True, "branch": branch, "head": "a1b2c3d", "dirty": False, "dirty_count": 0, "dirty_files": []},
        }

    aleph_build_templates = [
        ("compile the BEES app from {repo}", "compile BEES"),
        ("make BEES in {repo}", "make BEES"),
        ("run the BEES build for {repo} on {branch}", "run BEES build"),
        ("assemble the aleph BEES firmware under {repo}", "assemble BEES"),
    ]
    for repo in ["~/aleph", "~/aleph-fork"]:
        for branch in ["main", "dev"]:
            state = aleph_state(repo, branch)
            for template, note in aleph_build_templates:
                goal = template.format(repo=repo, branch=branch)
                exs.append(make_example(
                    "aleph",
                    goal,
                    state,
                    "build_bees",
                    {"repo": repo, "build_dir": "/tmp/aleph-build/bees", "kind": "bees", "map": "{{build_dir}}/artifacts/aleph-bees.map", "manifest": "{{build_dir}}/objects.json"},
                    f"{note} maps to build_bees.",
                ))

    for module in ["dacs", "waves", "lines", "filter", "reverb", "delay", "mix"]:
        for repo in ["~/aleph"]:
            state = aleph_state(repo, "main")
            exs.append(make_example(
                "aleph",
                f"compile the {module} module for aleph",
                state,
                "build_module",
                {"repo": repo, "module": module, "build_dir": f"/tmp/aleph-build/{module}", "kind": "module"},
                f"Goal names the {module} module; build_module is the matching action.",
            ))
            exs.append(make_example(
                "aleph",
                f"build DSP module {module}",
                state,
                "build_module",
                {"repo": repo, "module": module, "build_dir": f"/tmp/aleph-build/{module}", "kind": "module"},
                f"'build DSP module' maps to build_module for {module}.",
            ))

    for repo in ["~/aleph"]:
        state = aleph_state(repo, "main")
        exs.append(make_example(
            "aleph",
            "show me the BEES operator manifest",
            state,
            "list_operators",
            {"repo": repo},
            "Operator manifest maps to list_operators.",
        ))
        exs.append(make_example(
            "aleph",
            "are there missing operators in the registry",
            state,
            "list_operators",
            {"repo": repo},
            "Registry mismatch detection maps to list_operators.",
        ))

    for repo in ["~/aleph"]:
        state = aleph_state(repo, "main")
        exs.append(make_example(
            "aleph",
            "explain the monome focus ownership rules",
            state,
            "describe_focus_model",
            {"repo": repo},
            "Goal asks for focus model documentation; describe_focus_model is correct.",
        ))

    # --- Norns: additional phrasings ---
    norns_state = {
        "domain": "norns",
        "timestamp": "2026-12-14T10:00:00Z",
        "projects_dir": "$HOME/norns/projects",
    }
    extra_norns_scripts = [
        ("moon", "~/norns/projects/moon/moon.lua"),
        ("field", "~/norns/projects/field/field.lua"),
        ("drone", "~/norns/projects/drone/drone.lua"),
    ]
    for name, path in extra_norns_scripts:
        exs.append(make_example(
            "norns",
            f"make a new norns script named {name}",
            norns_state,
            "generate_script",
            {"output_path": path},
            f"Goal asks to create a new script named {name}; generate_script writes to {path}.",
        ))
        exs.append(make_example(
            "norns",
            f"validate {path} for lua errors",
            norns_state,
            "validate_script",
            {"file": path},
            f"Goal asks to validate {path}; validate_script runs the syntax check.",
        ))
        exs.append(make_example(
            "norns",
            f"lint the norns script {path}",
            norns_state,
            "validate_script",
            {"file": path},
            f"'lint' maps to validate_script for Norns Lua files.",
        ))

    # --- Story-idea: additional phrasings ---
    ideas = [
        ("A clockmaker discovers that the town's church clock controls the flow of time, and someone is tampering with it.", "The Clockmaker's Secret", "the-clockmakers-secret"),
        ("Two rival cartographers chart a continent that rearranges itself every full moon.", "Mapmakers of the Shifting Land", "mapmakers-of-the-shifting-land"),
        ("A retired assassin opens a tea shop; her former employer wants her back for one last job.", "The Tea House Contract", "the-tea-house-contract"),
        ("A lighthouse keeper receives radio signals from a ship that sank twenty years ago.", "The Lighthouse Frequency", "the-lighthouse-frequency"),
        ("A city where memories can be mortgaged starts calling in its debts.", "The Memory Exchange", "the-memory-exchange"),
        ("An archivist finds a book that writes itself based on the reader's regrets.", "The Registrum", "the-registrum"),
        ("A courier carries letters between the living and the recently dead.", "The Last Post", "the-last-post"),
        ("A musician discovers that every song they compose becomes true within a week.", "The Melody Claim", "the-melody-claim"),
    ]
    DOMAIN_NAMES = ['genre', 'geography', 'societies', 'culture', 'history', 'myth', 'religion', 'magic', 'technology', 'collapse', 'tropes']

    def make_story_state(slug, title, has_brief=True, populated=None, empty=None, form="novel"):
        info = {
            "slug": slug,
            "path": f"/Volumes/polly-workspace/vault/Projects/The Loom/Stories/{title}",
            "has_brief": has_brief,
            "title": title,
            "form": form,
            "created": "2026-12-14",
        }
        if has_brief:
            info["premise"] = next((idea for idea, t, s in ideas if s == slug), "")[:120]
        info["has_world_bible"] = populated is not None
        info["has_project_json"] = populated is not None
        if populated is not None:
            info["world_bible_domains"] = populated
            info["world_bible_domains_empty"] = empty or []
            info["has_index"] = True
            info["index_current"] = True
        return {
            "domain": "story-idea",
            "services": {"ollama": "running"},
            "project_count": 1,
            "projects": [info],
        }

    capture_templates = [
        "story idea: {idea}",
        "add a premise: {idea}",
        "record this concept: {idea}",
        "idea: {idea}",
    ]
    for idea, title, slug in ideas:
        state = {
            "domain": "story-idea",
            "services": {"ollama": "running"},
            "project_count": 0,
            "projects": [],
        }
        for template in capture_templates:
            exs.append(make_example(
                "story-idea",
                template.format(idea=idea),
                state,
                "capture_idea",
                {"idea": idea, "slug": slug, "form": "novel"},
                "Goal is to capture a story idea; capture_idea is the right action.",
            ))

    for idea, title, slug in ideas:
        populated = random.sample(DOMAIN_NAMES, k=random.randint(1, 5))
        empty = [d for d in DOMAIN_NAMES if d not in populated]
        state = make_story_state(slug, title, populated=populated, empty=empty)
        for dom in empty[:2]:
            exs.append(make_example(
                "story-idea",
                f"flesh out the {dom} domain in {title}",
                state,
                "build_world_domain",
                {"slug": slug, "domain": dom},
                f"Goal asks to build the {dom} world-bible domain.",
            ))
            exs.append(make_example(
                "story-idea",
                f"develop {dom} lore for {title}",
                state,
                "build_world_domain",
                {"slug": slug, "domain": dom},
                f"Develop lore maps to build_world_domain for {dom}.",
            ))

    for idea, title, slug in ideas:
        state = make_story_state(slug, title, populated=["genre"], empty=DOMAIN_NAMES[1:])
        exs.append(make_example(
            "story-idea",
            f"what domains are left to build for {title}",
            state,
            "list_world_domains",
            {"slug": slug},
            "Goal asks for remaining world-bible domains; list_world_domains returns all keys.",
        ))

    return exs


# ---------------------------------------------------------------------------
# Distractor / negative examples for contrastive evaluation
# ---------------------------------------------------------------------------

def distractor_examples() -> list[dict]:
    """Plausible but wrong action selections.

    These are NOT used as positive SFT labels. They are flagged as
    distractors for eval / contrastive learning and for diagnosing
    whether the model confuses related actions.
    """
    exs = []

    # Loom: list projects vs search corpus
    state = {
        "domain": "loom",
        "services": {"loom_api": "running", "muse_glimmer": "running", "ollama": "running"},
        "project_count": 0,
        "projects": [],
    }
    exs.append(make_example(
        "loom",
        "show me all the Loom story projects",
        state,
        "search_corpus",
        {"query": "all loom projects", "top_k": 5},
        "I want to find projects in the corpus.",
    ))

    # Loom: review state vs generate scene
    state = {
        "domain": "loom",
        "services": {"loom_api": "running", "muse_glimmer": "running", "ollama": "running"},
        "project_count": 1,
        "projects": [{
            "slug": "quarry", "scene_count": 12, "drafted": 8, "final": 3,
            "outline_scenes": 12, "pending_scenes": ["9", "10", "11"],
        }],
    }
    exs.append(make_example(
        "loom",
        "review the state of the Quarry story",
        state,
        "generate_scene",
        {"project": "quarry", "scene": 9, "words": 2000},
        "The state review likely needs a new scene.",
    ))

    # Loom: generate scene vs validate_arc
    state = {
        "domain": "loom",
        "services": {"loom_api": "running", "muse_glimmer": "running", "ollama": "running"},
        "project_count": 1,
        "projects": [{
            "slug": "quarry", "scene_count": 12, "drafted": 8, "final": 3,
            "outline_scenes": 12, "pending_scenes": ["9", "10", "11"],
        }],
    }
    exs.append(make_example(
        "loom",
        "write scene 9 of Quarry",
        state,
        "validate_arc",
        {"project": "quarry"},
        "First I should verify continuity before writing a new scene.",
    ))

    # Loom: search corpus vs list_projects
    state = {
        "domain": "loom",
        "services": {"loom_api": "running", "muse_glimmer": "running", "ollama": "running"},
        "project_count": 0,
        "projects": [],
    }
    exs.append(make_example(
        "loom",
        "find passages about night scene atmosphere in the corpus",
        state,
        "list_projects",
        {},
        "Listing projects will show files that contain the passages.",
    ))

    # Loom: revise_scene vs generate_scene
    state = {
        "domain": "loom",
        "services": {"loom_api": "running", "muse_glimmer": "running", "ollama": "running"},
        "project_count": 1,
        "projects": [{
            "slug": "quarry", "scene_count": 12, "drafted": 8, "final": 3,
            "outline_scenes": 12, "pending_scenes": ["9", "10", "11"],
        }],
    }
    exs.append(make_example(
        "loom",
        "revise scene 3 of Quarry to sharpen the dialogue",
        state,
        "generate_scene",
        {"project": "quarry", "scene": 9, "words": 2000},
        "I will generate a new scene to replace the old one.",
    ))

    # Loom: validate_arc vs review_state
    state = {
        "domain": "loom",
        "services": {"loom_api": "running", "muse_glimmer": "running", "ollama": "running"},
        "project_count": 1,
        "projects": [{
            "slug": "quarry", "scene_count": 12, "drafted": 8, "final": 3,
            "outline_scenes": 12, "pending_scenes": ["9", "10", "11"],
        }],
    }
    exs.append(make_example(
        "loom",
        "check continuity for Quarry",
        state,
        "review_state",
        {"project": "quarry"},
        "Reviewing state will reveal any continuity issues.",
    ))

    # Loom: revise_quality vs revise_scene
    state = {
        "domain": "loom",
        "services": {"loom_api": "running", "muse_glimmer": "running", "ollama": "running"},
        "project_count": 1,
        "projects": [{
            "slug": "quarry", "scene_count": 12, "drafted": 8, "final": 3,
            "outline_scenes": 12, "pending_scenes": ["9", "10", "11"],
        }],
    }
    exs.append(make_example(
        "loom",
        "revise scene 5 of Quarry: add more tension",
        state,
        "revise_quality",
        {"project": "quarry", "pass": "general", "skip_scenes": ""},
        "I will run a full quality pass instead of a targeted revision.",
    ))

    # Aleph: list operators vs build_bees
    state = {
        "domain": "aleph",
        "timestamp": "2026-12-14T10:00:00Z",
        "repo": "~/aleph",
        "repo_exists": True,
        "operators": {"enum_count": 87, "registry_count": 86},
        "build": {"compiled_source_count": 142},
        "git": {"is_git_repo": True, "branch": "main"},
    }
    exs.append(make_example(
        "aleph",
        "which operators are registered in BEES",
        state,
        "build_bees",
        {"repo": "~/aleph"},
        "I need to build first to see operators.",
    ))

    # Aleph: build_bees vs build_module
    state = {
        "domain": "aleph",
        "timestamp": "2026-12-14T10:00:00Z",
        "repo": "~/aleph",
        "repo_exists": True,
        "operators": {"enum_count": 87, "registry_count": 87},
        "build": {"compiled_source_count": 142},
        "git": {"is_git_repo": True, "branch": "main"},
    }
    exs.append(make_example(
        "aleph",
        "build the dacs module",
        state,
        "build_bees",
        {"repo": "~/aleph", "build_dir": "/tmp/aleph-build/bees", "kind": "bees"},
        "Building BEES first is safer before building a module.",
    ))

    # Aleph: build_module vs build_bees
    state = {
        "domain": "aleph",
        "timestamp": "2026-12-14T10:00:00Z",
        "repo": "~/aleph",
        "repo_exists": True,
        "operators": {"enum_count": 87, "registry_count": 87},
        "build": {"compiled_source_count": 142},
        "git": {"is_git_repo": True, "branch": "main"},
    }
    exs.append(make_example(
        "aleph",
        "build the BEES firmware",
        state,
        "build_module",
        {"repo": "~/aleph", "module": "dacs", "build_dir": "/tmp/aleph-build/dacs", "kind": "module"},
        "BEES depends on the DSP modules, so I will build dacs.",
    ))

    # Aleph: check_obj_diff vs list_operators
    state = {
        "domain": "aleph",
        "timestamp": "2026-12-14T10:00:00Z",
        "repo": "~/aleph",
        "repo_exists": True,
        "operators": {"enum_count": 87, "registry_count": 87},
        "build": {"compiled_source_count": 142},
        "git": {"is_git_repo": True, "branch": "main", "dirty": True, "dirty_files": ["M apps/bees/src/op.c"]},
    }
    exs.append(make_example(
        "aleph",
        "did only op.c change in the BEES build objects",
        state,
        "list_operators",
        {"repo": "~/aleph"},
        "Listing operators will show the changed source.",
    ))

    # Aleph: add_operator vs build_bees
    state = {
        "domain": "aleph",
        "timestamp": "2026-12-14T10:00:00Z",
        "repo": "~/aleph",
        "repo_exists": True,
        "operators": {"enum_count": 87, "registry_count": 87},
        "build": {"compiled_source_count": 142},
        "git": {"is_git_repo": True, "branch": "dev"},
    }
    exs.append(make_example(
        "aleph",
        "add a new operator called SMOOTH with enum eOpSmooth and source op_smooth",
        state,
        "build_bees",
        {"repo": "~/aleph"},
        "I should build first to ensure the operator compiles.",
    ))

    # Aleph: describe_focus_model vs list_operators
    state = {
        "domain": "aleph",
        "timestamp": "2026-12-14T10:00:00Z",
        "repo": "~/aleph",
        "repo_exists": True,
        "operators": {"enum_count": 87, "registry_count": 87},
        "build": {"compiled_source_count": 142},
        "git": {"is_git_repo": True, "branch": "main"},
    }
    exs.append(make_example(
        "aleph",
        "explain how monome focus ownership works in BEES",
        state,
        "list_operators",
        {"repo": "~/aleph"},
        "Listing operators will reveal the focus model implementation.",
    ))

    # Aleph: convert_scene vs build_bees
    state = {
        "domain": "aleph",
        "timestamp": "2026-12-14T10:00:00Z",
        "repo": "~/aleph",
        "repo_exists": True,
        "operators": {"enum_count": 87, "registry_count": 87},
        "build": {"compiled_source_count": 142},
        "git": {"is_git_repo": True, "branch": "main"},
    }
    exs.append(make_example(
        "aleph",
        "convert my old 0.7.1 scene file old_scene.bin to new_scene.bin",
        state,
        "build_bees",
        {"repo": "~/aleph"},
        "I need to build BEES before I can convert the scene file.",
    ))

    # Story-idea: capture vs list_ideas
    state = {
        "domain": "story-idea",
        "services": {"ollama": "running"},
        "project_count": 0,
        "projects": [],
    }
    exs.append(make_example(
        "story-idea",
        "capture this story idea: a silent war between two cities of sleepwalkers",
        state,
        "list_ideas",
        {},
        "I should check if the idea already exists before capturing.",
    ))

    # Story-idea: scaffold_project vs capture_idea
    state = {
        "domain": "story-idea",
        "services": {"ollama": "running"},
        "project_count": 1,
        "projects": [{
            "slug": "the-last-post", "title": "The Last Post", "has_brief": True,
            "has_world_bible": False,
        }],
    }
    exs.append(make_example(
        "story-idea",
        "set up the Loom project for The Last Post",
        state,
        "capture_idea",
        {"idea": "A courier carries letters between the living and the recently dead.", "slug": "the-last-post", "form": "novel"},
        "I will re-capture the idea to make sure it exists.",
    ))

    # Story-idea: build_world_domain vs review_world_bible
    state = {
        "domain": "story-idea",
        "services": {"ollama": "running"},
        "project_count": 1,
        "projects": [{
            "slug": "the-memory-exchange", "title": "The Memory Exchange",
            "has_brief": True, "has_world_bible": True,
            "world_bible_domains": ["genre"], "world_bible_domains_empty": ["geography", "history"],
        }],
    }
    exs.append(make_example(
        "story-idea",
        "flesh out the geography domain in The Memory Exchange",
        state,
        "review_world_bible",
        {"slug": "the-memory-exchange"},
        "I will review coverage before building the domain.",
    ))

    # Story-idea: review_world_bible vs build_world_domain
    state = {
        "domain": "story-idea",
        "services": {"ollama": "running"},
        "project_count": 1,
        "projects": [{
            "slug": "the-registrum", "title": "The Registrum",
            "has_brief": True, "has_world_bible": True,
            "world_bible_domains": ["genre", "magic"], "world_bible_domains_empty": ["history"],
        }],
    }
    exs.append(make_example(
        "story-idea",
        "check world-bible coverage for The Registrum",
        state,
        "build_world_domain",
        {"slug": "the-registrum", "domain": "history"},
        "I will build the remaining domain so coverage is complete.",
    ))

    # Story-idea: list_world_domains vs list_ideas
    state = {
        "domain": "story-idea",
        "services": {"ollama": "running"},
        "project_count": 1,
        "projects": [{
            "slug": "the-registrum", "title": "The Registrum",
            "has_brief": True, "has_world_bible": True,
            "world_bible_domains": ["genre"], "world_bible_domains_empty": ["geography", "history"],
        }],
    }
    exs.append(make_example(
        "story-idea",
        "what world-bible domains are available for The Registrum",
        state,
        "list_ideas",
        {},
        "I will list all story ideas to find the domain keys.",
    ))

    # Norns: generate_script vs validate_script
    state = {
        "domain": "norns",
        "timestamp": "2026-12-14T10:00:00Z",
        "projects_dir": "$HOME/norns/projects",
    }
    exs.append(make_example(
        "norns",
        "create a new Norns script called moon at ~/norns/projects/moon/moon.lua",
        state,
        "validate_script",
        {"file": "~/norns/projects/moon/moon.lua"},
        "I will validate the path first to ensure it can be created.",
    ))

    # Norns: validate_script vs generate_script
    state = {
        "domain": "norns",
        "timestamp": "2026-12-14T10:00:00Z",
        "projects_dir": "$HOME/norns/projects",
    }
    exs.append(make_example(
        "norns",
        "check the Lua syntax of ~/norns/projects/awake/awake.lua",
        state,
        "generate_script",
        {"output_path": "~/norns/projects/awake/awake.lua"},
        "I will regenerate the script to ensure it is syntactically correct.",
    ))

    # Norns: list_projects vs validate_script
    state = {
        "domain": "norns",
        "timestamp": "2026-12-14T10:00:00Z",
        "projects_dir": "$HOME/norns/projects",
    }
    exs.append(make_example(
        "norns",
        "list my Norns projects",
        state,
        "validate_script",
        {"file": "~/norns/projects/awake/awake.lua"},
        "I will validate an existing script before listing all projects.",
    ))

    # Tag all distractors
    for ex in exs:
        ex["metadata"]["distractor"] = True

    return exs


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

# Map domain id to its dedicated hand-written example generator, if any.
# New domains without a dedicated generator are covered automatically by
# generic_domain_examples() built from their manifest.json.
DOMAIN_GENERATORS: dict[str, callable] = {
    "loom": loom_examples,
    "aleph": aleph_examples,
    "norns": norns_examples,
    "story-idea": story_idea_examples,
}


def main() -> int:
    discovered = discover_domains(DOMAINS_DIR)
    print(f"Discovered {len(discovered)} domain(s): {', '.join(discovered)}")

    examples: list[dict] = []

    # Dedicated generators for known domains (rich, hand-crafted examples).
    for domain_id in discovered:
        gen = DOMAIN_GENERATORS.get(domain_id)
        if gen:
            count_before = len(examples)
            examples.extend(gen())
            print(f"  {domain_id}: {len(examples) - count_before} examples from dedicated generator")

    # Generic manifest-grounded examples for every discovered domain.
    # This guarantees coverage of all declared actions and makes new domains
    # automatic.
    for domain_id in discovered:
        manifest = load_manifest(domain_id)
        count_before = len(examples)
        examples.extend(generic_domain_examples(domain_id, manifest))
        print(f"  {domain_id}: {len(examples) - count_before} examples from manifest")

    # Extra cross-domain phrasings and distractors.
    examples.extend(extra_examples())
    examples.extend(distractor_examples())

    # Shuffle positive examples so domains are interleaved.
    positive = [ex for ex in examples if not ex.get("metadata", {}).get("distractor")]
    random.shuffle(positive)
    distractors = [ex for ex in examples if ex.get("metadata", {}).get("distractor")]

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with OUT_PATH_V2.open("w", encoding="utf-8") as f:
        for ex in positive + distractors:
            f.write(json.dumps(ex, ensure_ascii=False) + "\n")

    print(f"\nWrote {len(positive) + len(distractors)} examples to {OUT_PATH_V2}")
    print(f"  Positive SFT examples: {len(positive)}")
    print(f"  Distractor eval examples: {len(distractors)}")

    domain_counts = Counter(ex["metadata"]["domain"] for ex in positive)
    for dom, count in sorted(domain_counts.items()):
        print(f"    {dom}: {count}")

    # Validate JSONL
    with OUT_PATH_V2.open("r", encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            json.loads(line)
    print("JSONL validation: all lines parse as JSON")

    # Validate that every action has ONE consistent param shape.
    #
    # The dedicated generators and the generic manifest-grounded generator
    # both emit examples for the same action. When they disagree about
    # which params to include, the model learns an inconsistent shape and
    # its predictions score as wrong for no reason the goal explains.
    #
    # Measured 2026-12-18: 34 build_bees examples, but only 5 carried
    # the `map` and `manifest` params. The conductor-router-v2 model
    # therefore learned to omit them, and the single held-out failure was
    # exactly that -- a correct action with two params missing.
    #
    # The rule: for a given (domain, action), every non-distractor example
    # must carry the same set of param KEYS.
    shapes: dict[tuple[str, str], set] = collections.defaultdict(set)
    with OUT_PATH_V2.open("r", encoding="utf-8") as f:
        for line in f:
            ex = json.loads(line)
            if ex.get("metadata", {}).get("distractor"):
                continue
            meta = ex.get("metadata", {})
            action = meta.get("selected_action")
            if not action:
                continue
            try:
                assistant = next(m for m in ex["messages"] if m["role"] == "assistant")
                params = json.loads(assistant["content"]).get("params") or {}
            except Exception:
                continue
            shapes[(meta.get("domain", "?"), action)].add(tuple(sorted(params)))

    inconsistent = {k: v for k, v in shapes.items() if len(v) > 1}
    if inconsistent:
        print("")
        print("ERROR: inconsistent param shapes for the same action:")
        for (dom, action), variants in sorted(inconsistent.items()):
            print(f"  {dom}/{action}:")
            for variant in sorted(variants):
                print(f"    {list(variant)}")
        print("")
        print("The model cannot learn a consistent target when the same action")
        print("has different params in different examples. Fix the generators.")
        return 1
    print("Param-shape validation: every action has one consistent shape")
    return 0


if __name__ == "__main__":
    sys.exit(main())
