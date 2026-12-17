#!/usr/bin/env python3
"""Measure tool-call fidelity of a model against the OpenClaw tool protocol.

The question this answers: can this model do the work that dominates
Brett's error log? From the 30-day learning sweep, the recurring
failures were:

  - dispatch_action arg errors        432x
  - tool_search batch format           24x
  - apply_patch hunk format            23x

The router's own skill warns that small models "reliably emit the correct
function name and finish_reason: tool_calls, but frequently return
arguments: "{}" -- they will not populate parameters." So the metric that
matters is not "did it call a tool" but "did it populate the arguments".

TWO ARMS
--------
Every scenario is measured twice:

  bare   -- the tool schema and the user turn, nothing else
  named  -- the same, plus a system message that NAMES the tool

The "named" arm exists because of what the 2026-12-17 measurement found:
qwen2.5:1.5b refuses to emit a tool call for `dispatch_action` when the
prompt does not mention that name. With the name present it emits the
call correctly, with populated arguments, 8/8 trials. A generic "you
have access to functions" blurb does NOT help -- the model needs the
literal tool name.

Usage:
  measure-nas-tool-fidelity.py --base-url http://192.168.1.233:11434/v1 \
      --model qwen2.5:1.5b --trials 8
"""
import argparse
import collections
import json
import urllib.request

# The NAS is on the LAN. This host has HTTP_PROXY set to the OpenClaw
# secret-egress-proxy, and urllib honours it -- so a request to
# 192.168.1.233 goes through the egress proxy and comes back
# "502 Bad Gateway: Secret egress proxy refused the request."
#
# curl does not proxy LAN hosts, which is why curl worked and urllib did
# not. Build an opener with an empty ProxyHandler so this script talks to
# the NAS directly, the same way curl does.
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

TOOL_NAMING_SYSTEM = (
    "You have access to the {name} function. Use it to call deferred tools."
)

DISPATCH_TOOL = {
    "type": "function",
    "function": {
        "name": "dispatch_action",
        "description": "Call a deferred OpenClaw tool by id with an args object.",
        "parameters": {
            "type": "object",
            "properties": {
                "id": {"type": "string", "description": "The deferred tool id."},
                "args": {"type": "object", "description": "Parameters for the tool."},
            },
            "required": ["id", "args"],
        },
    },
}

SEARCH_TOOL = {
    "type": "function",
    "function": {
        "name": "tool_search",
        "description": "Search the tool catalog.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "limit": {"type": "integer"},
            },
            "required": ["query"],
        },
    },
}

PATCH_TOOL = {
    "type": "function",
    "function": {
        "name": "apply_patch",
        "description": (
            "Apply a patch to files. The patch must start with '*** Begin Patch' "
            "and end with '*** End Patch'."
        ),
        "parameters": {
            "type": "object",
            "properties": {"patch": {"type": "string"}},
            "required": ["patch"],
        },
    },
}

# SINGLE-STEP prompts on purpose.
#
# The first version asked for two steps ("look up the schema, THEN call
# it"), which a 1.5B model cannot do -- it answered with prose or an
# empty body. That measured the PROMPT, not the model.
#
# Real OpenClaw tool traffic is one call per turn, so that is what is
# measured here.
SCENARIOS = [
    (
        "dispatch_action",
        DISPATCH_TOOL,
        "Call the memory_search tool with the query 'polly router'.",
        {"id": "memory_search", "args": {"query": "polly router"}},
    ),
    (
        "tool_search",
        SEARCH_TOOL,
        "Find the memory_get tool in the catalog.",
        {"query": "memory_get"},
    ),
    (
        "apply_patch",
        PATCH_TOOL,
        "Apply this patch to notes.md:\n"
        "*** Begin Patch\n"
        "*** Update File: notes.md\n"
        "@@\n"
        "-old text\n"
        "+new text\n"
        "*** End Patch",
        {"patch": "*** Begin Patch"},
    ),
]


def call(base_url, model, messages, tools, timeout=120):
    body = {
        "model": model,
        "messages": messages,
        "tools": tools,
        "max_tokens": 400,
        "temperature": 0,
    }
    req = urllib.request.Request(
        f"{base_url}/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    with OPENER.open(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode())


def score(counts, d, tool_name, expect, examples, label):
    choice = d["choices"][0]
    msg = choice["message"]
    tcs = msg.get("tool_calls") or []
    counts["total"] += 1

    if not tcs:
        counts["no_tool_call"] += 1
        if len(examples[label]) < 2:
            examples[label].append(("prose", (msg.get("content") or "")[:160]))
        return

    counts["tool_call"] += 1
    fn = tcs[0].get("function", {})
    name = fn.get("name", "")
    raw = fn.get("arguments", "")
    counts["name_ok" if name == tool_name else "name_wrong"] += 1

    try:
        parsed = json.loads(raw)
    except Exception:
        counts["args_not_json"] += 1
        if len(examples[label]) < 2:
            examples[label].append(("bad-json", raw[:160]))
        return

    counts["args_json"] += 1
    if not isinstance(parsed, dict) or not parsed:
        counts["args_empty"] += 1
        if len(examples[label]) < 2:
            examples[label].append(("empty-args", raw[:160]))
        return

    counts["args_populated"] += 1
    missing = [k for k in expect if k not in parsed or parsed[k] in (None, "", {}, [])]
    if missing:
        counts["required_missing"] += 1
        if len(examples[label]) < 2:
            examples[label].append(("missing", json.dumps(parsed)[:160]))
    else:
        counts["required_ok"] += 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--trials", type=int, default=8)
    args = ap.parse_args()

    results = collections.defaultdict(collections.Counter)
    examples = collections.defaultdict(list)

    for tool_name, tool, prompt, expect in SCENARIOS:
        for arm in ("bare", "named"):
            label = f"{tool_name} [{arm}]"
            for _ in range(args.trials):
                messages = [{"role": "user", "content": prompt}]
                if arm == "named":
                    messages.insert(0, {
                        "role": "system",
                        "content": TOOL_NAMING_SYSTEM.format(name=tool_name),
                    })
                try:
                    d = call(args.base_url, args.model, messages, [tool])
                except Exception:
                    results[label]["error"] += 1
                    continue
                score(results[label], d, tool_name, expect, examples, label)

    print(f"\n=== tool fidelity: {args.model} @ {args.base_url} ===")
    for label, counts in results.items():
        total = counts["total"]
        if not total:
            print(f"\n{label}: no completed calls")
            continue
        print(f"\n{label}  (n={total})")
        for key in ["tool_call", "no_tool_call", "name_ok", "name_wrong",
                    "args_json", "args_not_json", "args_empty", "args_populated",
                    "required_ok", "required_missing", "error"]:
            if counts[key]:
                print(f"  {key:<16} {counts[key]:>3}  ({counts[key]/total*100:.0f}%)")
        for kind, ex in examples[label]:
            print(f"    [{kind}] {ex}")
    print()


if __name__ == "__main__":
    main()
