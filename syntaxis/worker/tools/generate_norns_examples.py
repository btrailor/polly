#!/usr/bin/env python3
"""
Generate synthetic training examples for the Syntaxis Worker: Norns domain.

The worker learns to perform actual generation tasks for monome Norns scripts:
  - generate Lua scripts from a brief
  - explain parameters and engine commands
  - revise scripts to add features or fix bugs
  - describe engine behavior for a given control

When the Norns projects directory is available at ~/norns/projects, the
generator can scan it for existing script names and engine references.
"""

import argparse
import json
import random
import re
import textwrap
from pathlib import Path
from typing import Any

random.seed(42)

DEFAULT_PROJECTS_DIR = Path("~/norns/projects").expanduser()
DEFAULT_COUNT = 55

ENGINE_NAMES = ["PolySub", "Passersby", "MollyThePoly", "Ack", "Glut", "Moonshine",
                "Sines", "Timber", "Loom", "W slash", "Zion"]

SCRIPT_BRIEFS = [
    {
        "name": "softcut_looper",
        "title": "Softcut Looper",
        "engine": None,
        "brief": "Two-voice softcut looper with rate, level, and feedback mapped to encoders.",
    },
    {
        "name": "grain_cloud",
        "title": "Grain Cloud",
        "engine": "Glut",
        "brief": "A granular cloud synthesizer with four voices, each controlled by a parameter set for density, size, pitch, and position.",
    },
    {
        "name": "drum_sequencer",
        "title": "Drum Sequencer",
        "engine": None,
        "brief": "A 16-step sequencer that triggers samples via crow or midi, with swing and probability per step.",
    },
    {
        "name": "fm_pluck",
        "title": "FM Pluck",
        "engine": "PolySub",
        "brief": "A polyphonic FM pluck voice with velocity, decay, and a built-in arpeggiator.",
    },
    {
        "name": "tape_deck",
        "title": "Tape Deck",
        "engine": None,
        "brief": "A four-track tape-style recorder using softcut, with varispeed and tape-style saturation controls.",
    },
]

PARAM_CATEGORIES = [
    ("cutoff", "filter cutoff in Hz", "controlspec.new(20, 20000, 'exp', 0, 2000, 'Hz')"),
    ("resonance", "filter resonance", "controlspec.new(0, 1, 'lin', 0.01, 0.2)"),
    ("attack", "envelope attack time", "controlspec.new(0.001, 10, 'exp', 0, 0.01, 's')"),
    ("release", "envelope release time", "controlspec.new(0.001, 60, 'exp', 0, 0.5, 's')"),
    ("density", "grain density", "controlspec.new(1, 100, 'lin', 1, 20, 'grains/s')"),
    ("size", "grain size", "controlspec.new(1, 500, 'exp', 1, 50, 'ms')"),
    ("pitch", "pitch offset in semitones", "controlspec.new(-24, 24, 'lin', 1, 0, 'st')"),
    ("position", "playback position", "controlspec.new(0, 1, 'lin', 0, 0, 'normalized')"),
]


def find_existing_scripts(projects_dir: Path) -> list[tuple[str, str]]:
    scripts = []
    if not projects_dir.exists():
        return scripts
    for entry in sorted(projects_dir.iterdir()):
        if entry.is_dir():
            lua = entry / f"{entry.name}.lua"
            if lua.exists():
                scripts.append((entry.name, str(lua)))
    return scripts


def extract_engine_references(projects_dir: Path, max_files: int = 10) -> list[str]:
    refs = set()
    if not projects_dir.exists():
        return []
    for lua in list(projects_dir.rglob("*.lua"))[:max_files]:
        text = lua.read_text(encoding="utf-8", errors="ignore")
        for m in re.finditer(r'engine\.name\s*=\s*"([^"]+)"', text):
            refs.add(m.group(1))
    return sorted(refs)


