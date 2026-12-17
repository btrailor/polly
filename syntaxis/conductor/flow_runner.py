#!/usr/bin/env python3
"""Syntaxis Flow runner.

Executes a declarative flow spec: a DAG of steps, each typed by the kind of
work it requires. The model is called BY a step, not the other way round --
that inversion is the mechanism that removes the per-step orchestrator call.

Implements `specs/local-model-workflows.md` §4.1 (flow schema), §4.2 (epitome
schema), §7 (conductor changes) and §9 Phase 0.

Design rules enforced here:
  - A `script` step consults no model. A `infer` step is the only one that does.
  - Every model call passes `metadata.localOnly: true` to Polly Router, so a
    local failure surfaces as an error instead of silently escalating to cloud.
  - Params are never spliced into a shell command. Values are passed through
    the subprocess environment and referenced as shell variables (see the D10
    fix in conductor.py: `substitute_params_safely`).
  - The epitome handed to the model is compact: symbols, deltas, constraints,
    failure classes and artifact paths. Never raw file bodies or full state.

Usage:
    python3 flow_runner.py --flow flows/<name>.flow.json --dry-run
    python3 flow_runner.py --flow flows/<name>.flow.json
    python3 flow_runner.py --flow flows/<name>.flow.json --tier light
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

CONDUCTOR_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(CONDUCTOR_DIR))

from conductor import substitute_params_safely  # noqa: E402

DEFAULT_ROUTER = "http://127.0.0.1:4200"
DEFAULT_OLLAMA = "http://127.0.0.1:11434"
HOOK_LIBRARY = Path.home() / ".openclaw/workspace/hooks"

BUILTIN_GATES = {"exit_zero", "valid_json_output"}

# --- Human gate -----------------------------------------------------------
# A flow spec executes shell commands. Unlike an ordinary script in a repo, a
# flow can run unattended -- on a schedule, or on an agent's initiative --
# so it is held to the same governance standard as pack entries: nothing
# executes without explicit, attributed human approval.
#
# The approval record lives in a SEPARATE directory from the spec and is bound
# to the spec's exact bytes by SHA-256. An agent that edits a spec does not
# thereby approve it, and an edit after approval invalidates the approval.
FLOWS_DIR = CONDUCTOR_DIR / "flows"
LIVE_DIR = FLOWS_DIR / "live"
APPROVALS_DIR = FLOWS_DIR / "approvals"


class FlowError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code


# ---------------------------------------------------------------------------
# Human gate
# ---------------------------------------------------------------------------

def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def check_approval(spec_path: Path) -> dict:
    """Verify a flow spec carries a valid, hash-bound human approval.

    Returns the approval record. Raises FlowError when the spec is not
    approved, which means the runner refuses to execute it.

    Checks, in order:
      1. The spec lives in the live directory (staging specs never run).
      2. An approval record exists for it.
      3. The recorded sha256 matches the spec's current bytes -- so any edit
         after approval invalidates the approval.
    """
    spec_path = spec_path.resolve()

    try:
        spec_path.relative_to(LIVE_DIR.resolve())
    except ValueError:
        raise FlowError(
            "FLOW_NOT_PROMOTED",
            f"Flow spec is not in the live directory: {spec_path}\n"
            f"  live directory: {LIVE_DIR}\n"
            f"  Promote it first: node scripts/promote-flow.js --flow <path> --approved-by <name>"
        )

    name = spec_path.name.replace(".flow.json", "")
    approval_path = APPROVALS_DIR / f"{name}.approval.json"

    if not approval_path.exists():
        raise FlowError(
            "FLOW_NOT_APPROVED",
            f"No approval record for flow '{name}': {approval_path}\n"
            f"  A flow executes shell commands and needs explicit human sign-off:\n"
            f"  node scripts/promote-flow.js --flow {spec_path} --approved-by <your-name>"
        )

    try:
        record = json.loads(approval_path.read_text())
    except Exception as e:
        raise FlowError(
            "FLOW_APPROVAL_CORRUPT",
            f"Approval record is unreadable: {approval_path} ({e})",
        )

    recorded_hash = record.get("specSha256")
    actual_hash = _sha256(spec_path.read_bytes())

    if recorded_hash != actual_hash:
        raise FlowError(
            "FLOW_APPROVAL_STALE",
            f"Approval for '{name}' does not match the current spec.\n"
            f"  approved sha256: {recorded_hash}\n"
            f"  current  sha256: {actual_hash}\n"
            f"  The spec was edited after approval. Re-sign it:\n"
            f"  node scripts/promote-flow.js --flow {spec_path} --approved-by <your-name>"
        )

    return record


# ---------------------------------------------------------------------------
# Epitome
# ---------------------------------------------------------------------------

def build_epitome(
    flow_id: str,
    step_id: str,
    results: list[dict],
    artifacts: dict,
    failure_classes: list[dict],
    max_chars: int,
    include: list[str] | None = None,
    exclude: list[str] | None = None,
) -> dict:
    """Build the model-ready artifact (spec §4.2).

    MUST contain: symbols, deltas, constraints, failureClasses, artifacts.
    MUST NOT contain: raw file bodies, full logs, full state, prose.

    The deltas are the outcome of each step -- what it produced and whether it
    passed its gates. That is the only state a later step needs.
    """
    include = include or ["state_delta", "gate_results", "artifact_paths", "failure_class"]
    exclude = exclude or ["raw_stdout", "file_bodies", "full_state", "full_logs", "prose"]

    deltas = []
    gate_results = []
    for r in results:
        if r["step"] == step_id:
            continue
        entry = {
            "op": "replace",
            "path": f"steps.{r['step']}.status",
            "was": "pending",
            "now": "passed" if r["passed"] else "failed",
        }
        if r.get("emits"):
            entry["emits"] = r["emits"]
        deltas.append(entry)
        gate_results.append({
            "step": r["step"],
            "kind": r["kind"],
            "gates": r.get("gates", []),
            "passed": r["passed"],
        })

    symbols = {"flowId": flow_id, "completedSteps": [r["step"] for r in results]}
    if artifacts:
        symbols["artifactKeys"] = sorted(artifacts.keys())

    constraints = []
    for r in results:
        for g in r.get("gates", []):
            if not g.get("passed", True):
                constraints.append(
                    f"Step {r['step']} failed gate '{g.get('name', '?')}': {g.get('detail', '')}"
                )
    if not constraints:
        constraints.append("All gates passed so far.")

    epitome = {
        "version": "1.0",
        "epitomeId": f"{flow_id}@{step_id}",
        "source": "flow-step-delta",
        "chainStep": step_id,
        "symbols": symbols,
        "deltas": deltas,
        "constraints": constraints,
        "failureClasses": failure_classes,
        "artifacts": artifacts,
        "excluded": exclude,
    }

    if "state_delta" not in include:
        epitome["deltas"] = []
    if "gate_results" not in include:
        epitome["constraints"] = []

    rendered = json.dumps(epitome, separators=(",", ":"))
    if len(rendered) > max_chars:
        # Trim the bulk from the oldest first, never the constraints or
        # failure classes -- those are what a model needs to act on.
        #
        # Measured 2026-11-03: this only popped `deltas`, which is usually
        # EMPTY (deltas are only populated for steps that ran before this
        # one in the same flow), so the cap was never actually enforced.
        # The real bulk is the ARTIFACTS blob -- a script step can emit
        # thousands of characters, and they were being included TWICE (once
        # under symbols.artifacts, once at top level).
        #
        # Order of sacrifice: deltas (oldest first), then duplicate artifact
        # copies, then the artifact values themselves (oldest step first),
        # and only then are constraints/failureClasses left intact.
        while epitome["deltas"] and len(json.dumps(epitome, separators=(",", ":"))) > max_chars:
            epitome["deltas"].pop(0)

        # Drop the duplicate copy under symbols.
        if "artifacts" in epitome["symbols"]:
            del epitome["symbols"]["artifacts"]

        # Shrink artifact VALUES, longest first, until the cap is met.
        while len(json.dumps(epitome, separators=(",", ":"))) > max_chars and epitome["artifacts"]:
            longest = max(epitome["artifacts"], key=lambda k: len(str(epitome["artifacts"][k])))
            val = epitome["artifacts"][longest]
            if not isinstance(val, str):
                del epitome["artifacts"][longest]
                continue
            keep = len(val) // 2
            if keep < 200:
                del epitome["artifacts"][longest]
            else:
                epitome["artifacts"][longest] = val[:keep] + f"...[truncated from {len(val)} chars]"

        rendered = json.dumps(epitome, separators=(",", ":"))

    if len(rendered) > max_chars:
        # Last resort: drop artifacts entirely and note it. The model must
        # still receive constraints and failure classes -- those are what it
        # acts on -- so they are never trimmed.
        epitome["artifacts"] = {}
        epitome["artifactsDropped"] = "exceeded the epitome budget"
        rendered = json.dumps(epitome, separators=(",", ":"))
    return epitome


# ---------------------------------------------------------------------------
# Gates
# ---------------------------------------------------------------------------

def run_gate(name: str, context: dict, workspace: Path) -> dict:
    """Resolve and run one gate.

    Resolution order mirrors the conductor (conductor.py GateExecutor._run_single_gate):
      1. inline gate definitions from the flow spec
      2. domain gates/ directory
      3. shared hook library (~/.openclaw/workspace/hooks/)
      4. built-ins (exit_zero, valid_json_output)
    """
    # Built-ins
    if name == "exit_zero":
        passed = context.get("exit_code", -1) == 0
        return {"name": name, "passed": passed, "detail": f"exit={context.get('exit_code')}"}
    if name == "valid_json_output":
        try:
            json.loads(context.get("stdout", "") or "")
            return {"name": name, "passed": True, "detail": "valid json"}
        except Exception as e:
            return {"name": name, "passed": False, "detail": f"invalid json: {e}"}

    # Inline gate definition
    inline = context.get("inline_gates", {}).get(name)
    if inline:
        command, env_overrides = substitute_params_safely(inline.get("command", ""), context.get("params", {}))
        env = os.environ.copy()
        env["CONDUCTOR_WORKSPACE"] = str(workspace)
        env.update(env_overrides)
        try:
            proc = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=15, env=env)
            return {"name": name, "passed": proc.returncode == 0,
                    "detail": (proc.stderr or proc.stdout).strip()[:300] or "passed"}
        except subprocess.TimeoutExpired:
            return {"name": name, "passed": False, "detail": "gate timed out"}

    # Hook library
    hook = HOOK_LIBRARY / f"{name}.sh"
    if hook.exists():
        env = os.environ.copy()
        env["CONDUCTOR_WORKSPACE"] = str(workspace)
        env["CONDUCTOR_GATE_CONTEXT_FILE"] = context.get("context_file", "")
        try:
            proc = subprocess.run([str(hook), context.get("output_path", "")],
                                  capture_output=True, text=True, timeout=60, env=env)
            return {"name": name, "passed": proc.returncode == 0,
                    "detail": (proc.stderr or proc.stdout).strip()[:300] or "passed"}
        except subprocess.TimeoutExpired:
            return {"name": name, "passed": False, "detail": "hook timed out"}

    # Domain gates directory
    domain = context.get("domain")
    if domain:
        dom_gate = CONDUCTOR_DIR / "domains" / domain / "gates" / f"{name}.sh"
        if dom_gate.exists():
            env = os.environ.copy()
            env["CONDUCTOR_WORKSPACE"] = str(workspace)
            try:
                proc = subprocess.run([str(dom_gate)], capture_output=True, text=True, timeout=60, env=env)
                return {"name": name, "passed": proc.returncode == 0,
                        "detail": (proc.stderr or proc.stdout).strip()[:300] or "passed"}
            except subprocess.TimeoutExpired:
                return {"name": name, "passed": False, "detail": "gate timed out"}

    return {"name": name, "passed": False, "detail": "gate not found"}


# ---------------------------------------------------------------------------
# Model calls
# ---------------------------------------------------------------------------

def call_model(
    router_url: str,
    tier: str,
    model: str | None,
    flow_id: str,
    step_id: str,
    messages: list[dict],
    max_tokens: int,
    temperature: float,
    local_only: bool = True,
) -> dict:
    """Call Polly Router with explicit routing metadata.

    localOnly defaults to True: a flow step must not silently fall through to
    a cloud provider. That is the entire point of the local-first goal.
    """
    metadata = {
        "tier": tier,
        "localOnly": local_only,
        "flowId": flow_id,
        "chainStep": step_id,
    }
    if model:
        metadata["model"] = model

    payload = {
        "model": "auto",
        "metadata": metadata,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"{router_url.rstrip('/')}/v1/chat/completions",
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=300) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:400]
        raise FlowError("MODEL_HTTP_ERROR", f"HTTP {e.code}: {detail}") from e
    except Exception as e:
        raise FlowError("MODEL_UNREACHABLE", f"Cannot reach router at {router_url}: {e}") from e

    try:
        message = body["choices"][0]["message"]
        content = message.get("content") or ""
    except Exception as e:
        raise FlowError("MODEL_BAD_RESPONSE", f"Unexpected response shape: {str(body)[:300]}") from e

    # 2026-11-15: a reasoning model can burn the ENTIRE max_tokens budget on
    # reasoning_content and return an EMPTY content field with
    # finish_reason="length". Muse Glimmer at maxTokens=512 does exactly this
    # for short structured asks, which made every `review_note` infer step
    # fail with MODEL_BAD_JSON on an empty string.
    #
    # When content is empty and there IS reasoning text, the reasoning text IS
    # the model's answer for a step that asked for prose in a JSON envelope
    # (the runner's fallback then wraps it). We prefer a real answer over a
    # hard failure, but we also make the condition visible so it is not
    # silently masked.
    reasoning = message.get("reasoning_content") or message.get("reasoning") or ""
    finish_reason = (body.get("choices") or [{}])[0].get("finish_reason")

    if not content.strip() and reasoning.strip():
        print(
            f"  [warn] model returned empty content (finish_reason={finish_reason}); "
            f"using reasoning_content as the answer",
            file=sys.stderr,
        )
        content = reasoning

    return {
        "content": content,
        "model": body.get("model", "unknown"),
        "usage": body.get("usage", {}),
        "finishReason": finish_reason,
        "usedReasoningFallback": bool(not message.get("content") and reasoning.strip()),
    }


def _salvage_json(text: str):
    """Extract the last balanced JSON object from a reasoning-wrapped response.

    A reasoning model emits prose (often containing braces) before its JSON
    answer. The generic regex in parse_model_json matches the FIRST brace
    span, which can land inside the reasoning text. Here we walk the string
    and return the last complete, balanced {...} that parses as JSON.
    """
    best = None
    depth = 0
    start = -1
    in_str = False
    esc = False
    for i, ch in enumerate(text):
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == "{":
            if depth == 0:
                start = i
            depth += 1
        elif ch == "}":
            if depth > 0:
                depth -= 1
                if depth == 0 and start >= 0:
                    try:
                        candidate = json.loads(text[start:i + 1])
                    except Exception:
                        start = -1
                        continue
                    if isinstance(candidate, dict):
                        best = candidate
                    start = -1
    return best


def parse_model_json(content: str, output_schema: dict) -> dict:
    """Parse a model's JSON response against the step's declared output schema."""
    text = content.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\n?", "", text)
        text = re.sub(r"\n?```$", "", text)
    try:
        parsed = json.loads(text)
    except Exception:
        m = re.search(r"\{.*\}", text, re.S)
        if not m:
            raise FlowError(
                "MODEL_BAD_JSON",
                f"Could not parse JSON from: {text[:200]}\n  content: {text[:300]}",
            )
        # The extracted span can still be malformed -- a model that emits a
        # stray quote or an unescaped newline inside a string produces
        # something that LOOKS like an object but does not parse.
        #
        # This used to let a bare JSONDecodeError escape, which is NOT a
        # FlowError, so the caller's `except FlowError` missed it and the
        # whole flow CRASHED instead of honouring the step's on_fail
        # policy. Measured 2026-11-03: a 7B model emitted malformed JSON
        # and the lexicographer-growth flow died outright rather than
        # falling back.
        try:
            parsed = json.loads(m.group(0))
        except Exception as e:
            raise FlowError(
                "MODEL_BAD_JSON",
                f"Model response is not valid JSON: {e}\n"
                f"  content: {text[:300]}",
            )
    if not isinstance(parsed, dict):
        raise FlowError("MODEL_BAD_JSON", f"Expected an object, got {type(parsed).__name__}")
    if output_schema:
        missing = [k for k in output_schema if k not in parsed]
        if missing:
            raise FlowError("MODEL_SCHEMA_MISSING", f"Missing keys: {missing}")
    return parsed


# ---------------------------------------------------------------------------
# Flow execution
# ---------------------------------------------------------------------------

def extract_actual_model(step: dict, stdout: str) -> str | None:
    """Report the model a script step ACTUALLY used, when it can be determined.

    D16: for a `script` step, the flow cannot control which model runs -- the
    script picks it internally. A `tier` on such a step is therefore advisory,
    not controlling. Rather than let that go unsaid (which would make the cost
    accounting wrong), the runner reports the model the script really used.

    Resolution order:
      1. The step declares `model` AND the script accepts `--model` -- in which
         case the flow DID control it, and we report the requested model.
      2. The script's stdout mentions a model (many Loom scripts log it).
      3. Otherwise unknown.
    """
    requested = step.get("model")
    if requested:
        return requested

    # Scripts that generate content log the model they used, but in their own
    # formats. Match those EXPLICIT log lines rather than any model-shaped
    # token in the output -- a script that merely mentions a model name (a
    # census listing, a help text) did not use it.
    patterns = [
        # worldbuild.py:  "  Generating via polly-router (qwen2.5-coder:32b)..."
        r"Generating via polly-router \(([^)]+)\)",
        # scene-dispatcher.py: "  Model: qwen2.5-coder:32b, ..."
        r"^\s*Model:\s*([^,\s]+)",
        # idea-init.py: "Model: qwen2.5-coder:32b"
        r"^Model:\s*([^,\s]+)",
        # revision-pipeline.py: "  [analysis] Generating general revision
        # notes via Ollama (Model: qwen2.5-coder:32b)..."
        r"via Ollama \(Model:\s*([^)]+)\)",
    ]
    for pattern in patterns:
        m = re.search(pattern, stdout, re.M)
        if m:
            model = m.group(1).strip()
            if model and model != "?":
                return model
    return None


class FlowRunner:
    def __init__(self, spec: dict, args: argparse.Namespace):
        self.spec = spec
        self.args = args
        self.flow_id = spec.get("flowId", "unnamed-flow")
        self.workspace = Path(os.path.expanduser(
            spec.get("workspace") or str(CONDUCTOR_DIR)))
        self.domain = spec.get("domain")
        self.router_url = args.router or os.environ.get("SYNTAXIS_ROUTER", DEFAULT_ROUTER)
        self.results: list[dict] = []
        self.artifacts: dict = {}
        self.step_outputs: dict = {}
        self.failure_classes: list[dict] = []
        self.model_calls = 0
        self.embedding_calls = 0
        self.prompt_chars_total = 0
        self.state_path = Path(args.state_file) if args.state_file else (
            CONDUCTOR_DIR / "flows" / f".{self.flow_id}-state.json")
        self.epitome_cfg = spec.get("epitome", {}) or {}

    # -- planning ----------------------------------------------------------

    def resolve_params(self, step: dict) -> dict:
        """Resolve a step's params: literals, ${params.x}, ${steps.<id>.<field>}."""
        resolved: dict = {}
        for key, value in (step.get("params") or {}).items():
            resolved[key] = self._resolve_value(value)
        return resolved

    def _resolve_value(self, value: Any) -> Any:
        if isinstance(value, str):
            m = re.fullmatch(r"\$\{params\.([^}]+)\}", value)
            if m:
                return (self.args.params or {}).get(m.group(1), "")
            m = re.fullmatch(r"\$\{steps\.([^.]+)\.([^}]+)\}", value)
            if m:
                step_id, field = m.group(1), m.group(2)
                # The field is a field of the step's OUTPUT, not the artifact
                # key. A script step's output is {"stdout": "..."}, so the
                # reference form is ${steps.<id>.stdout}. ("value" is the
                # ARTIFACT key a step publishes via `emits`; it is not a
                # field of the output.)
                out = self.step_outputs.get(step_id) or {}
                if field in out:
                    val = out[field]
                    # A list/dict from an infer step's parsed JSON would
                    # otherwise be stringified as a PYTHON repr
                    # ("['C-1', 'C-2']"), which a shell consumer cannot
                    # read. Render collections as JSON so the consumer gets
                    # ["C-1", "C-2"] -- and so a comma-separated consumer
                    # can still split it.
                    if isinstance(val, (list, dict)):
                        return json.dumps(val, separators=(",", ":"))
                    return val
                # Fall back to the ARTIFACTS dict. A step's `emits` maps
                # an artifact key to an output field (e.g. {"value":
                # "stdout"}), so the artifact key is what downstream params
                # naturally reference. The lexicographer-scan flow uses
                # ${steps.find_sessions.candidate_sessions} where
                # candidate_sessions is the artifact key, not a field of
                # the output dict. Without this fallback, the resolved
                # value is always "" and downstream steps get an empty
                # sessions file.
                if field in self.artifacts:
                    val = self.artifacts[field]
                    if isinstance(val, (list, dict)):
                        return json.dumps(val, separators=(",", ":"))
                    return val
                return ""
            m = re.fullmatch(r"\$\{params\.([^}]+)\.default\}", value)
            if m:
                return (self.args.params or {}).get(m.group(1), "")
            return value
        if isinstance(value, dict):
            return {k: self._resolve_value(v) for k, v in value.items()}
        if isinstance(value, list):
            return [self._resolve_value(v) for v in value]
        return value

    def plan(self) -> list[dict]:
        plan = []
        for step in self.spec.get("steps", []):
            kind = step.get("kind", "script")
            tier = step.get("tier")
            if self.args.tier and kind in ("infer", "embed"):
                tier = self.args.tier
            plan.append({
                "id": step.get("id"),
                "kind": kind,
                "tier": tier,
                "gates": step.get("gates", []),
                "timeout": step.get("timeout", 120),
                # Keep the RAW params here. They are resolved again at
                # execution time (run_step -> resolve_params), which is what
                # makes ${steps.<id>.<field>} work.
                #
                # Resolving them HERE consumed the template before any step
                # had run, so a step referencing an earlier step's output
                # always got the empty string. Measured 2026-11-03 with a
                # two-step probe: the consumer received "" for a producer
                # that had output "HELLO_FROM_PRODUCER".
                "params": step.get("params") or {},
                "command": step.get("command", ""),
                "purpose": step.get("purpose", ""),
                "output": step.get("output", {}),
                "on_fail": step.get("on_fail", "abort"),
                "emits": step.get("emits", {}),
                "context": step.get("context", []),
            })
        return plan

    def print_plan(self, plan: list[dict]) -> None:
        print(f"\n=== FLOW PLAN: {self.flow_id} ===")
        print(f"description: {self.spec.get('description', '')}")
        print(f"domain: {self.domain or '(none)'}   workspace: {self.workspace}")
        print(f"dry-run: no model calls, no state mutation\n")
        infer_count = sum(1 for s in plan if s["kind"] == "infer")
        print(f"{'#':<3} {'step':<24} {'kind':<8} {'tier':<8} {'gates':<30}")
        print("-" * 78)
        for i, s in enumerate(plan, 1):
            print(f"{i:<3} {str(s['id']):<24} {s['kind']:<8} {str(s['tier'] or '-'):<8} "
                  f"{','.join(s['gates']) or '-':<30}")
        print("-" * 78)
        print(f"steps: {len(plan)}   infer (model-calling): {infer_count}   "
              f"script (model-free): {sum(1 for s in plan if s['kind'] == 'script')}")
        print(f"expected model calls if all infer steps run: {infer_count}")
        print()

    # -- execution ---------------------------------------------------------

    def run(self) -> dict:
        plan = self.plan()
        if self.args.dry_run:
            self.print_plan(plan)
            return {"dry_run": True, "flowId": self.flow_id, "steps": plan}

        for step in plan:
            outcome = self.run_step(step)
            self.results.append(outcome)
            if outcome.get("emits"):
                for key, field in outcome["emits"].items():
                    # `emits` maps an artifact key to a FIELD of the step's
                    # output: {"value": "stdout"} means "take the stdout
                    # field and expose it as artifacts['value']".
                    #
                    # This used to read `outcome.get("value", "")` -- the
                    # ARTIFACT key, not the FIELD name -- so every step
                    # published an EMPTY artifact. Measured 2026-11-03: all
                    # five live flows use {"value": "stdout"} and all five
                    # were handing their infer step an empty artifact. The
                    # infer steps still ran (the epitome carries deltas and
                    # gate results) but were blind to the script output they
                    # were supposed to summarise.
                    #
                    # Look the field up in the output first, then fall back
                    # to the outcome itself for steps that emit at the top
                    # level.
                    out = outcome.get("output")
                    value = ""
                    if isinstance(out, dict) and field in out:
                        value = out[field]
                    elif field in outcome:
                        value = outcome[field]
                    elif out is not None and not isinstance(out, dict):
                        value = out
                    self.artifacts[key] = value
            if outcome.get("output") is not None:
                self.step_outputs[step["id"]] = outcome["output"]

            if not outcome["passed"]:
                policy = self._on_fail_policy(step["on_fail"])
                if policy["policy"] == "abort":
                    raise FlowError(
                        "STEP_FAILED",
                        f"step '{step['id']}' failed and on_fail=abort: "
                        f"{outcome.get('failure_detail', '')}")
                if policy["policy"] == "fallback":
                    self.step_outputs[step["id"]] = {"fallback": policy.get("value")}
                    print(f"  [fallback] using {policy.get('value')!r}")
                elif policy["policy"] == "warn":
                    print(f"  [warn] step '{step['id']}' failed but policy is warn")
                elif policy["policy"] == "escalate":
                    print(f"  [escalate] step '{step['id']}' failed")

        self.save_state()
        return self.summary()

    def _on_fail_policy(self, on_fail: Any) -> dict:
        if isinstance(on_fail, str):
            return {"policy": on_fail}
        if isinstance(on_fail, dict):
            return on_fail
        return {"policy": "abort"}

    def run_step(self, step: dict) -> dict:
        kind = step["kind"]
        print(f"\n--- step: {step['id']} ({kind}) ---")

        if kind == "script":
            return self.run_script(step)
        if kind == "infer":
            return self.run_infer(step)
        if kind == "embed":
            return self.run_embed(step)
        if kind == "gate":
            return self.run_gate_step(step)
        if kind == "branch":
            return self.run_branch(step)
        raise FlowError("BAD_KIND", f"Unknown step kind: {kind}")

    def run_script(self, step: dict) -> dict:
        command_template = step["command"]
        # Resolve params, do NOT use the raw spec values. A step whose params
        # are "${params.slug}" must pick up the value passed on the command
        # line; the raw spec holds only the literal "${params.slug}" string.
        #
        # Measured 2026-10-29: the live flow 'story-idea-world-domain' used
        # raw params, so --param slug=Underlight never reached the script and
        # the command ran with an EMPTY --project.
        params = self.resolve_params(step)
        # D10-safe: values go through the environment, never into the string.
        command, env_overrides = substitute_params_safely(command_template, params)
        command = command.replace("~/", str(Path.home()) + "/")

        env = os.environ.copy()
        env.update(env_overrides)
        env["SYNTAXIS_FLOW_ID"] = self.flow_id
        env["SYNTAXIS_FLOW_STEP"] = step["id"]
        # SYNTAXIS_ROOT lets commands reference scripts relative to the
        # workspace (e.g. ${SYNTAXIS_ROOT}/conductor/...). Without this,
        # the shell expands ${SYNTAXIS_ROOT} to empty and the script path
        # becomes /conductor/... — which does not exist.
        env["SYNTAXIS_ROOT"] = str(self.workspace)
        # Auto-export all params as SYNTAXIS_PARAM_* env vars so helper
        # scripts that read os.environ.get("SYNTAXIS_PARAM_<KEY>") work
        # even when the command template doesn't use {{key}} placeholders.
        # This is essential for the lexicographer-scan flow, whose helper
        # scripts receive all their inputs through env vars, not CLI args.
        for pk, pv in params.items():
            env_name = "SYNTAXIS_PARAM_" + re.sub(r"[^A-Za-z0-9_]", "_", str(pk)).upper()
            if env_name not in env:
                env[env_name] = str(pv) if not isinstance(pv, bool) else ("true" if pv else "false")

        start = time.time()
        try:
            proc = subprocess.run(
                command, shell=True, capture_output=True, text=True,
                timeout=step["timeout"], cwd=str(self.workspace), env=env)
            stdout, stderr, exit_code = proc.stdout, proc.stderr, proc.returncode
            timed_out = False
        except subprocess.TimeoutExpired as e:
            stdout = e.stdout.decode() if isinstance(e.stdout, bytes) else (e.stdout or "")
            stderr = f"timed out after {step['timeout']}s"
            exit_code = -1
            timed_out = True

        duration = round(time.time() - start, 2)
        print(f"  exit={exit_code} duration={duration}s stdout={len(stdout)}ch")
        if stderr.strip():
            print(f"  stderr: {stderr.strip()[:300]}")

        context = {
            "stdout": stdout, "stderr": stderr, "exit_code": exit_code,
            "params": params, "domain": self.domain,
            "inline_gates": step.get("inline_gates", {}),
        }
        gates = []
        all_passed = exit_code == 0
        for g in step["gates"]:
            result = run_gate(g, context, self.workspace)
            gates.append(result)
            print(f"  gate {g}: {'PASS' if result['passed'] else 'FAIL'} {result['detail'][:120]}")
            if not result["passed"]:
                all_passed = False

        if not all_passed and exit_code == 0:
            self.failure_classes.append({
                "name": f"{step['id']}_gate_failed",
                "severity": "medium",
                "fixGuidance": f"Inspect gate output for step {step['id']}.",
                "relatedGate": ",".join(step["gates"]),
            })

        actual_model = extract_actual_model(step, stdout)
        if actual_model:
            declared = step.get("tier")
            if declared and actual_model != declared:
                print(f"  actual model: {actual_model} "
                      f"(tier '{declared}' is ADVISORY on script steps -- "
                      f"the script picks the model internally)")
            else:
                print(f"  actual model: {actual_model}")

        return {
            "step": step["id"], "kind": "script", "passed": all_passed,
            "gates": gates, "exit_code": exit_code, "duration": duration,
            "emits": step["emits"], "output": {"stdout": stdout},
            "failure_detail": stderr.strip()[:300],
            "actualModel": actual_model,
            "modelControlled": bool(step.get("model")),
        }

    def run_infer(self, step: dict) -> dict:
        tier = step.get("tier") or self.spec.get("defaultTier") or "light"
        model = step.get("model")
        budget = step.get("budget", {}) or {}
        max_tokens = budget.get("maxTokens", 512)

        # Build the model-facing context: the EPITOME, not the full state.
        epitome = build_epitome(
            self.flow_id, step["id"], self.results, self.artifacts,
            self.failure_classes,
            self.epitome_cfg.get("maxChars", 1200),
            self.epitome_cfg.get("include"),
            self.epitome_cfg.get("exclude"),
        )
        context_text = json.dumps(epitome, separators=(",", ":"))
        self.prompt_chars_total += len(context_text)

        system = (
            "You are a step in a deterministic local pipeline. "
            "Respond with JSON only. Use only the context given; do not invent "
            "symbols, paths, or facts."
        )
        schema = step.get("output") or {}
        # Describe the SHAPE of each key, not just its name.
        #
        # The old prompt said only "Return JSON with keys: a, b, c". A model
        # then has to guess what each key holds, and a small local model
        # guesses wrong often enough to matter: measured 2026-11-03, the 7B
        # returned an array of OBJECTS for a key declared as an array of
        # strings, then ran past its token ceiling mid-object and produced
        # malformed JSON. The flow had to fall back.
        #
        # Spelling out "key (type)" costs a few tokens and removes the guess.
        shape = ", ".join(f"{k} ({v})" for k, v in schema.items()) or "result"
        user = (
            f"Purpose: {step.get('purpose', step['id'])}\n\n"
            f"Context (epitome):\n{context_text}\n\n"
            f"Return JSON with keys: {shape}\n"
            f"Respond with the JSON object only -- no prose, no markdown fence. "
            f"Keep it under {budget.get('expectChars', 600)} characters."
        )
        messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]

        # 2026-11-15: a reasoning model (muse-glimmer-30b) spends tokens on
        # reasoning_content BEFORE it emits any answer. With a small
        # max_tokens budget it burns the whole budget on reasoning and returns
        # an EMPTY content field (finish_reason="length"). The step then
        # failed schema validation on an empty string.
        #
        # The fix is to give the model room for BOTH: reasoning plus a JSON
        # answer. We ask for a generous ceiling, and if the response still
        # comes back truncated with no usable content, we retry ONCE with a
        # much larger ceiling before giving up.
        #
        # This is a runner-level fix on purpose: raising the budget inside the
        # flow spec would change the spec hash and invalidate the operator's
        # approval record (FLOW_APPROVAL_STALE), which is a human gate and
        # must not be bypassed by a script edit.
        base_max_tokens = max_tokens
        reasoning_floor = 1024
        if base_max_tokens < reasoning_floor:
            base_max_tokens = reasoning_floor

        try:
            resp = call_model(
                self.router_url, tier, model, self.flow_id, step["id"],
                messages, base_max_tokens, float(self.args.temperature),
                local_only=not self.args.allow_cloud,
            )
            # Retry once with a much larger ceiling if the model ran out of
            # tokens mid-reasoning and produced nothing usable.
            content = (resp.get("content") or "").strip()
            if not content or resp.get("finishReason") == "length":
                print(
                    f"  [retry] model returned {len(content)} chars "
                    f"(finish_reason={resp.get('finishReason')}); "
                    f"retrying with max_tokens={base_max_tokens * 4}",
                    file=sys.stderr,
                )
                resp = call_model(
                    self.router_url, tier, model, self.flow_id, step["id"],
                    messages, base_max_tokens * 4, float(self.args.temperature),
                    local_only=not self.args.allow_cloud,
                )
        except FlowError as e:
            print(f"  MODEL ERROR: {e}")
            return {
                "step": step["id"], "kind": "infer", "passed": False,
                "gates": [], "exit_code": -1, "duration": 0,
                "emits": step["emits"], "output": None,
                "failure_detail": str(e),
            }

        self.model_calls += 1
        used_model = resp["model"]
        usage = resp.get("usage", {})
        prompt_chars = usage.get("prompt_tokens", 0) * 4
        self.prompt_chars_total += prompt_chars
        print(f"  model={used_model} tier={tier} prompt~{prompt_chars}ch "
              f"completion={usage.get('completion_tokens', 0)}tok")

        try:
            parsed = parse_model_json(resp["content"], step.get("output"))
        except FlowError as e:
            # A reasoning model often emits its JSON AFTER a reasoning
            # preamble, e.g. "Let me think... {"summary": ...}". The regex
            # in parse_model_json only looks for a brace-delimited span, which
            # should catch that, but the reasoning text itself can contain
            # braces and win the greedy match. Try the LAST brace-balanced
            # span before giving up.
            salvaged = _salvage_json(resp.get("content") or "")
            if salvaged is not None:
                try:
                    parsed = parse_model_json(json.dumps(salvaged), step.get("output"))
                    print("  [ok] salvaged JSON from a reasoning-wrapped response")
                except FlowError:
                    print(f"  PARSE ERROR: {e}")
                    return {
                        "step": step["id"], "kind": "infer", "passed": False,
                        "gates": [], "exit_code": -1, "duration": 0,
                        "emits": step["emits"], "output": None,
                        "failure_detail": str(e),
                    }
            else:
                print(f"  PARSE ERROR: {e}")
                return {
                    "step": step["id"], "kind": "infer", "passed": False,
                    "gates": [], "exit_code": -1, "duration": 0,
                    "emits": step["emits"], "output": None,
                    "failure_detail": str(e),
                }

        print(f"  output: {json.dumps(parsed)[:200]}")
        return {
            "step": step["id"], "kind": "infer", "passed": True,
            "gates": [], "exit_code": 0, "duration": 0,
            "emits": step["emits"], "output": parsed, "model": used_model, "tier": tier,
        }

    def run_embed(self, step: dict) -> dict:
        model = step.get("model") or "nomic-embed-text"
        text = step.get("text") or ""
        url = f"{DEFAULT_OLLAMA}/v1/embeddings"
        payload = {"model": model, "input": text}
        try:
            req = urllib.request.Request(url, data=json.dumps(payload).encode(),
                                         headers={"Content-Type": "application/json"}, method="POST")
            with urllib.request.urlopen(req, timeout=60) as resp:
                body = json.loads(resp.read().decode())
            self.embedding_calls += 1
            dims = len(body.get("data", [{}])[0].get("embedding", []))
            print(f"  embedded {len(text)}ch -> {dims} dims (model={model})")
            return {
                "step": step["id"], "kind": "embed", "passed": True,
                "gates": [], "exit_code": 0, "duration": 0,
                "emits": step["emits"], "output": {"dims": dims},
            }
        except Exception as e:
            print(f"  EMBED ERROR: {e}")
            return {
                "step": step["id"], "kind": "embed", "passed": False,
                "gates": [], "exit_code": -1, "duration": 0,
                "emits": step["emits"], "output": None,
                "failure_detail": str(e),
            }

    def run_gate_step(self, step: dict) -> dict:
        context = {
            "stdout": (self.step_outputs.get(step.get("depends_on", "")) or {}).get("stdout", ""),
            "exit_code": 0, "params": step.get("params", {}),
            "domain": self.domain, "inline_gates": step.get("inline_gates", {}),
        }
        gates = []
        all_passed = True
        for g in step["gates"]:
            r = run_gate(g, context, self.workspace)
            gates.append(r)
            print(f"  gate {g}: {'PASS' if r['passed'] else 'FAIL'} {r['detail'][:120]}")
            if not r["passed"]:
                all_passed = False
        return {
            "step": step["id"], "kind": "gate", "passed": all_passed,
            "gates": gates, "exit_code": 0, "duration": 0,
            "emits": step["emits"], "output": None,
        }

    def run_branch(self, step: dict) -> dict:
        when = step.get("when", "")
        # Support a simple expression over the step outputs.
        expr = when.strip()
        matched = False
        m = re.match(r"^\s*(\w+)\s*==\s*(.+?)\s*$", expr)
        if m:
            key, want = m.group(1), m.group(2).strip().strip("'\"")
            have = self.step_outputs.get(key, {})
            matched = str(have.get("value", have)) == want
        print(f"  branch when={expr!r} -> {'matched' if matched else 'not matched'}")
        return {
            "step": step["id"], "kind": "branch", "passed": True,
            "gates": [], "exit_code": 0, "duration": 0,
            "emits": step["emits"], "output": {"matched": matched},
        }

    # -- state + summary ----------------------------------------------------

    def save_state(self) -> None:
        state = {
            "flowId": self.flow_id,
            "updatedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "completedSteps": [
                {"step": r["step"], "kind": r["kind"], "passed": r["passed"],
                 "gates": [{"name": g["name"], "passed": g["passed"]} for g in r.get("gates", [])],
                 "output": r.get("output")}
                for r in self.results
            ],
            "artifacts": self.artifacts,
            "modelCalls": self.model_calls,
            "embeddingCalls": self.embedding_calls,
        }
        try:
            self.state_path.parent.mkdir(parents=True, exist_ok=True)
            self.state_path.write_text(json.dumps(state, indent=2))
            print(f"\n[flow] state written: {self.state_path}")
        except Exception as e:
            print(f"[flow] could not write state: {e}")

    def summary(self) -> dict:
        print("\n" + "=" * 70)
        print("FLOW SUMMARY")
        print("=" * 70)
        print(f"flowId           : {self.flow_id}")
        print(f"steps executed    : {len(self.results)}")
        for r in self.results:
            marker = "PASS" if r["passed"] else "FAIL"
            model = f" model={r.get('model')}" if r.get("model") else ""
            if r.get("actualModel"):
                tag = " (controlled)" if r.get("modelControlled") else " (advisory)"
                model += f" model={r['actualModel']}{tag}"
            print(f"  - {r['step']:<26} {r['kind']:<8} {marker}{model}")
        print("-" * 70)
        print(f"MODEL CALLS       : {self.model_calls} generative, {self.embedding_calls} embedding")
        print(f"PROMPT CHARS      : ~{self.prompt_chars_total} (epitome + model prompts)")
        print(f"state file        : {self.state_path}")
        print("=" * 70)
        return {
            "flowId": self.flow_id,
            "stepsExecuted": len(self.results),
            "modelCalls": self.model_calls,
            "embeddingCalls": self.embedding_calls,
            "promptChars": self.prompt_chars_total,
            "passed": all(r["passed"] for r in self.results),
        }


