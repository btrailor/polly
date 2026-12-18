#!/usr/bin/env python3
"""
Syntaxis Conductor — Domain-agnostic orchestration wrapper for small local models.

The conductor lets a small local model (7B–32B) reliably orchestrate multi-step
tool chains by constraining its action space, maintaining machine-generated
state, and enforcing deterministic decision gates.

Design principles (mirrors Syntaxis SPEC):
  1. Local-first — no cloud API calls for orchestration infrastructure.
  2. Token-free scaffolding — state maps, gates, and action validation are
     deterministic. No LLM tokens consumed for orchestration overhead.
  3. Constrained action space — the model picks from declared actions,
     never calls tools free-form.
  4. Machine-generated state — the conductor generates the state map by
     scanning the domain workspace, not by trusting model memory.
  5. Deterministic decision gates — file checks, exit codes, output
     validation. No LLM judgment for things that can be checked deterministically.

Architecture:
  conductor.py        — core loop (this file)
  domains/<id>/       — domain packs (manifest.json, state-gen.sh, gates/)

Usage:
  python3 conductor.py --domain loom --model qwen2.5-coder:32b --goal "generate scene 4"
  python3 conductor.py --domain loom --dry-run --goal "review story state"
  python3 conductor.py --domain norns --model glm-5.2 --goal "create a new script"

The conductor loop:
  1. Load domain manifest (what actions exist).
  2. Run state-map generator (where are we now).
  3. Present state + action menu to model as a structured system prompt.
  4. Model responds with a JSON action selection.
  5. Conductor validates the action against the manifest schema.
  6. Execute the action (subprocess or HTTP).
  7. Run decision gates (deterministic checks).
  8. Feed result + gates back to model with next action menu.
  9. Repeat until model emits {"action": "done"} or max steps reached.
"""

import argparse
import json
import os
import re
import subprocess
import sys
import textwrap
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------

# Maximum items kept per list when compacting a state map. Items beyond
# this are dropped WITH an explicit omission marker (never silently).
MAX_LIST_ITEMS = 20


# How much of an action's stdout to show the model in the history.
#
# The history grows with every step, so the tail must stay bounded. 400 chars
# is enough for the model to see whether an action produced what it needed.
HISTORY_STDOUT_TAIL = 400

# How many times the same action may repeat in a row before the conductor
# gives up.
#
# The conductor's only termination conditions are the model choosing `done` or
# max_steps. A small model that cannot reach a terminal state would otherwise
# burn the entire step budget repeating the same action.
#
# Measured 2026-11-02: a delegation for a goal satisfied by ONE action ran
# all 20 steps repeating `list_ideas`. With a `done` action described by
# domain preconditions rather than by the goal, `done` was never applicable,
# so the loop had no exit.
#
# Repeating the same action N times in a row is the signal that the model is
# stuck. Stopping there is better than spending the remaining budget: it
# reports the problem instead of hiding it.
MAX_CONSECUTIVE_REPEATS = 3


class GoalNotMet(Exception):
    """The declared goal condition was not satisfied by an action's output."""
    pass


def evaluate_completion(condition: str, action_id: str, stdout: str,
                        exit_code: int, gates_passed: bool) -> bool:
    """Evaluate a DETERMINISTIC goal-completion condition.

    This is the conductor deciding for itself that the goal is met, rather
    than asking the model. The model is unreliable at this: measured
    2026-11-02, qwen2.5:7b given an identical prompt and history produced
    the IDENTICAL answer whether the goal was already satisfied or not, and
    qwen2.5-coder:32b converged 0 times in 8 full conductor runs.

    A condition is a small expression over the action's result:

        output_nonempty          stdout has content
        output_contains:<text>   stdout contains <text>
        output_matches:<regex>   stdout matches <regex>
        exit_zero                the action exited 0
        gates_passed             all of the action's gates passed
        any                      always true
        none                     never true

    Compound with `and` / `or`:
        output_nonempty and output_contains:Done

    Returns True when the condition holds.
    """
    expr = condition.strip()
    if not expr:
        return False

    # `or` splits at the top level first, then each side is `and`-joined.
    for or_part in re.split(r"\s+or\s+", expr):
        if all(
            _evaluate_term(term, action_id, stdout, exit_code, gates_passed)
            for term in re.split(r"\s+and\s+", or_part)
            if term.strip()
        ):
            return True
    return False


def _evaluate_term(term: str, action_id: str, stdout: str,
                   exit_code: int, gates_passed: bool) -> bool:
    term = term.strip()
    if not term:
        return False
    if term == "any":
        return True
    if term == "none":
        return False
    if term == "output_nonempty":
        return bool(stdout and stdout.strip())
    if term == "exit_zero":
        return exit_code == 0
    if term == "gates_passed":
        return bool(gates_passed)
    if term.startswith("output_contains:"):
        needle = term.split(":", 1)[1].strip()
        return needle in (stdout or "")
    if term.startswith("output_matches:"):
        pattern = term.split(":", 1)[1].strip()
        try:
            return re.search(pattern, stdout or "", re.M | re.S) is not None
        except re.error:
            return False
    # Unknown term: do not claim completion.
    return False


class ConductorError(Exception):
    """Base error for conductor failures."""
    def __init__(self, code: str, message: str, detail: str = ""):
        super().__init__(message)
        self.code = code
        self.detail = detail


class GateError(ConductorError):
    """A decision gate failed."""
    def __init__(self, gate_name: str, detail: str = ""):
        super().__init__(
            "GATE_FAILED",
            f"Gate '{gate_name}' failed",
            detail,
        )
        self.gate_name = gate_name


class ActionValidationError(ConductorError):
    """Model output failed validation against the manifest."""
    pass


# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

DEFAULTS = {
    "ollama_url": os.environ.get("OLLAMA_URL", "http://localhost:11434"),
    "ollama_model": os.environ.get("CONDUCTOR_MODEL", "qwen2.5-coder:32b"),
    "router_url": os.environ.get("CONDUCTOR_ROUTER_URL", "http://localhost:11434/v1"),
    "max_steps": 20,
    "max_tokens": 4096,
    "temperature": 0.4,  # low temp for structured action selection
    "step_timeout": 600,  # per-action execution timeout (seconds)
    "model_timeout": 600,  # per-inference timeout (seconds) — Muse Glimmer needs 60+s for prompt processing alone
}


def use_router_model(model_name: str) -> bool:
    """Return True when the selected model is a Conductor Router model.

    Router models are identified by the 'conductor-router' name prefix.
    They receive the same prompt as raw models but are served through the
    dedicated router endpoint and produce trace logs for retraining.
    """
    return isinstance(model_name, str) and model_name.lower().startswith("conductor-router")

# ---------------------------------------------------------------------------
# Domain loader
# ---------------------------------------------------------------------------

