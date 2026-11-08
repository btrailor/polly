#!/usr/bin/env python3
"""Shared plumbing for the `aleph` conductor domain's gates.

Every gate in this domain answers the same two questions:

  * What is the state of the tree right now?  (parse it)
  * Is that state different from the recorded baseline?  (compare)

The baseline matters because the Aleph tree at HEAD already contains
several real quirks. A gate that asserts "correct" would fail on a
pristine checkout and become noise. A gate that asserts "no *new* drift"
fails only when someone changes something.

Parameter lookup follows the conductor's contract: params arrive as
`GATE_PARAM_<KEY>` environment variables, and the whole context is
available as JSON at `CONDUCTOR_GATE_CONTEXT_FILE`.
"""
import hashlib
import json
import os
import re
import sys
from pathlib import Path

DOMAIN_DIR = Path(__file__).resolve().parent.parent
HELPERS_DIR = Path(__file__).resolve().parent
BASELINE_PATH = DOMAIN_DIR / "baseline" / "aleph-baseline.json"

if str(HELPERS_DIR) not in sys.path:
    sys.path.insert(0, str(HELPERS_DIR))

import aleph_source  # noqa: E402

DEFAULT_REPO = os.path.expanduser("~/aleph")


def _resolve_templates(value, params):
    """Resolve ``{{key}}`` templates inside a single parameter value.

    Resolution is *deliberately recursive within the local params dict* so
    a value like ``"{{build_dir}}/artifacts/..."`` picks up **only** what
    ``params`` already provides. We never shell-expand shell syntax or
    inject values from the environment here; the value itself stays a plain
    string and is returned as such.

    Designs choices that matter:

    * ``str.replace`` is used on the **whole template string**, never on
      substrings inside the (almost-certainly differing) content.
    * An unknown placeholder (e.g. ``{{no_such_param}}``) is left in
      place so the caller sees the defect rather than a silent empty
      substitution. This is a correctness choice: a template that doesn't
      resolve is a wiring defect, not a value.
    * Deepening beyond 20 levels is a no-op so a bad circular template
      can't hang a gate.
    """
    if not isinstance(value, str) or "{{" not in value:
        return value

    params = params if isinstance(params, dict) else {}

    result = value
    depth = 0
    while "{{" in result and depth < 20:
        nxt = result
        for key, v in params.items():
            if isinstance(key, str) and isinstance(v, (str, int, float, bool)):
                placeholder = "{{" + key + "}}"
                if placeholder in nxt:
                    rendered = str(v)
                    nxt = nxt.replace(placeholder, rendered)
        if nxt == result:
            break
        result = nxt
        depth += 1
    return result


def _context_params():
    """The params block from the gate context file, or an empty dict."""
    ctx_file = os.environ.get("CONDUCTOR_GATE_CONTEXT_FILE")
    if not ctx_file or not os.path.exists(ctx_file):
        return {}
    try:
        with open(ctx_file) as f:
            ctx = json.load(f)
    except (OSError, json.JSONDecodeError):
        return {}
    params = ctx.get("params", {})
    return params if isinstance(params, dict) else {}


def param(name, default=None):
    """Fetch a gate parameter, resolving `{{...}}` templates.

    The conductor delivers the action's parameters TWO ways:

      * `GATE_PARAM_<KEY>` environment variables, and
      * the whole context as JSON at `CONDUCTOR_GATE_CONTEXT_FILE`.

    Both carry the RAW declared values, so a parameter declared as
    `"{{build_dir}}/artifacts/aleph-bees.map"` arrives as that literal
    string in both places. Resolving it therefore needs the full params
    block, which only the context file carries — and the context file is
    not optional.

    So the lookup is: read the context params, resolve the requested
    value against them, and fall back to the environment variable for a
    param the context file does not carry. The environment variable is
    ALSO resolved against the params block when a block is available, so
    an env-provided template behaves the same as a context-provided one.

    An unresolvable template is returned as-is rather than silently
    becoming an empty string: a template that does not resolve is a
    wiring defect, and the gate should say so rather than look for a
    file at a path that no longer names one.
    """
    params = _context_params()

    env_key = "GATE_PARAM_" + name.upper()
    env_val = os.environ.get(env_key)

    if name in params:
        raw = params.get(name)
        if raw not in (None, "", []):
            return _resolve_templates(raw, params)

    if env_val not in (None, ""):
        return _resolve_templates(env_val, params)

    if isinstance(default, str) and "{{" in default:
        return _resolve_templates(default, params)

    return default


def repo_path():
    """The Aleph source tree under examination."""
    return os.path.abspath(param("repo", DEFAULT_REPO))


def load_baseline():
    """The recorded baseline, or None if it has not been generated yet."""
    path = param("baseline", None)
    path = Path(path) if path else BASELINE_PATH
    if not path.exists():
        return None
    with open(path) as f:
        return json.load(f)


def fail(message, detail=None):
    """Report a gate failure and exit non-zero."""
    sys.stderr.write("FAIL: %s\n" % message)
    if detail:
        for line in str(detail).splitlines():
            sys.stderr.write("  %s\n" % line)
    sys.exit(1)


def pass_(message, detail=None):
    """Report a gate success and exit zero."""
    sys.stdout.write("PASS: %s\n" % message)
    if detail:
        for line in str(detail).splitlines():
            sys.stdout.write("  %s\n" % line)
    sys.exit(0)


def digest_list(items):
    """A stable digest of a sorted list of strings."""
    h = hashlib.sha256()
    for item in sorted(items):
        h.update(item.encode())
        h.update(b"\0")
    return h.hexdigest()


def set_delta(current, baseline):
    """Entries in `current` that are not in `baseline`.

    Used everywhere a *new* deviation should fail but a known one should
    not. The baseline stores the deviation sets, not the "correct" values.
    """
    current = set(current or [])
    baseline = set(baseline or [])
    return sorted(current - baseline)


def require_repo(repo):
    if not os.path.isdir(repo):
        fail("Aleph source tree not found at %s" % repo)
    for required in ("apps/bees/src/op.c", "apps/bees/src/op.h",
                     "libavr32/src/events.h"):
        if not os.path.exists(os.path.join(repo, required)):
            fail("not an Aleph source tree (missing %s)" % required,
                 "repo=%s" % repo)


def require_baseline(baseline):
    if baseline is None:
        fail("no baseline found",
             "expected %s\n"
             "generate it with: python3 helpers/make_baseline.py" % BASELINE_PATH)
    return baseline