def norns_system_prompt(task: str) -> str:
    return textwrap.dedent(f"""\
        You are a creative-coding assistant for monome Norns, writing Lua scripts for the sound computer.
        Task: {task}
        Rules:
        1. Emit valid Lua 5.3 for Norns (use `norns.script.clear()` cleanup, `metro`, `params`, `screen`, etc.).
        2. Keep the script small and self-contained: `init()`, enc()/key()/redraw() when appropriate.
        3. Add a short header comment with title, author placeholder, and engine name if relevant.
        4. Explain parameters and engine commands clearly when asked.
        5. Do not include code that would crash on a standard Norns (avoid undefined globals).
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
            "id": f"norns-{domain}-{task}-{random.getrandbits(32):08x}",
        },
    }


def generate_script_example(projects_dir: Path) -> dict:
    brief = random.choice(SCRIPT_BRIEFS)
    engine = brief.get("engine") or random.choice(ENGINE_NAMES)
    existing = find_existing_scripts(projects_dir)
    if existing and random.random() < 0.3:
        name, _ = random.choice(existing)
        title = name.replace("_", " ").title()
    else:
        name = brief["name"]
        title = brief["title"]
    system = norns_system_prompt("generate a Norns Lua script")
    user = textwrap.dedent(f"""\
        Script name: {name}
        Title: {title}
        Engine: {engine}
        Brief: {brief['brief']}

        Write the complete Norns Lua script.
    """)
    assistant = textwrap.dedent(f"""\
        -- {title}
        -- author: your name
        -- engine: {engine}

        local formatters = require 'formatters'
        local cs = require 'controlspec'

        local rate = 1.0
        local level = 0.8

        function init()
          params:add_separator("{title}")

          params:add{{type="number", id="rate", name="rate", min=-4, max=4, default=1, action=function(x)
            rate = x
            engine.rate(x)
          end}}

          params:add{{type="control", id="level", name="level", controlspec=cs.AMP, action=function(x)
            level = x
            engine.level(x)
          end}}

          redraw()
        end

        function enc(n, d)
          if n == 1 then
            params:delta("level", d)
          elseif n == 2 then
            params:delta("rate", d)
          end
          redraw()
        end

        function redraw()
          screen.clear()
          screen.level(15)
          screen.move(0, 10)
          screen.text("{title}")
          screen.move(0, 25)
          screen.text("rate: " .. string.format("%.2f", rate))
          screen.move(0, 40)
          screen.text("level: " .. string.format("%.2f", level))
          screen.update()
        end
    """)
    return make_example("norns", "generate_script", system, user, assistant, project=name)


def explain_parameter_example(projects_dir: Path) -> dict:
    param, desc, controlspec = random.choice(PARAM_CATEGORIES)
    existing = find_existing_scripts(projects_dir)
    script = random.choice(existing)[0] if existing else random.choice(SCRIPT_BRIEFS)["name"]
    system = norns_system_prompt("explain a parameter")
    user = textwrap.dedent(f"""\
        In the Norns script `{script}`, what does the `{param}` parameter do?
    """)
    assistant = textwrap.dedent(f"""\
        **Parameter:** `{param}`
        **Script:** `{script}`

        **Role:** {desc}.

        **Control spec:** `{controlspec}`

        **Typical usage:**
        - Map it to an encoder in `enc(n, d)` via `params:delta("{param}", d)`.
        - Read its current value with `params:get("{param}")` when updating engine state.
        - If you want a stepped value, use `controlspec` with a non-zero quantum.

        **Common pitfall:** Calling `engine.{param}(val)` inside the parameter action is fine for realtime control, but heavy per-value logic can cause audio dropouts; defer non-urgent work to a metro.
    """)
    return make_example("norns", "explain_parameter", system, user, assistant, project=script)


def revise_script_example(projects_dir: Path) -> dict:
    existing = find_existing_scripts(projects_dir)
    if existing:
        name, path = random.choice(existing)
    else:
        brief = random.choice(SCRIPT_BRIEFS)
        name = brief["name"]
    changes = random.choice([
        "add parameter snapshots that save and recall via key presses",
        "add a probability control that gates each note event",
        "convert the one-voice script into two voices with separate params",
        "add a simple on-screen VU meter using softcut levels",
    ])
    system = norns_system_prompt("revise a Norns script")
    user = textwrap.dedent(f"""\
        Script: {name}
        Change request: {changes}

        Return the updated script. Briefly note what changed.
    """)
    assistant = textwrap.dedent(f"""\
        -- {name.replace('_', ' ').title()} (revised)
        -- author: your name

        local snapshots = {{}}
        local selected = 1

        function init()
          -- original init code here
          params:add_separator("snapshots")
          params:add{{type="number", id="snapshot_slot", name="slot", min=1, max=8, default=1, action=function(x) selected = x end}}
          redraw()
        end

        function key(n, z)
          if n == 2 and z == 1 then
            save_snapshot(selected)
          elseif n == 3 and z == 1 then
            load_snapshot(selected)
          end
          redraw()
        end

        function save_snapshot(slot)
          snapshots[slot] = {{
            rate = params:get("rate"),
            level = params:get("level"),
          }}
        end

        function load_snapshot(slot)
          local s = snapshots[slot]
          if not s then return end
          params:set("rate", s.rate)
          params:set("level", s.level)
        end

        -- [rest of redraw and enc handlers unchanged]

        **Change note:** Added parameter snapshots persisted in a Lua table, recalled with key 2/3 presses.
    """)
    return make_example("norns", "revise_script", system, user, assistant, project=name)


def describe_engine_behavior_example(projects_dir: Path) -> dict:
    refs = extract_engine_references(projects_dir)
    engine = random.choice(refs) if refs else random.choice(ENGINE_NAMES)
    command = random.choice(["freq", "gate", "level", "rate", "cutoff", "res", "position", "density"])
    system = norns_system_prompt("describe engine command behavior")
    user = textwrap.dedent(f"""\
        Engine: {engine}
        Command: engine.{command}(value)

        What does this command do and what range of values does it expect?
    """)
    assistant = textwrap.dedent(f"""\
        **Engine:** {engine}
        **Command:** `engine.{command}(value)`

        **Behavior:**
        Sets the {command} parameter for the active voice or global engine state. This is typically evaluated at the next audio block.

        **Expected value range:**
        - Typical: normalized 0.0–1.0, frequency 20 Hz–20 kHz, or pitch in MIDI note numbers.
        - Always consult `engine.list_commands()` at the Norns REPL for the exact signature.

        **Example:**
        ```lua
        engine.{command}(0.5)
        ```

        **Tip:** Pair with a `controlspec` in `params:add` so the UI mapping is consistent.
    """)
    return make_example("norns", "describe_engine_behavior", system, user, assistant)


GENERATORS = [
    generate_script_example,
    explain_parameter_example,
    revise_script_example,
    describe_engine_behavior_example,
]


def generate(count: int, projects_dir: Path) -> list[dict]:
    examples = []
    for i in range(count):
        gen = random.choice(GENERATORS)
        examples.append(gen(projects_dir))
    return examples


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=DEFAULT_COUNT)
    parser.add_argument("--projects-dir", type=Path, default=DEFAULT_PROJECTS_DIR)
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--metadata-json", type=Path, default=None,
                        help="Optional JSON file with project metadata")
    parser.add_argument("--seed", type=int, default=42)
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    random.seed(args.seed)

    if args.metadata_json and not args.metadata_json.exists():
        print(f"WARN: metadata JSON not found: {args.metadata_json}", file=__import__("sys").stderr)

    examples = generate(args.count, args.projects_dir)

    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("w", encoding="utf-8") as f:
            for ex in examples:
                f.write(json.dumps(ex, ensure_ascii=False) + "\n")
        print(f"Wrote {len(examples)} Norns examples to {args.out}")
    else:
        for ex in examples:
            print(json.dumps(ex, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