class Domain:
    """Loads and validates a domain pack from the domains/ directory."""

    REQUIRED_FIELDS = {"domain", "actions"}
    REQUIRED_ACTION_FIELDS = {"id", "description", "execute", "gates"}

    def __init__(self, domain_dir: Path):
        self.dir = domain_dir
        self.id = domain_dir.name
        self.manifest: dict = {}
        self.state_gen: Optional[Path] = None
        self.gates_dir: Optional[Path] = None

    def load(self) -> "Domain":
        manifest_path = self.dir / "manifest.json"
        if not manifest_path.exists():
            raise ConductorError(
                "DOMAIN_NOT_FOUND",
                f"No manifest.json in domain directory: {self.dir}",
            )

        try:
            self.manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            raise ConductorError(
                "MANIFEST_INVALID",
                f"Could not parse manifest.json: {e}",
            )

        # Validate top-level fields
        for field in self.REQUIRED_FIELDS:
            if field not in self.manifest:
                raise ConductorError(
                    "MANIFEST_INVALID",
                    f"Missing required field '{field}' in manifest",
                )

        # Validate actions
        actions = self.manifest.get("actions", [])
        if not isinstance(actions, list) or len(actions) == 0:
            raise ConductorError(
                "MANIFEST_INVALID",
                "Manifest must contain at least one action",
            )

        seen_ids = set()
        for i, action in enumerate(actions):
            for field in self.REQUIRED_ACTION_FIELDS:
                if field not in action:
                    raise ConductorError(
                        "MANIFEST_INVALID",
                        f"Action[{i}] missing required field '{field}'",
                    )
            if action["id"] in seen_ids:
                raise ConductorError(
                    "MANIFEST_INVALID",
                    f"Duplicate action id: '{action['id']}'",
                )
            seen_ids.add(action["id"])

        # Locate state-map generator
        state_gen = self.dir / "state-gen.sh"
        if not state_gen.exists():
            # Allow Python state-gen as fallback
            state_gen = self.dir / "state-gen.py"
            if not state_gen.exists():
                raise ConductorError(
                    "DOMAIN_NOT_FOUND",
                    f"No state-gen.sh or state-gen.py in {self.dir}",
                )
        self.state_gen = state_gen

        # Locate gates directory (optional — gates can be inline scripts)
        gates_dir = self.dir / "gates"
        if gates_dir.is_dir():
            self.gates_dir = gates_dir

        # Validate that referenced gate scripts exist if gates_dir is used.
        # Built-in gates (exit_zero, valid_json_output) don't need scripts.
        # Shared hook library scripts (~/.openclaw/workspace/hooks/) are also
        # valid gate references — resolved at runtime by GateExecutor.
        BUILTIN_GATES = {"exit_zero", "valid_json_output"}
        hooks_dir = Path.home() / ".openclaw" / "workspace" / "hooks"
        if self.gates_dir:
            for action in actions:
                for gate_name in action.get("gates", []):
                    if gate_name in BUILTIN_GATES:
                        continue
                    gate_path = self.gates_dir / f"{gate_name}.sh"
                    if not gate_path.exists():
                        # Also check for .py gates
                        gate_path = self.gates_dir / f"{gate_name}.py"
                        if not gate_path.exists():
                            # Check shared hook library
                            hook_path = hooks_dir / f"{gate_name}.sh"
                            if not hook_path.exists():
                                raise ConductorError(
                                    "GATE_NOT_FOUND",
                                    f"Gate '{gate_name}' referenced by action "
                                    f"'{action['id']}' not found in {self.gates_dir}"
                                    f" or shared hooks ({hooks_dir})",
                                )

        return self

    @property
    def domain_name(self) -> str:
        return self.manifest.get("domain", self.id)

    @property
    def description(self) -> str:
        return self.manifest.get("description", "")

    @property
    def actions(self) -> list[dict]:
        return self.manifest.get("actions", [])

    def action_by_id(self, action_id: str) -> Optional[dict]:
        for a in self.actions:
            if a["id"] == action_id:
                return a
        return None

    def decision_points(self) -> list[dict]:
        return self.manifest.get("decision_points", [])

    def system_prompt_extra(self) -> str:
        """Extra text injected into the model's system prompt from the manifest."""
        return self.manifest.get("system_prompt", "")

    def codemap_context(self) -> str:
        """Load and format codemap context for the model prompt.
        
        Supports two manifest fields:
          "codemap": "name"       — single codemap (backward compatible)
          "codemaps": ["a", "b"]  — multiple codemaps, concatenated
        
        For each codemap, loads the cached .md file from
        ~/.openclaw/codemaps/<name>.md and extracts export surfaces
        and type index. Returns empty string if none configured.
        """
        # Gather codemap names from both single and list fields
        codemap_names: list[str] = []
        single = self.manifest.get("codemap")
        if isinstance(single, str) and single:
            codemap_names.append(single)
        multi = self.manifest.get("codemaps")
        if isinstance(multi, list):
            codemap_names.extend(n for n in multi if isinstance(n, str) and n)
        
        if not codemap_names:
            return ""

        def extract_section(md: str, section_name: str) -> str:
            import re
            header_regex = re.compile(r"## \d+\. " + re.escape(section_name) + r"[^\n]*\n")
            match = header_regex.search(md)
            if not match:
                return ""
            start = match.end()
            next_header = md.find("\n## ", start)
            end = next_header if next_header != -1 else len(md)
            section_text = md[start:end]
            block_match = re.search(r"```[\s\S]*?\n([\s\S]*?)```", section_text)
            return block_match.group(1) if block_match else section_text.strip()

        all_parts: list[str] = []

        for name in codemap_names:
            codemap_path = Path.home() / ".openclaw" / "codemaps" / f"{name}.md"
            if not codemap_path.exists():
                continue
            try:
                content = codemap_path.read_text(encoding="utf-8", errors="replace")
            except Exception:
                continue

            exports = extract_section(content, "Export Surfaces")
            types = extract_section(content, "Type Index")

            sections: list[str] = []
            if exports:
                all_lines = exports.strip().split("\n")
                # Sample across repos rather than taking just the first N lines.
                # Group by repo (first path component inside [...]) so the model
                # sees patterns from all instruments, not just the
                # alphabetically-first one.
                repo_groups: dict[str, list[str]] = {}
                for line in all_lines:
                    if line.startswith("["):
                        # [repo/file.lua] func(args) -> repo = "repo"
                        repo_key = line.split("/")[0].lstrip("[")
                        repo_groups.setdefault(repo_key, []).append(line)
                    elif line.startswith("---"):
                        repo_groups.setdefault("__header__", []).append(line)

                if len(repo_groups) <= 2:
                    # Single repo (+ header) — just take first 40 lines
                    sampled = all_lines[:40]
                else:
                    budget = 60
                    # Reserve 1 line for the header, distribute rest across repos
                    repo_keys = [k for k in repo_groups if k != "__header__"]
                    per_repo = max(3, (budget - 1) // len(repo_keys))
                    sampled = []
                    # Header first
                    if "__header__" in repo_groups:
                        sampled.extend(repo_groups["__header__"][:1])
                    for key in repo_keys:
                        sampled.extend(repo_groups[key][:per_repo])
                    # Trim to budget
                    sampled = sampled[:budget]

                sections.append("### Known Functions (from codemap: " + name + ")\n```\n" + "\n".join(sampled) + "\n```")
            if types:
                lines = types.strip().split("\n")[:30]
                sections.append("### Known Types (from codemap: " + name + ")\n```\n" + "\n".join(lines) + "\n```")
            
            if sections:
                all_parts.append("\n\n".join(sections))

        return "\n\n".join(all_parts) if all_parts else ""


# ---------------------------------------------------------------------------
# State map runner
# ---------------------------------------------------------------------------

class StateMap:
    """Runs the domain's state-map generator and holds the result."""

    def __init__(self, domain: Domain, workspace: Path):
        self.domain = domain
        self.workspace = workspace
        self.data: dict = {}

    def generate(self) -> "StateMap":
        """Run state-gen.sh or state-gen.py and parse JSON output."""
        script = self.domain.state_gen
        if script is None:
            raise ConductorError("STATE_GEN_MISSING", "No state-gen script found")

        cmd = ["bash", str(script)] if script.suffix == ".sh" else [
            sys.executable, str(script)
        ]

        env = os.environ.copy()
        env["CONDUCTOR_WORKSPACE"] = str(self.workspace)
        env["CONDUCTOR_DOMAIN"] = self.domain.id

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30,
                env=env,
            )
        except subprocess.TimeoutExpired:
            raise ConductorError(
                "STATE_GEN_TIMEOUT",
                f"State generator timed out after 30s",
            )

        if result.returncode != 0:
            raise ConductorError(
                "STATE_GEN_FAILED",
                f"State generator exited {result.returncode}",
                result.stderr[:500],
            )

        stdout = result.stdout.strip()
        if not stdout:
            raise ConductorError(
                "STATE_GEN_EMPTY",
                "State generator produced no output",
            )

        try:
            self.data = json.loads(stdout)
        except json.JSONDecodeError as e:
            raise ConductorError(
                "STATE_GEN_INVALID",
                f"State generator output is not valid JSON: {e}",
                stdout[:500],
            )

        return self

    def compact(self, max_chars: int = 4000) -> str:
        """Return a compact, model-facing JSON string of the state map.

        Truncates long string values and limits array lengths so the state
        map fits within the orchestration context budget.

        The result is ALWAYS valid JSON (D11 fix).

        D11: this used to truncate the RENDERED text at a raw character
        offset and append "... (truncated)". That produced INVALID JSON past
        a measured threshold of 18 scenes, so the model silently received
        malformed input. A live 15-scene project had three to spare.

        The fix is structure-aware rather than byte-aware:

          - Lists are trimmed by dropping the TAIL, and the omitted count is
            recorded (a sibling "_omitted" key, or an inline marker) so the
            omission is VISIBLE to the model instead of silent.
          - The longest list in the tree is trimmed repeatedly until the
            rendered JSON fits the budget.
          - If even that does not fit, the output degrades to a summary
            object that is still valid JSON and still states what was left
            out -- NEVER a byte-truncated fragment.

        The old list cap also dropped items past 20 with no indication at
        all, so the model could believe a truncated list was complete. That
        is now reported too.
        """
        def truncate(obj, depth=0):
            if depth > 5:
                return "..."
            if isinstance(obj, str):
                return obj[:200] + "..." if len(obj) > 200 else obj
            if isinstance(obj, list):
                # Cap the list, but do NOT append an inline marker string
                # here: a string at the tail gets destroyed by the later
                # tail-trimming, which silently loses the accounting. The
                # omission is recorded as a sibling key instead, below.
                return [truncate(item, depth + 1) for item in obj[:MAX_LIST_ITEMS]]
            if isinstance(obj, dict):
                out = {}
                for k, v in obj.items():
                    out[k] = truncate(v, depth + 1)
                    # Record how many items the list cap dropped, as a
                    # sibling key. This is VISIBLE to the model and survives
                    # tail-trimming, which a marker string at the tail would
                    # not.
                    if isinstance(v, list) and len(v) > MAX_LIST_ITEMS:
                        out[f"{k}_omitted"] = len(v) - MAX_LIST_ITEMS
                return out
            return obj

        compacted = truncate(self.data)
        text = json.dumps(compacted, indent=2, ensure_ascii=False)
        if len(text) <= max_chars:
            return text

        # --- Structure-aware shrinking -----------------------------------
        notes = []

        def all_lists(o, path=()):
            """Yield every (containing_dict, key, list, path) in the tree.

            The containing dict matters: the trim must mutate the dict that
            actually holds the list. An earlier version mutated the
            top-level dict instead, which left the real data untouched while
            adding a stray key -- the output GREW instead of shrinking.

            The scene list lives nested inside a list of dicts
            (projects[0].scenes), so the traversal must descend through both
            dicts and list elements.
            """
            if isinstance(o, dict):
                for k, v in list(o.items()):
                    if isinstance(v, list):
                        yield (o, k, v, path)
                        for i, item in enumerate(v):
                            yield from all_lists(item, path + (k, i))
                    else:
                        yield from all_lists(v, path + (k,))
            elif isinstance(o, list):
                for i, v in enumerate(o):
                    yield from all_lists(v, path + (i,))

        def rendered(o):
            return len(json.dumps(o, indent=2, ensure_ascii=False))

        def trim_once(o):
            """Trim the longest list in the tree. Returns True if it trimmed."""
            candidates = [
                (parent, key, val, path)
                for parent, key, val, path in all_lists(o)
                if len(val) > 1
            ]
            if not candidates:
                return False
            # Prefer the longest list; tie-break on path+key for determinism.
            parent, key, val, path = max(
                candidates, key=lambda t: (len(t[2]), str(t[3]) + t[1])
            )
            # Drop from the tail, keeping the head (most recent first).
            keep = max(0, len(val) - max(1, len(val) // 4))
            dropped_now = len(val) - keep
            parent[key] = val[:keep]
            # ACCUMULATE the omission count: a list may be trimmed more than
            # once, and the sibling key may already carry a count from the
            # earlier list cap. Overwriting would lose one of them.
            already = parent.get(f"{key}_omitted", 0)
            if not isinstance(already, int):
                already = 0
            parent[f"{key}_omitted"] = already + dropped_now
            notes.append({
                "path": ".".join(str(p) for p in path) + "." + key,
                "kept": keep,
                "omitted_now": dropped_now,
                "omitted_total": already + dropped_now,
            })
            return True

        guard = 0
        while rendered(compacted) > max_chars and guard < 500:
            guard += 1
            if not trim_once(compacted):
                break

        text = json.dumps(compacted, indent=2, ensure_ascii=False)

        if len(text) > max_chars:
            # Still too big after structural trimming: fall back to a summary
            # that is still valid JSON and still says what was left out.
            # NEVER emit a byte-truncated fragment -- that is D11.
            fallback = {
                "domain": self.data.get("domain", "unknown"),
                "timestamp": self.data.get("timestamp"),
                "note": (
                    "State map exceeded the context budget even after "
                    "structural trimming. A summary is shown instead; use a "
                    "targeted action (e.g. review_state) for details."
                ),
                "omitted_sections": notes,
            }
            text = json.dumps(fallback, indent=2, ensure_ascii=False)

        return text


# ---------------------------------------------------------------------------
# Gate executor
# ---------------------------------------------------------------------------

class GateExecutor:
    """Runs named decision gates and reports pass/fail."""

    def __init__(self, domain: Domain, workspace: Path):
        self.domain = domain
        self.workspace = workspace
        self.results: list[dict] = []

    def run_gates(
        self,
        gate_names: list[str],
        context: dict,
    ) -> tuple[bool, list[dict]]:
        """Run a list of named gates. Returns (all_passed, gate_results).

        context contains values that gates can reference:
          - action_id: the action that was just executed
          - stdout: captured stdout from the action
          - stderr: captured stderr from the action
          - exit_code: exit code from the action
          - output_path: path to output file if the action produced one
          - params: the params that were passed to the action
        """
        results = []
        all_passed = True

        for name in gate_names:
            result = self._run_single_gate(name, context)
            results.append(result)
            if not result["passed"]:
                all_passed = False

        self.results.extend(results)
        return all_passed, results

    def _run_single_gate(self, name: str, context: dict) -> dict:
        """Run a single gate by name.

        Gates can be:
          1. A script in gates/<name>.sh or gates/<name>.py
          2. A built-in gate (scene_file_exists, valid_json_output, exit_zero)
          3. An inline command in the manifest (gate definition with "command")
        """
        result = {"name": name, "passed": False, "detail": ""}

        # Check for inline gate definition in manifest
        inline = None
        for gate_def in self.domain.manifest.get("gate_definitions", []):
            if gate_def.get("name") == name:
                inline = gate_def
                break

        # Try to find gate script
        gate_script = None
        if self.domain.gates_dir:
            sh_path = self.domain.gates_dir / f"{name}.sh"
            py_path = self.domain.gates_dir / f"{name}.py"
            if sh_path.exists():
                gate_script = sh_path
            elif py_path.exists():
                gate_script = py_path

        # Try shared hook library (~/.openclaw/workspace/hooks/)
        # This lets any domain reference hooks like lua-syntax-check,
        # js-lint-check, ts-type-check, etc. as gates without copying them.
        # Hooks expect a file path as $1, so we pass the output_path from
        # the gate context.
        hook_script = None
        if not gate_script and not inline:
            hooks_dir = Path.home() / ".openclaw" / "workspace" / "hooks"
            hook_path = hooks_dir / f"{name}.sh"
            if hook_path.exists():
                hook_script = hook_path

        # Built-in gates
        if name == "exit_zero" and not gate_script and not hook_script and not inline:
            passed = context.get("exit_code", 1) == 0
            result["passed"] = passed
            result["detail"] = f"exit_code={context.get('exit_code', '?')}"
            return result

        if name == "valid_json_output" and not gate_script and not inline:
            stdout = context.get("stdout", "").strip()
            try:
                json.loads(stdout)
                result["passed"] = True
            except json.JSONDecodeError:
                result["passed"] = False
                result["detail"] = "stdout is not valid JSON"
            return result

        # Run gate script
        if gate_script:
            return self._run_gate_script(gate_script, context, result)

        # Run hook script (shared hook library)
        # Hooks take a file path as $1 — pass output_path from context.
        if hook_script:
            return self._run_hook_as_gate(hook_script, context, result)

        # Run inline gate command
        if inline and "command" in inline:
            return self._run_inline_gate(inline, context, result)

        # Unknown gate
        result["passed"] = False
        result["detail"] = f"Gate '{name}' not found and not a built-in"
        return result

    def _run_gate_script(
        self, script: Path, context: dict, result: dict
    ) -> dict:
        """Run a gate script (.sh or .py) with context.

        Context is written to a temp JSON file and its path is passed via
        the CONDUCTOR_GATE_CONTEXT_FILE env var. This avoids env-var
        size/corruption issues on macOS where large JSON values can be
        dropped or truncated when passed through subprocess env.
        """
        import tempfile

        env = os.environ.copy()
        env["CONDUCTOR_WORKSPACE"] = str(self.workspace)

        # Write context to temp file instead of env var
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, prefix="gate_ctx_"
        ) as f:
            json.dump(context, f)
            ctx_file = f.name
        env["CONDUCTOR_GATE_CONTEXT_FILE"] = ctx_file

        # Also set individual scalar context fields as env vars
        for key, val in context.items():
            if isinstance(val, (str, int, float, bool)):
                env[f"GATE_{key.upper()}"] = str(val)

        # Flatten params into GATE_PARAM_<KEY> env vars
        params = context.get("params", {})
        if isinstance(params, dict):
            for pkey, pval in params.items():
                if isinstance(pval, (str, int, float, bool)):
                    env[f"GATE_PARAM_{pkey.upper()}"] = str(pval)

        cmd = ["bash", str(script)] if script.suffix == ".sh" else [
            sys.executable, str(script)
        ]

        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=15,
                env=env,
            )
        except subprocess.TimeoutExpired:
            result["detail"] = "Gate script timed out"
            return result
        finally:
            # Clean up temp file
            try:
                os.unlink(ctx_file)
            except OSError:
                pass

        result["passed"] = proc.returncode == 0
        if not result["passed"]:
            result["detail"] = (proc.stderr or proc.stdout)[:300]
        return result

    def _run_hook_as_gate(
        self, hook: Path, context: dict, result: dict
    ) -> dict:
        """Run a shared hook library script as a conductor gate.

        Hook scripts (from ~/.openclaw/workspace/hooks/) expect a file
        path as $1 — the file to validate. We extract the output_path
        from the gate context and pass it as the first argument.

        Context env vars (CONDUCTOR_WORKSPACE, GATE_* etc.) are also set
        so hooks can optionally use them for richer validation.
        """
        import tempfile

        # Determine the file path to pass to the hook
        file_path = context.get("output_path", "")
        if not file_path:
            # Fall back to params that might contain a file path
            params = context.get("params", {})
            for key in ("file", "path", "output", "scene_file"):
                if key in params and isinstance(params[key], str):
                    file_path = params[key]
                    break

        if not file_path:
            result["passed"] = False
            result["detail"] = (
                f"Hook '{hook.name}' requires a file path but no "
                f"output_path in gate context"
            )
            return result

        env = os.environ.copy()
        env["CONDUCTOR_WORKSPACE"] = str(self.workspace)

        # Also set individual scalar context fields as env vars
        for key, val in context.items():
            if isinstance(val, (str, int, float, bool)):
                env[f"GATE_{key.upper()}"] = str(val)

        # Write context to temp file for hooks that want full context
        ctx_file = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", suffix=".json", delete=False, prefix="hook_ctx_"
            ) as f:
                json.dump(context, f)
                ctx_file = f.name
            env["CONDUCTOR_GATE_CONTEXT_FILE"] = ctx_file

            proc = subprocess.run(
                ["bash", str(hook), file_path],
                capture_output=True,
                text=True,
                timeout=30,
                env=env,
            )
        except subprocess.TimeoutExpired:
            result["detail"] = f"Hook '{hook.name}' timed out (30s)"
            return result
        finally:
            if ctx_file:
                try:
                    os.unlink(ctx_file)
                except OSError:
                    pass

        result["passed"] = proc.returncode == 0
        if not result["passed"]:
            result["detail"] = (proc.stderr or proc.stdout)[:300]
        else:
            # Include any stdout as detail (some hooks print SKIP messages)
            detail = proc.stdout.strip()[:200]
            result["detail"] = detail if detail else "passed"
        return result

    def _run_inline_gate(
        self, gate_def: dict, context: dict, result: dict
    ) -> dict:
        """Run an inline gate command from the manifest."""
        command = gate_def["command"]
        # Substitute context variables
        for key, val in context.items():
            placeholder = "{{" + key + "}}"
            if isinstance(val, (str, int, float, bool)):
                command = command.replace(placeholder, str(val))

        env = os.environ.copy()
        env["CONDUCTOR_WORKSPACE"] = str(self.workspace)

        try:
            proc = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=15,
                env=env,
            )
        except subprocess.TimeoutExpired:
            result["detail"] = "Inline gate timed out"
            return result

        result["passed"] = proc.returncode == 0
        if not result["passed"]:
            result["detail"] = (proc.stderr or proc.stdout)[:300]
        return result