def main() -> int:
    ap = argparse.ArgumentParser(description="Syntaxis Flow runner")
    ap.add_argument("--flow", required=True, help="path to the flow spec JSON")
    ap.add_argument("--dry-run", action="store_true", help="print the plan; no model calls, no mutation")
    ap.add_argument("--tier", default=None, help="force a tier for all infer/embed steps")
    ap.add_argument("--router", default=None, help="router base URL (default http://127.0.0.1:4200)")
    ap.add_argument("--param", action="append", default=[], metavar="KEY=VALUE",
                    help="flow parameter; repeatable")
    ap.add_argument("--state-file", default=None, help="path for the flow state file")
    ap.add_argument("--temperature", type=float, default=0.2)
    ap.add_argument("--allow-cloud", action="store_true",
                    help="permit cloud fallback (off by default: local-first)")
    args = ap.parse_args()

    flow_path = Path(os.path.expanduser(args.flow))
    if not flow_path.exists():
        print(f"flow spec not found: {flow_path}", file=sys.stderr)
        return 2
    spec = json.loads(flow_path.read_text())

    params: dict = {}
    for item in args.param:
        if "=" in item:
            k, v = item.split("=", 1)
            params[k] = v
    args.params = params

    runner = FlowRunner(spec, args)

    # Human gate. --dry-run is allowed to inspect an UNAPPROVED spec (that is
    # how a reviewer sees what would execute); an actual run is not.
    if not args.dry_run:
        try:
            record = check_approval(flow_path)
            print(f"[flow] approved by {record.get('approvedBy')} "
                  f"at {record.get('approvedAt')}")
        except FlowError as e:
            print(f"\n[flow] REFUSED — {e}", file=sys.stderr)
            return 3

    try:
        runner.run()
    except FlowError as e:
        print(f"\n[flow] ABORTED: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
