#!/usr/bin/env python3
"""Patch generate_conductor_router_dataset.py with an extra_examples() batch."""
from pathlib import Path

gen = Path("~/.openclaw/workspace/projects/syntaxis/finetuning/generate_conductor_router_dataset.py").expanduser()
text = gen.read_text()

insert = '''# ---------------------------------------------------------------------------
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
                    {"repo": repo, "build_dir": "/tmp/aleph-build/bees", "kind": "bees"},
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
'''

anchor = '''    return exs


# ---------------------------------------------------------------------------
# Distractor / negative examples for contrastive evaluation
# ---------------------------------------------------------------------------
'''
if anchor not in text:
    raise ValueError("anchor not found")
text = text.replace(anchor, insert + "\n" + anchor, 1)

main_old = '''    examples = []
    examples.extend(loom_examples())
    examples.extend(aleph_examples())
    examples.extend(norns_examples())
    examples.extend(story_idea_examples())'''
main_new = '''    examples = []
    examples.extend(loom_examples())
    examples.extend(aleph_examples())
    examples.extend(norns_examples())
    examples.extend(story_idea_examples())
    examples.extend(extra_examples())'''
if main_old not in text:
    raise ValueError("main anchor not found")
text = text.replace(main_old, main_new, 1)

gen.write_text(text, encoding="utf-8")
print("patched")