# ---------------------------------------------------------------------------
# Action executor
# ---------------------------------------------------------------------------

def substitute_params_safely(template: str, params: dict) -> tuple[str, dict]:
    """Substitute {{param}} placeholders WITHOUT letting values reach the shell parser.

    Security fix for D10 (proven exploitable 2026-10-28).

    The previous implementation did a naive ``str.replace()`` of the raw value
    into the command string, then ran it through the shell. A param value of
    ``$(touch /tmp/marker)`` was therefore EXECUTED by the shell. The
    ``story-idea`` domain's ``mktemp``/``--idea-file`` mitigation did not close
    this, because substitution happened before the temp file was written and
    the payload sat inside a double-quoted string.

    The fix: substitute a shell VARIABLE REFERENCE and pass the actual value
    through the subprocess environment. The shell expands the variable during
    execution, after it has finished parsing the command, so the value is
    never interpreted as syntax.

    Quoting context matters. Existing manifests quote some params
    (``--query "{{query}}"``) and not others (``--project {{project}}``).
    Substituting a quoted reference into an already-quoted slot would yield
    ``""${VAR}""``, which word-splits and breaks the argument. So we detect
    whether each placeholder is already inside double quotes and adapt:

      - already quoted -> substitute ``${VAR}`` (the template supplies quotes,
        so the value stays a single argument and is not word-split)
      - not quoted     -> substitute ``"${VAR}"`` (we supply the quotes)

    Returns (command, env_overrides).
    """
    env_overrides: dict[str, str] = {}
    if not template:
        return template, env_overrides

    # ── Legacy placeholder form: ${SYNTAXIS_PARAM_NAME} ────────────────────
    #
    # The substitution below emits `${SYNTAXIS_PARAM_<KEY>}` into the command
    # template. Several live flow specs used that EMITTED form directly in
    # their templates, which this function never recognized: the placeholder
    # passed through untouched and the shell expanded it to an empty string.
    #
    # Measured 2026-10-29 on flow 'story-idea-world-domain': the
    # list_world_domains step "passed" while silently listing the DEFAULT
    # project (empty --project), and build_world_domain then failed with
    # "Error: --domain <name>, --all, or --list-domains required" because
    # --domain had been expanded to empty.
    #
    # So the flow promoted to demonstrate D16 was never actually
    # demonstrating D16. Support the legacy form as well.
    if "${SYNTAXIS_PARAM_" in template:
        # Build a reverse map: env name -> param key.
        env_to_key: dict[str, str] = {}
        for key in params:
            env_name = "SYNTAXIS_PARAM_" + re.sub(r"[^A-Za-z0-9_]", "_", str(key)).upper()
            env_to_key[env_name] = key

        def _legacy(m: "re.Match[str]") -> str:
            env_name = m.group(1)
            if env_name not in env_to_key:
                return m.group(0)  # unknown param: leave it alone
            key = env_to_key[env_name]
            val = params[key]
            if isinstance(val, bool):
                text = "true" if val else "false"
            elif val is None:
                text = ""
            else:
                text = str(val)
            env_overrides[env_name] = text
            # Keep it inside the shell variable form so the value still
            # arrives through the environment, never through the parser.
            return '"${%s}"' % env_name

        template = re.sub(r'"?\$\{(SYNTAXIS_PARAM_[A-Za-z0-9_]+)\}"?', _legacy, template)

    if "}}" not in template:
        return template, env_overrides

    # Find each placeholder and determine whether it sits inside double quotes.
    # We scan the template once, tracking quote state as we go.
    out = []
    i = 0
    n = len(template)
    in_quotes = False
    while i < n:
        if template[i] == '"':
            in_quotes = not in_quotes
            out.append(template[i])
            i += 1
            continue
        if template[i] == "{" and template[i:i + 2] == "{{":
            close = template.find("}}", i)
            if close == -1:
                out.append(template[i])
                i += 1
                continue
            key = template[i + 2:close]
            if key in params:
                val = params[key]
                if isinstance(val, bool):
                    text = "true" if val else "false"
                elif val is None:
                    text = ""
                else:
                    text = str(val)
                env_name = "SYNTAXIS_PARAM_" + re.sub(r"[^A-Za-z0-9_]", "_", key).upper()
                env_overrides[env_name] = text
                out.append("${%s}" % env_name if in_quotes else '"${%s}"' % env_name)
                i = close + 2
                continue
        out.append(template[i])
        i += 1

    return "".join(out), env_overrides


