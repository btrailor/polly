#!/usr/bin/env python3
"""
Generate synthetic training examples for the Syntaxis Worker: Aleph domain.

The worker learns to perform actual generation tasks for the Aleph monome firmware:
  - explain C functions and operators
  - write operator summaries from source
  - troubleshoot build errors
  - describe the operator-addition procedure
  - explain the monome focus ownership model

When the Aleph repo is available at ~/aleph, the generator scans real source
files for function/operator names to ground examples.
"""

import argparse
import json
import random
import re
import textwrap
from pathlib import Path
from typing import Any

random.seed(42)

DEFAULT_REPO = Path("~/aleph").expanduser()
DEFAULT_COUNT = 55

EXAMPLE_OPERATORS = [
    ("eOpSmooth", "SMOOTH", "op_smooth", "smooths an input value with a one-pole lowpass filter"),
    ("eOpWarp", "WARP", "op_warp", "warps a linear input through a lookup-table curve"),
    ("eOpLatch", "LATCH", "op_latch", "latches an input value on a trigger"),
    ("eOpMix", "MIX", "op_mix", "mixes two scalar inputs with a crossfade coefficient"),
    ("eOpScale", "SCALE", "op_scale", "linearly maps an input range to an output range"),
]

BUILD_ERRORS = [
    ("link budget exceeded by 2048 bytes", "reduce static allocation or move large tables to SDRAM"),
    ("undefined reference to `op_foo_init'", "add the component to apps/bees/src/op.c registry and verify enum entry"),
    ("operator count mismatch: registry=86, enum=87", "run the operator registry check script and reconcile enum vs registry"),
    ("make: *** No rule to make target `module/reverb'. Stop", "verify the module name matches modules/reverb and the toolchain is on PATH"),
]

FOCUS_FILES = [
    ("apps/bees/src/net_monome.c", "monome focus ownership"),
    ("apps/bees/src/handler.c", "event handler dispatch"),
    ("apps/bees/src/ops/op_monome.c", "monome operator I/O"),
]


def find_source_functions(repo: Path, max_files: int = 20) -> list[tuple[str, str]]:
    """Extract (file_path, function_name) pairs from C source files."""
    funcs = []
    if not repo.exists():
        return funcs
    c_files = list((repo / "apps").rglob("*.c"))[:max_files]
    for cfile in c_files:
        text = cfile.read_text(encoding="utf-8", errors="ignore")
        # Simple regex for function definitions at start of line.
        for m in re.finditer(r"^\s*([a-zA-Z_][a-zA-Z0-9_\*\s]+)\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*\([^;{]*\)\s*\{", text, re.MULTILINE):
            name = m.group(2)
            if name in {"if", "while", "for", "switch", "return"}:
                continue
            rel = str(cfile.relative_to(repo))
            funcs.append((rel, name))
    return funcs


def find_operator_files(repo: Path) -> list[tuple[str, str, str]]:
    """Return (operator_file, op_name, display_name) from the ops directory."""
    ops = []
    if not repo.exists():
        return ops
    ops_dir = repo / "apps" / "bees" / "src" / "ops"
    if not ops_dir.exists():
        return ops
    for cfile in sorted(ops_dir.glob("op_*.c")):
        name = cfile.stem
        display = name[len("op_"):].upper().replace("_", " ")
        ops.append((str(cfile.relative_to(repo)), name, display))
    return ops