class ActionExecutor:
    """Validates and executes actions selected by the model."""

    def __init__(self, domain: Domain, workspace: Path, timeout: int = 600):
        self.domain = domain
        self.workspace = workspace
        self.timeout = timeout

    def validate(self, action_response: dict) -> dict:
        """Validate the model's action response against the manifest.

        Expected model output format:
          {"action": "<action_id>", "params": {...}, "reasoning": "..."}

        Returns the validated action dict with resolved params.
        Raises ActionValidationError on any problem.
        """
        if not isinstance(action_response, dict):
            raise ActionValidationError(
                "ACTION_INVALID",
                "Model output is not a JSON object",
            )

        action_id = action_response.get("action")
        if not action_id:
            raise ActionValidationError(
                "ACTION_MISSING",
                "Model output missing 'action' field",
            )

        if action_id == "done":
            return {"action": "done", "params": {}, "reasoning": ""}

        if action_id == "help":
            return {"action": "help", "params": {}, "reasoning": ""}

        action = self.domain.action_by_id(action_id)
        if not action:
            raise ActionValidationError(
                "ACTION_NOT_FOUND",
                f"Unknown action: '{action_id}'. "
                f"Available: {', '.join(a['id'] for a in self.domain.actions)}",
            )

        params = action_response.get("params", {})
        if not isinstance(params, dict):
            raise ActionValidationError(
                "PARAMS_INVALID",
                "'params' must be a JSON object",
            )

        # Validate required params
        param_schema = action.get("params", {})
        for pname, pspec in param_schema.items():
            if pspec.get("required") and pname not in params:
                raise ActionValidationError(
                    "PARAM_MISSING",
                    f"Action '{action_id}' requires param '{pname}'",
                )
            if pname in params:
                ptype = pspec.get("type", "string")
                if not self._check_type(params[pname], ptype):
                    raise ActionValidationError(
                        "PARAM_TYPE",
                        f"Param '{pname}' must be {ptype}, got "
                        f"{type(params[pname]).__name__}",
                    )
            elif "default" in pspec:
                params[pname] = pspec["default"]

        return {
            "action": action_id,
            "params": params,
            "reasoning": action_response.get("reasoning", ""),
            "_action_def": action,
        }

    def _check_type(self, val: Any, expected: str) -> bool:
        type_map = {
            "string": str,
            "integer": int,
            "boolean": bool,
            "array": list,
            "object": dict,
        }
        py_type = type_map.get(expected)
        if py_type is None:
            return True  # unknown type — don't block
        # bool is a subclass of int in Python, handle separately
        if expected == "integer" and isinstance(val, bool):
            return False
        return isinstance(val, py_type)

    def execute(self, validated: dict) -> dict:
        """Execute the validated action.

        Returns a dict with:
          - stdout, stderr, exit_code
          - output_path (if the action writes a file)
          - duration (seconds)
          - timed_out (bool)
        """
        action_def = validated["_action_def"]
        command_template = action_def["execute"]
        params = validated["params"]

        # Substitute params into command template.
        # D10: values are passed via the environment, never spliced into the
        # command string, so shell metacharacters in a value are inert.
        command, param_env = substitute_params_safely(command_template, params)

        # Expand home directory
        command = command.replace("~/", str(Path.home()) + "/")

        # Determine working directory
        cwd = self.workspace

        # Check for explicit cwd in action def
        if "cwd" in action_def:
            cwd_explicit = action_def["cwd"].replace("~/", str(Path.home()) + "/")
            cwd = Path(cwd_explicit)
            if not cwd.is_absolute():
                cwd = self.workspace / cwd

        timeout = action_def.get("timeout", self.timeout)

        start = time.time()
        result = {
            "stdout": "",
            "stderr": "",
            "exit_code": -1,
            "duration": 0,
            "timed_out": False,
            "command": command,
        }

        env = os.environ.copy()
        env.update(param_env)

        try:
            proc = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=timeout,
                cwd=str(cwd),
                env=env,
            )
            result["stdout"] = proc.stdout
            result["stderr"] = proc.stderr
            result["exit_code"] = proc.returncode
        except subprocess.TimeoutExpired:
            result["timed_out"] = True
            result["stderr"] = f"Action timed out after {timeout}s"
        except Exception as e:
            result["stderr"] = f"Execution error: {e}"

        result["duration"] = round(time.time() - start, 2)
        return result


# ---------------------------------------------------------------------------
# Model interface
# ---------------------------------------------------------------------------

class ModelInterface:
    """Talks to a local LLM via the OpenAI-compatible /v1/chat/completions API.

    Works with any OpenAI-compatible endpoint: Ollama (port 11434),
    llama.cpp / Muse Glimmer (port 4211), Polly-Router (port 4200), etc.
    """

    def __init__(
        self,
        url: str,
        model: str,
        max_tokens: int = 4096,
        temperature: float = 0.4,
        timeout: int = 120,
    ):
        self.url = url.rstrip("/")
        self.model = model
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.timeout = timeout
        self.messages: list[dict] = []

    def _list_available_models(self) -> list[str]:
        """Return the model ids the endpoint is actually serving.

        Used to make a wrong-model-name error self-explaining. A server
        started with `mlx_lm server --model <path>` keys on that EXACT
        path, so a short alias like "conductor-router-v2" is rejected with
        a 401 that reads like an auth failure.
        """
        import urllib.request
        import urllib.error

        base = self.url.rstrip("/")
        if base.endswith("/v1"):
            base = base[:-3]
        try:
            with urllib.request.urlopen(f"{base}/v1/models", timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except Exception:
            return []
        out = []
        for m in data.get("data", []) or []:
            mid = m.get("id")
            if mid:
                out.append(mid)
        return out

    def chat(self, system_prompt: str, user_message: str) -> str:
        """Send a chat completion request and return the model's response text.

        Each call is stateless — the system prompt already contains the full
        orchestration history (state map, goal, prior steps). We do NOT
        accumulate messages across calls, because that would duplicate the
        history and balloon the prompt to 50K+ tokens by step 2.
        """
        import urllib.request
        import urllib.error

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            "max_tokens": self.max_tokens,
            "temperature": self.temperature,
            "stream": False,
        }

        url = self.url
        # Accept either a bare API base (http://host:port) or the OpenAI
        # v1 base (http://host:port/v1). ModelInterface always targets the
        # /v1/chat/completions endpoint, so strip a trailing /v1 to avoid
        # doubling it.
        if url.rstrip("/").endswith("/v1"):
            url = url.rstrip("/")[:-3]
        url = f"{url}/v1/chat/completions"
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                body = resp.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            # A wrong model name is the most common mistake here, and the
            # server's own error is unhelpful: mlx_lm answers 401 for an
            # unknown model, which reads like an auth problem rather than
            # "that model is not loaded".
            #
            # Measured 2026-12-18: after promoting conductor-router-v2, a
            # caller passing "conductor-router-v2" got "HTTP Error 404:
            # Not Found" with no hint that the MLX server keys on the FULL
            # model path. It is the same trap v1 had.
            #
            # So on an HTTP error, ask the endpoint which models it has and
            # include them in the message.
            available = self._list_available_models()
            hint = ""
            if available:
                hint = ("\n  available models:\n" + "".join(f"    {m}\n" for m in available))
            raise ConductorError(
                "MODEL_UNREACHABLE",
                f"Model request failed at {url}: HTTP {e.code} {e.reason}.{hint}"
                f"  (an mlx_lm server accepts ONLY the exact model path it was"
                f" started with)",
            )
        except urllib.error.URLError as e:
            raise ConductorError(
                "MODEL_UNREACHABLE",
                f"Cannot reach model at {url}: {e}",
            )
        except Exception as e:
            raise ConductorError(
                "MODEL_ERROR",
                f"Model request failed: {e}",
            )

        try:
            data = json.loads(body)
        except json.JSONDecodeError:
            raise ConductorError(
                "MODEL_RESPONSE_INVALID",
                f"Model returned non-JSON: {body[:300]}",
            )

        # OpenAI-compatible response format: choices[0].message.content
        choices = data.get("choices", [])
        if not choices:
            raise ConductorError(
                "MODEL_EMPTY_RESPONSE",
                f"Model returned no choices: {body[:300]}",
            )

        message = choices[0].get("message", {})
        content = message.get("content", "").strip()

        if not content:
            raise ConductorError(
                "MODEL_EMPTY_RESPONSE",
                "Model returned empty content. This usually means the model ran out of tokens before producing output. Try increasing --max-tokens or using a different model.",
            )

        self.messages.append({"role": "assistant", "content": content})
        return content


# ---------------------------------------------------------------------------
# Prompt builder
# ---------------------------------------------------------------------------