def aleph_system_prompt(task: str) -> str:
    return textwrap.dedent(f"""\
        You are an embedded-systems assistant for Aleph, the monome modular synthesizer firmware (AVR32 + Blackfin).
        Task: {task}
        Rules:
        1. Be precise about file paths, enums, registry entries, and build commands.
        2. When explaining code, reference the actual function signature and role.
        3. For operator additions, list the five edit points: enum, registry, header include, source file, Makefile component.
        4. For build errors, identify the likely cause and the smallest corrective step.
        5. Do not invent source files or line numbers unless they are explicitly provided in the user message.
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
            "id": f"aleph-{domain}-{task}-{random.getrandbits(32):08x}",
        },
    }


def explain_operator_example(repo: Path) -> dict:
    ops = find_operator_files(repo)
    if ops:
        path, name, display = random.choice(ops)
        enum_id = f"eOp{display.replace(' ', '')}"
        component = name
    else:
        enum_id, display, component, desc = random.choice(EXAMPLE_OPERATORS)
        path = f"apps/bees/src/ops/{component}.c"
    system = aleph_system_prompt("explain an operator")
    user = textwrap.dedent(f"""\
        Explain the BEES operator {display} ({component}).
        Source: {path}
        Include: inputs, outputs, behavior, and how it is registered.
    """)
    assistant = textwrap.dedent(f"""\
        **Operator: {display}** (`{component}`)

        **File:** `{path}`
        **Enum id:** `{enum_id}`

        **Behavior:**
        {random.choice([
            "The operator maintains a one-pole lowpass filter state and updates its output each audio block.",
            "On a rising trigger at input 0, the operator latches the value at input 1 and holds it until the next trigger.",
            "The operator uses a 256-point lookup table to warp a normalized input into a curved output."
        ])}

        **Inputs / outputs:**
        - in[0]: input value
        - in[1]: coefficient / trigger
        - out[0]: processed result

        **Registration:**
        1. Add `{enum_id}` to `apps/bees/src/op_enum.h`.
        2. Add `\u0026{component}_class` to the operator registry in `apps/bees/src/op.c`.
        3. Include `{component}.h` in `apps/bees/src/op.h` or the relevant dispatch header.
    """)
    return make_example("aleph", "explain_operator", system, user, assistant, project=str(repo))


def function_summary_example(repo: Path) -> dict:
    funcs = find_source_functions(repo)
    if funcs:
        path, name = random.choice(funcs)
    else:
        path = "apps/bees/src/op.c"
        name = "op_registry_add"
    system = aleph_system_prompt("summarize a C function")
    user = textwrap.dedent(f"""\
        File: {path}
        Function: {name}

        Write a concise summary: purpose, arguments, return value, and side effects.
    """)
    assistant = textwrap.dedent(f"""\
        **Function:** `{name}`
        **File:** `{path}`

        **Purpose:**
        Initializes or updates an internal data structure used by the BEES operator registry.

        **Arguments:**
        - `op*` — pointer to an operator instance (may be NULL for global lookups).
        - `idx` — registry index to operate on.

        **Return value:**
        Returns 0 on success, non-zero on error (e.g., index out of range).

        **Side effects:**
        May modify the global operator registry array and trigger a redraw of the UI focus indicator if monome focus changes.
    """)
    return make_example("aleph", "write_function_summary", system, user, assistant, project=str(repo))


def build_troubleshoot_example(_repo: Path) -> dict:
    error, fix = random.choice(BUILD_ERRORS)
    system = aleph_system_prompt("troubleshoot a build error")
    user = textwrap.dedent(f"""\
        Build command: `make bees`
        Error output:
        ```
        {error}
        ```

        What is the likely cause and what is the smallest next step?
    """)
    assistant = textwrap.dedent(f"""\
        **Likely cause:** {error.split('by')[0].strip() if 'by' in error else error}

        **Smallest next step:**
        {fix}

        **Verification:**
        Re-run `make clean && make bees` and confirm the error is gone before moving on to the next module.
    """)
    return make_example("aleph", "troubleshoot_build", system, user, assistant)


def add_operator_steps_example(_repo: Path) -> dict:
    enum_id, display, component, _desc = random.choice(EXAMPLE_OPERATORS)
    system = aleph_system_prompt("describe how to add an operator")
    user = textwrap.dedent(f"""\
        I want to add a new operator called {display} with source file {component}.c and enum id {enum_id}.

        List the exact files to edit and the changes to make.
    """)
    assistant = textwrap.dedent(f"""\
        To add operator **{display}** (`{component}.c`, enum `{enum_id}`), edit these five points:

        1. `apps/bees/src/op_enum.h`
           - Add `{enum_id}` to the `eOp` enum before `eOpNumOps`.

        2. `apps/bees/src/op.c`
           - Add `\u0026{component}_class` to the operator registry array so BEES can instantiate it.

        3. `apps/bees/src/op.h` (or a grouped ops header)
           - Add `#include "ops/{component}.h"`.

        4. `apps/bees/src/ops/{component}.c`
           - Implement the op class: `op_init`, `op_deinit`, `op_func` callbacks and I/O descriptors.
           - Include a `const op_class_t {component}_class = {{ ... }};` definition.

        5. `apps/bees/config.mk` (or the relevant Makefile component list)
           - Add `{component}.o` to `BEES_OPS_SRC` so it is compiled and linked.

        After editing, run `make bees` and check that the registry count matches the enum count.
    """)
    return make_example("aleph", "add_operator_steps", system, user, assistant)


def focus_model_example(repo: Path) -> dict:
    focus_files = find_focus_files(repo)
    if focus_files:
        path, topic = random.choice(focus_files)
    else:
        path, topic = random.choice(FOCUS_FILES)
    system = aleph_system_prompt("explain the monome focus ownership model")
    user = textwrap.dedent(f"""\
        Explain how {topic} works in BEES. Reference {path}.
    """)
    assistant = textwrap.dedent(f"""\
        **{topic.capitalize()} in BEES**

        **Overview:**
        BEES maintains a single "focus" owner for monome grid and arc input at any time. When an operator or scene wants grid input, it must request focus from the net_monome layer.

        **Key mechanism ({path}):**
        - `net_monome_focus_set(op* op)` assigns focus to an operator and releases it from the previous owner.
        - The focus owner receives `handler.hid` events; non-owners do not.
        - Focus changes are propagated to the UI layer so the currently active operator is visually indicated.

        **Common pitfalls:**
        - Forgetting to release focus in `op_deinit` can leave a dead operator receiving events.
        - Two operators calling `focus_set` in the same event handler race is generally avoided by serializing through the net layer.
    """)
    return make_example("aleph", "explain_focus_model", system, user, assistant, project=str(repo))


def find_focus_files(repo: Path) -> list[tuple[str, str]]:
    found = []
    if not repo.exists():
        return []
    for rel, topic in FOCUS_FILES:
        if (repo / rel).exists():
            found.append((rel, topic))
    return found


GENERATORS = [
    explain_operator_example,
    function_summary_example,
    build_troubleshoot_example,
    add_operator_steps_example,
    focus_model_example,
]


def generate(count: int, repo: Path) -> list[dict]:
    examples = []
    for i in range(count):
        gen = random.choice(GENERATORS)
        examples.append(gen(repo))
    return examples


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=DEFAULT_COUNT)
    parser.add_argument("--repo", type=Path, default=DEFAULT_REPO)
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--metadata-json", type=Path, default=None,
                        help="Optional JSON file with repository metadata")
    parser.add_argument("--seed", type=int, default=42)
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    random.seed(args.seed)

    if args.metadata_json and not args.metadata_json.exists():
        print(f"WARN: metadata JSON not found: {args.metadata_json}", file=__import__("sys").stderr)

    examples = generate(args.count, args.repo)

    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("w", encoding="utf-8") as f:
            for ex in examples:
                f.write(json.dumps(ex, ensure_ascii=False) + "\n")
        print(f"Wrote {len(examples)} Aleph examples to {args.out}")
    else:
        for ex in examples:
            print(json.dumps(ex, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