class PromptBuilder:
    """Assembles the system prompt and action menu for the model."""

    @staticmethod
    def system_prompt(
        domain: Domain,
        state_map: str,
        goal: str,
        step: int,
        max_steps: int,
        history: list[dict],
    ) -> str:
        """Build the system prompt for the current orchestration step."""
        actions_desc = PromptBuilder._format_actions(domain.actions)
        decision_desc = PromptBuilder._format_decisions(domain.decision_points())
        history_str = PromptBuilder._format_history(history)
        extra = domain.system_prompt_extra()
        codemap = domain.codemap_context()
        codemap_section = f"\n## CODEMAP CONTEXT\n\n{codemap}\n\n" if codemap else ""

        return textwrap.dedent(f"""\
            You are an orchestration agent. You orchestrate a multi-step pipeline by selecting actions from a fixed action menu.

            ## DOMAIN: {domain.domain_name}

            {domain.description}

            ## CURRENT STATE

            {state_map}
{codemap_section}            ## GOAL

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

            {history_str if history_str else "(no actions taken yet)"}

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

    @staticmethod
    def _format_actions(actions: list[dict]) -> str:
        parts = []
        for a in actions:
            params_desc = ""
            param_schema = a.get("params", {})
            if param_schema:
                param_parts = []
                for pname, pspec in param_schema.items():
                    req = "required" if pspec.get("required") else "optional"
                    ptype = pspec.get("type", "string")
                    default = pspec.get("default", "")
                    default_str = f", default: {default}" if default != "" else ""
                    param_parts.append(
                        f"    \"{pname}\": {ptype} ({req}{default_str})"
                    )
                params_desc = "\n  Params:\n" + "\n".join(param_parts)
            else:
                params_desc = "\n  Params: none"

            gates = ", ".join(a.get("gates", [])) or "none"
            parts.append(
                f"- **{a['id']}**: {a['description']}\n"
                f"  Gates: {gates}{params_desc}"
            )
        return "\n\n".join(parts)

    @staticmethod
    def _format_decisions(decisions: list[dict]) -> str:
        if not decisions:
            return ""
        parts = ["### Decision Points"]
        for d in decisions:
            auto = "automatic" if d.get("auto_decide") else "model decides"
            parts.append(
                f"- After **{d.get('after', '?')}**: {d.get('question', '?')} ({auto})"
            )
        return "\n".join(parts)

    @staticmethod
    def _format_history(history: list[dict]) -> str:
        if not history:
            return ""
        parts = []
        for h in history:
            step = h.get("step", "?")
            action = h.get("action", "?")
            exit_code = h.get("exit_code", "?")
            gates = h.get("gates", [])
            gate_summary = "all passed" if gates and all(
                g.get("passed") for g in gates
            ) else "some failed" if gates else "none"
            stdout = h.get("stdout", "")
            stdout_len = len(stdout)
            stderr_preview = h.get("stderr", "")[:200]
            parts.append(
                f"[step {step}] action={action} exit={exit_code} "
                f"gates={gate_summary} stdout={stdout_len} chars"
            )
            # D12: the model must see WHAT the action produced, not just how
            # many characters it produced. The content was already stored in
            # history (stdout[:2000]) and simply never rendered, so the model
            # could not tell whether a goal had been met.
            #
            # Measured 2026-11-02: with stdout reduced to a char count, a
            # delegation for a goal satisfied by ONE action looped for 20
            # steps because the model could not see that the action had
            # already produced the answer.
            #
            # A bounded tail keeps the prompt in check (this history grows
            # with every step) while giving the model what it needs.
            if stdout:
                tail = stdout[-HISTORY_STDOUT_TAIL:]
                if len(stdout) > HISTORY_STDOUT_TAIL:
                    tail = "...(truncated)..." + tail
                parts.append(f"  output: {tail}")
            if stderr_preview:
                parts.append(f"  stderr: {stderr_preview}")
        return "\n".join(parts)

    @staticmethod
    def extract_action_json(text: str) -> dict:
        """Extract a JSON object from the model's response text.

        Handles:
        - Pure JSON responses
        - JSON wrapped in ```json ... ``` code blocks
        - JSON embedded in prose (extracts the first {...} block)
        """
        text = text.strip()

        # Try direct parse first
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass

        # Try code block
        code_block = re.search(r"```(?:json)?\s*\n?(.*?)\n?```", text, re.S)
        if code_block:
            try:
                return json.loads(code_block.group(1).strip())
            except json.JSONDecodeError:
                pass

        # Try first JSON object in text
        first_brace = text.find("{")
        last_brace = text.rfind("}")
        if first_brace != -1 and last_brace != -1 and last_brace > first_brace:
            candidate = text[first_brace : last_brace + 1]
            try:
                return json.loads(candidate)
            except json.JSONDecodeError:
                pass

        raise ActionValidationError(
            "ACTION_PARSE_FAILED",
            f"Could not extract JSON from model response: {text[:300]}",
        )


# ---------------------------------------------------------------------------
# Conductor — the core loop
# ---------------------------------------------------------------------------

class Conductor:
    """The main orchestration loop.

    Loads a domain, generates state, talks to the model, executes actions,
    runs gates, and loops until done or max steps.
    """

    def __init__(
        self,
        domain: Domain,
        workspace: Path,
        model: ModelInterface,
        goal: str,
        max_steps: int = 20,
        step_timeout: int = 600,
        completion: Optional[str] = None,
        is_router: bool = False,
        enable_traces: bool = False,
        trace_dir: Optional[Path] = None,
    ):
        self.domain = domain
        self.workspace = workspace
        self.model = model
        self.goal = goal
        self.max_steps = max_steps
        self.step_timeout = step_timeout
        # A deterministic condition the CONDUCTOR evaluates to decide the goal
        # is met. When set, the model no longer has to choose `done` -- the
        # conductor ends the run itself. See evaluate_completion().
        self.completion = completion
        self.history: list[dict] = []
        self.step = 0
        # Repeat-guard state.
        self._last_action_id: str | None = None
        self._consecutive_repeats = 0
        self.is_router = is_router
        self.enable_traces = enable_traces
        self.trace_dir = trace_dir or Path(
            "~/.openclaw/workspace/main/syntaxis/finetuning/datasets/real-traces"
        ).expanduser()
        self._trace_path: Optional[Path] = None
        if self.enable_traces:
            self.trace_dir.mkdir(parents=True, exist_ok=True)
            today = datetime.now(timezone.utc).strftime("%Y%m%d")
            self._trace_path = self.trace_dir / f"conductor-traces-{today}.jsonl"

    def _write_trace(
        self,
        *,
        system_prompt: str,
        user_message: str,
        model_response: str,
        parsed_action: Optional[str] = None,
        parsed_params: Optional[dict] = None,
        reasoning: Optional[str] = None,
        outcome: str,
        gate_results: Optional[list[dict]] = None,
        ground_truth: Optional[str] = None,
    ) -> None:
        """Append a single-step trace record for router-model runs.

        Traces live in
        ~/.openclaw/workspace/main/syntaxis/finetuning/datasets/real-traces/
        and are the raw material for the next retraining round.
        """
        if not self.enable_traces or not self._trace_path:
            return
        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "domain": self.domain.id,
            "goal": self.goal,
            "step": self.step,
            "max_steps": self.max_steps,
            "system_prompt": system_prompt,
            "user_message": user_message,
            "model_response": model_response,
            "parsed_action": parsed_action,
            "parsed_params": parsed_params or {},
            "reasoning": reasoning,
            "ground_truth": ground_truth,
            "outcome": outcome,
            "gate_results": gate_results or [],
        }
        try:
            with self._trace_path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
        except Exception as e:
            print(f"[conductor] trace write warning: {e}")

    def run(self, dry_run: bool = False) -> dict:
        """Run the orchestration loop. Returns a summary dict."""
        print(f"[conductor] domain={self.domain.id} goal={self.goal!r}")
        print(f"[conductor] model={self.model.model} workspace={self.workspace}")
        print(f"[conductor] max_steps={self.max_steps} dry_run={dry_run}")
        print()

        while self.step < self.max_steps:
            self.step += 1
            print(f"--- step {self.step} ---")

            # 1. Generate fresh state map
            try:
                state_map = StateMap(self.domain, self.workspace).generate()
            except ConductorError as e:
                print(f"[conductor] state map error: {e}")
                return self._summary(error=e)

            state_compact = state_map.compact()
            print(f"[conductor] state map: {len(state_compact)} chars")

            # 2. Build system prompt
            system_prompt = PromptBuilder.system_prompt(
                domain=self.domain,
                state_map=state_compact,
                goal=self.goal,
                step=self.step,
                max_steps=self.max_steps,
                history=self.history,
            )

            # 3. Build the user message.
            if self.history:
                user_msg = (
                    f"Step {self.step}. Goal: {self.goal}\n\n"
                    f"You have already run {len(self.history)} step(s) -- see the "
                    f"orchestration history above for what each one produced. "
                    f"If the GOAL is already achieved, respond with "
                    f'{{"action": "done"}} and stop. Otherwise select the next '
                    f"action that advances the goal."
                )
            else:
                user_msg = (
                    f"Step {self.step}. Select the next action to achieve: {self.goal}"
                )

            # 3a. Dry-run mode.
            if dry_run:
                if self.is_router:
                    # For router models, dry-run still calls the endpoint so
                    # integration can be verified, but no action is executed.
                    print("[conductor] DRY RUN — calling router model, will not execute")
                    try:
                        raw_response = self.model.chat(system_prompt, user_msg)
                    except ConductorError as e:
                        print(f"[conductor] model error: {e}")
                        return self._summary(error=e)
                    print(f"[conductor] model response: {raw_response[:200]}...")
                    try:
                        action_json = PromptBuilder.extract_action_json(raw_response)
                        validated = ActionExecutor(
                            self.domain, self.workspace, self.step_timeout
                        ).validate(action_json)
                    except ActionValidationError as e:
                        print(f"[conductor] validation error: {e.code}: {e}")
                        self._write_trace(
                            system_prompt=system_prompt,
                            user_message=user_msg,
                            model_response=raw_response,
                            outcome="validation_error",
                        )
                        return self._summary(error=e)
                    action_id = validated["action"]
                    print(
                        f"[conductor] DRY RUN — selected action: {action_id} "
                        f"params={validated.get('params', {})}"
                    )
                    self._write_trace(
                        system_prompt=system_prompt,
                        user_message=user_msg,
                        model_response=raw_response,
                        parsed_action=action_id,
                        parsed_params=validated.get("params"),
                        reasoning=validated.get("reasoning"),
                        outcome="done" if action_id == "done" else "help" if action_id == "help" else "success",
                    )
                    return self._summary()
                # Non-router dry-run keeps the original behavior.
                print(f"[conductor] DRY RUN — would send prompt to model")
                print(f"[conductor] system prompt length: {len(system_prompt)} chars")
                print(f"[conductor] state map preview:")
                print(state_compact[:500])
                print("...")
                return self._summary()

            # 3b. Ask model for next action.
            try:
                raw_response = self.model.chat(system_prompt, user_msg)
            except ConductorError as e:
                print(f"[conductor] model error: {e}")
                return self._summary(error=e)

            print(f"[conductor] model response: {raw_response[:200]}...")

            # 4. Parse and validate action
            try:
                action_json = PromptBuilder.extract_action_json(raw_response)
                validated = ActionExecutor(
                    self.domain, self.workspace, self.step_timeout
                ).validate(action_json)
            except ActionValidationError as e:
                print(f"[conductor] validation error: {e.code}: {e}")
                self._write_trace(
                    system_prompt=system_prompt,
                    user_message=user_msg,
                    model_response=raw_response,
                    outcome="validation_error",
                )
                # Feed the error back to the model on the next step
                self.history.append({
                    "step": self.step,
                    "action": "(invalid)",
                    "error": f"{e.code}: {e}",
                    "stdout": "",
                    "stderr": str(e),
                    "exit_code": -1,
                    "gates": [],
                })
                continue

            action_id = validated["action"]
            print(f"[conductor] action: {action_id} params={validated.get('params', {})}")

            # 4b. Repeat guard: the same action N times in a row means the
            # model is stuck (it cannot reach a terminal state). Stop and
            # report it rather than burning the rest of the step budget.
            #
            # Only counts REPEATS of the same action -- a legitimate workflow
            # may run different actions, or the same action on different
            # parameters (a different project, a different scene).
            if action_id == self._last_action_id:
                self._consecutive_repeats += 1
            else:
                self._consecutive_repeats = 1
            self._last_action_id = action_id

            if self._consecutive_repeats >= MAX_CONSECUTIVE_REPEATS:
                msg = (
                    f"The model repeated action '{action_id}' "
                    f"{self._consecutive_repeats} times in a row without reaching a "
                    f"terminal state. Stopping to report non-convergence rather than "
                    f"exhausting the step budget."
                )
                print(f"[conductor] {msg}")
                self.history.append({
                    "step": self.step,
                    "action": action_id,
                    "params": validated.get("params", {}),
                    "reasoning": validated.get("reasoning", ""),
                    "stdout": "",
                    "stderr": msg,
                    "exit_code": -1,
                    "duration": 0.0,
                    "timed_out": False,
                    "gates": [],
                    "all_gates_passed": False,
                })
                return self._summary(error=ConductorError("NON_CONVERGENT", msg))

            # 5. Check for terminal actions
            if action_id == "done":
                print(f"[conductor] model says DONE")
                self._write_trace(
                    system_prompt=system_prompt,
                    user_message=user_msg,
                    model_response=raw_response,
                    parsed_action=action_id,
                    parsed_params=validated.get("params"),
                    reasoning=validated.get("reasoning"),
                    outcome="done",
                )
                self.history.append({
                    "step": self.step,
                    "action": "done",
                    "reasoning": validated.get("reasoning", ""),
                    "stdout": "",
                    "stderr": "",
                    "exit_code": 0,
                    "gates": [],
                })
                return self._summary()

            if action_id == "help":
                print(f"[conductor] model requests HELP")
                self._write_trace(
                    system_prompt=system_prompt,
                    user_message=user_msg,
                    model_response=raw_response,
                    parsed_action=action_id,
                    parsed_params=validated.get("params"),
                    reasoning=validated.get("reasoning"),
                    outcome="help",
                )
                # Re-run the loop — the model will see "help" in history
                self.history.append({
                    "step": self.step,
                    "action": "help",
                    "stdout": "",
                    "stderr": "",
                    "exit_code": 0,
                    "gates": [],
                })
                continue

            # 6. Execute the action
            executor = ActionExecutor(
                self.domain, self.workspace, self.step_timeout
            )
            exec_result = executor.execute(validated)
            print(
                f"[conductor] executed: exit={exec_result['exit_code']} "
                f"duration={exec_result['duration']}s"
            )
            if exec_result["stdout"]:
                preview = exec_result["stdout"][:200].replace("\n", " ")
                print(f"[conductor] stdout: {preview}...")
            if exec_result["stderr"]:
                print(f"[conductor] stderr: {exec_result['stderr'][:200]}")

            # 7. Run decision gates
            action_def = validated["_action_def"]
            gate_names = action_def.get("gates", [])
            gate_context = {
                "action_id": action_id,
                "stdout": exec_result["stdout"],
                "stderr": exec_result["stderr"],
                "exit_code": exec_result["exit_code"],
                "params": validated["params"],
                "workspace": str(self.workspace),
            }

            # Check for output_path in action def (for file-producing actions)
            if "output_path_template" in action_def:
                try:
                    output_path = action_def["output_path_template"]
                    for key, val in validated["params"].items():
                        output_path = output_path.replace(
                            "{{" + key + "}}", str(val)
                        )
                    output_path = output_path.replace("~/", str(Path.home()) + "/")
                    gate_context["output_path"] = output_path
                except Exception:
                    pass

            gate_executor = GateExecutor(self.domain, self.workspace)
            all_gates_passed, gate_results = gate_executor.run_gates(
                gate_names, gate_context
            )

            for gr in gate_results:
                status = "PASS" if gr["passed"] else "FAIL"
                print(f"[conductor] gate {gr['name']}: {status} — {gr.get('detail', '')}")

            # Trace the step outcome for router models.
            step_outcome = "success" if all_gates_passed else "gate_failed"
            self._write_trace(
                system_prompt=system_prompt,
                user_message=user_msg,
                model_response=raw_response,
                parsed_action=action_id,
                parsed_params=validated.get("params"),
                reasoning=validated.get("reasoning"),
                outcome=step_outcome,
                gate_results=gate_results,
            )

            # 8. Record history
            self.history.append({
                "step": self.step,
                "action": action_id,
                "params": validated.get("params", {}),
                "reasoning": validated.get("reasoning", ""),
                "stdout": exec_result["stdout"][:2000],
                "stderr": exec_result["stderr"][:500],
                "exit_code": exec_result["exit_code"],
                "duration": exec_result["duration"],
                "timed_out": exec_result["timed_out"],
                "gates": gate_results,
                "all_gates_passed": all_gates_passed,
            })

            # 8b. Deterministic completion check.
            #
            # When a completion condition is declared, the CONDUCTOR decides
            # the goal is met -- the model is not asked. Measured 2026-11-02:
            # qwen2.5:7b cannot distinguish "goal met" from "goal not met"
            # (identical answer either way), and qwen2.5-coder:32b converged
            # 0 times in 8 full runs. Asking a model a question it cannot
            # answer reliably is a design error.
            #
            # The condition is evaluated against the action that just ran.
            if self.completion:
                met = evaluate_completion(
                    self.completion,
                    action_id,
                    exec_result["stdout"],
                    exec_result["exit_code"],
                    all_gates_passed,
                )
                if met:
                    print(f"[conductor] completion condition met by "
                          f"'{action_id}' ({self.completion}) -- "
                          f"ending the run without asking the model")
                    self.history.append({
                        "step": self.step,
                        "action": "done",
                        "params": {},
                        "reasoning": "goal condition satisfied",
                        "stdout": exec_result["stdout"][:2000],
                        "stderr": "",
                        "exit_code": exec_result["exit_code"],
                        "duration": exec_result["duration"],
                        "timed_out": False,
                        "gates": gate_results,
                        "all_gates_passed": all_gates_passed,
                    })
                    return self._summary()

            # 9. Check decision points
            for dp in self.domain.decision_points():
                if dp.get("after") == action_id:
                    if dp.get("auto_decide") and not all_gates_passed:
                        print(
                            f"[conductor] auto-decision: gates failed after "
                            f"'{action_id}', continuing to let model decide"
                        )
                    # Non-auto decisions are handled by the model in the
                    # next loop iteration — it sees gate results in history.

        print(f"[conductor] max steps ({self.max_steps}) reached")
        self._write_trace(
            system_prompt="",
            user_message="",
            model_response="",
            outcome="max_steps",
        )
        return self._summary()

    def _summary(self, error: Optional[Exception] = None) -> dict:
        return {
            "domain": self.domain.id,
            "goal": self.goal,
            "steps_taken": self.step,
            "history_length": len(self.history),
            "completed": error is None and self.history and self.history[-1].get("action") == "done",
            "completion_condition": self.completion,
            "error": str(error) if error else None,
            "error_code": error.code if isinstance(error, ConductorError) else None,
        }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def find_domains_dir() -> Path:
    """Find the domains/ directory relative to this script."""
    script_dir = Path(__file__).resolve().parent
    return script_dir / "domains"


def list_domains(domains_dir: Path) -> list[dict]:
    """List available domain packs."""
    if not domains_dir.exists():
        return []
    domains = []
    for d in sorted(domains_dir.iterdir()):
        if d.is_dir() and (d / "manifest.json").exists():
            try:
                manifest = json.loads((d / "manifest.json").read_text())
                domains.append({
                    "id": d.name,
                    "name": manifest.get("domain", d.name),
                    "description": manifest.get("description", ""),
                    "actions": len(manifest.get("actions", [])),
                })
            except Exception:
                domains.append({"id": d.name, "name": d.name, "error": "invalid manifest"})
    return domains


def main():
    parser = argparse.ArgumentParser(
        description="Syntaxis Conductor — orchestrate multi-step pipelines with local models.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent("""\
            Examples:
              conductor.py --list-domains
              conductor.py --domain loom --goal "generate scene 4" --model qwen2.5-coder:32b
              conductor.py --domain loom --goal "review story state" --dry-run
              conductor.py --domain loom --goal "review story state" --model conductor-router-v1:latest --dry-run
              conductor.py --domain norns --goal "create a new script called SoftCut" --model glm-5.2
        """),
    )
    parser.add_argument("--domain", help="Domain pack to use (e.g. loom, norns)")
    parser.add_argument("--goal", help="Orchestration goal (what the model should achieve)")
    parser.add_argument(
        "--completion",
        default=None,
        help="Deterministic condition the CONDUCTOR evaluates to decide the goal "
             "is met, instead of asking the model. Terms: output_nonempty, "
             "output_contains:<text>, output_matches:<regex>, exit_zero, "
             "gates_passed, any, none. Combine with 'and' / 'or'. "
             "Example: --completion 'output_nonempty and exit_zero'",
    )
    parser.add_argument("--model", default=DEFAULTS["ollama_model"],
                        help=f"Model name for the endpoint (default: {DEFAULTS['ollama_model']})")
    parser.add_argument("--api-url", default=None,
                        help="API base URL for any OpenAI-compatible endpoint "
                             "(e.g. http://localhost:4211 for Muse Glimmer, "
                             "http://localhost:11434 for Ollama). "
                             "Takes precedence over --ollama-url.")
    parser.add_argument("--router-url", default=DEFAULTS["router_url"],
                        help=f"OpenAI-compatible endpoint used when --model selects a "
                             f"conductor-router-* model (default: {DEFAULTS['router_url']}).")
    parser.add_argument("--ollama-url", default=DEFAULTS["ollama_url"],
                        help=f"Ollama API URL (legacy, default: {DEFAULTS['ollama_url']}). "
                             "Use --api-url instead for non-Ollama endpoints.")
    parser.add_argument("--workspace", default=".",
                        help="Working directory (default: current directory)")
    parser.add_argument("--max-steps", type=int, default=DEFAULTS["max_steps"],
                        help=f"Maximum orchestration steps (default: {DEFAULTS['max_steps']})")
    parser.add_argument("--max-tokens", type=int, default=DEFAULTS["max_tokens"],
                        help=f"Max tokens per model response (default: {DEFAULTS['max_tokens']})")
    parser.add_argument("--temperature", type=float, default=DEFAULTS["temperature"],
                        help=f"Model temperature (default: {DEFAULTS['temperature']})")
    parser.add_argument("--model-timeout", type=int, default=DEFAULTS["model_timeout"],
                        help=f"Per-inference timeout in seconds (default: {DEFAULTS['model_timeout']})")
    parser.add_argument("--step-timeout", type=int, default=DEFAULTS["step_timeout"],
                        help=f"Per-action execution timeout in seconds (default: {DEFAULTS['step_timeout']})")
    parser.add_argument("--dry-run", action="store_true",
                        help="Generate state and prompt but don't execute actions. "
                             "For conductor-router-* models the model is still called "
                             "and the selected action is printed, but no action is run.")
    parser.add_argument("--list-domains", action="store_true",
                        help="List available domain packs and exit")
    parser.add_argument("--json", action="store_true",
                        help="Output final summary as JSON")

    args = parser.parse_args()

    domains_dir = find_domains_dir()

    if args.list_domains:
        domains = list_domains(domains_dir)
        if not domains:
            print(f"No domains found in {domains_dir}")
            print("Create a domain pack: domains/<id>/manifest.json + state-gen.sh")
        else:
            print(f"Available domains ({domains_dir}):\n")
            for d in domains:
                desc = d.get("description", d.get("error", ""))
                actions = d.get("actions", "?")
                print(f"  {d['id']:12s}  ({actions} actions)  {desc}")
        return

    if not args.domain:
        parser.error("--domain is required (use --list-domains to see options)")
    if not args.goal:
        parser.error("--goal is required")

    # Load domain
    domain_dir = domains_dir / args.domain
    if not domain_dir.exists():
        print(f"Error: domain '{args.domain}' not found in {domains_dir}")
        print("Available domains:")
        for d in list_domains(domains_dir):
            print(f"  {d['id']}")
        return

    try:
        domain = Domain(domain_dir).load()
    except ConductorError as e:
        print(f"Error loading domain: {e.code}: {e}")
        if e.detail:
            print(f"  detail: {e.detail}")
        return

    # Resolve workspace
    workspace = Path(args.workspace).resolve()
    if not workspace.exists():
        print(f"Error: workspace does not exist: {workspace}")
        return

    # Resolve API URL.
    # When a conductor-router-* model is selected, use --router-url by default
    # so the dedicated router endpoint is targeted automatically. --api-url
    # still takes precedence if the operator wants to force a specific URL.
    is_router = use_router_model(args.model)
    if is_router and args.api_url is None:
        api_url = args.router_url
    else:
        api_url = args.api_url if args.api_url else args.ollama_url

    # Create model interface
    model = ModelInterface(
        url=api_url,
        model=args.model,
        max_tokens=args.max_tokens,
        temperature=args.temperature,
        timeout=args.model_timeout,
    )

    # Create and run conductor
    conductor = Conductor(
        domain=domain,
        workspace=workspace,
        model=model,
        goal=args.goal,
        max_steps=args.max_steps,
        step_timeout=args.step_timeout,
        completion=args.completion,
        is_router=is_router,
        enable_traces=is_router,
    )

    summary = conductor.run(dry_run=args.dry_run)

    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        err_str = f", error: {summary['error']}" if summary.get('error') else ""
        status = 'completed' if summary.get('completed') else 'not completed'
        print(f"\n[conductor] result: {summary['steps_taken']} steps, {status}{err_str}")


if __name__ == "__main__":
    main()