# Tool-call fidelity by model — 2026-12-17

Measured with `scripts/measure-nas-tool-fidelity.py` (3 tools x 2 arms:
bare prompt vs prompt that names the tool), plus targeted sweeps.

## Results

| model | `dispatch_action` bare | `dispatch_action` named | `tool_search` | `apply_patch` |
|---|---|---|---|---|
| qwen2.5:1.5b (NAS) | **0%** (silent) | **100%** (user turn only) | 100% | 100% |
| qwen3-coder:30b-ctx131k | 100% | 100% | 100% | 100% |
| qwen3:8b-ctx40k | 100% | 100% | 100% | 100% |
| muse-glimmer-30b | 100% | 100% | 100% | **0%** (silent) |

Two DIFFERENT failure modes, one per model. Neither is the "small
models return arguments: {}" failure the router's skill warns about --
both models populate arguments correctly for every tool they will emit.

## 1. qwen2.5:1.5b (NAS) — refuses `dispatch_action` unless named

Re-tested 4 trials per arm:

  bare                NONE 4/4
  system names it     NONE 4/4   <- a system message does NOT help
  user names it       CALL 4/4   <- this is the fix

The name must be in the USER turn. (An earlier report said the system
message fixed it; that was an artefact of a different tool's
description also containing the name.)

This model serves no traffic today -- it is not a router provider.

## 2. muse-glimmer-30b — refuses the FILE-MODIFYING tools

Reproduced 3/3. No prompt variation helps: not the tool description, not
a system message naming it, not including the patch markers in the user
turn.

A tool sweep on the same model shows the pattern precisely:

  tool_search    CALL
  write_file     CALL
  exec           CALL
  apply_patch    NONE
  edit           NONE

It emits every tool EXCEPT the two that modify an existing file in
place. It will happily create a new file (`write_file`) but refuses to
patch or edit one.

This matters because muse-glimmer-30b served 13,208 of 19,354 routing
decisions -- 68% of all traffic, by far the busiest provider.

### Why the router does not paper over it

`contractTranslation.ts` lists `apply_patch` and `edit` in
`DEFAULT_LOCAL_SURFACE`, but `contractTranslate` only REDUCES tool
schemas and rewrites the system prompt to say the tool was removed. It
does not translate `apply_patch` into `write_file` or `exec`. And the
router is in pass-through mode, so the full tool list reaches the model
intact.

So the model sees `apply_patch` in its schema, declines to call it, and
the router records a successful response with no tool call. Nothing in
the confidence scorer distinguishes "answered in prose" from "declined
the tool".

### Blast radius

Four agents have `apply_patch` and `edit` in their explicit allow lists:
mac-workstation-steward, self-hosted-instance-steward,
openclaw-contributor, diy-home-guide. Every other agent uses the
`coding` profile, which includes `apply_patch` -- so the refusal is
available to all of them, and only these four are certain to hit it.

Agents whose prompts steer them to `write_file` rather than `apply_patch`
are unaffected in practice.

## The generalisable rule

The tool name alone does not predict whether a model will call it.
muse-glimmer calls `dispatch_action` (an unusual, long, underscore name)
without hesitation but refuses `apply_patch`; the 1.5B does the exact
opposite. What predicts it is whether the tool's INTENT matches what the
model was trained to emit for that kind of request:

  - 1.5B: will not emit a tool it was not asked for BY NAME.
  - muse-glimmer: will not emit a tool that patches a file IN PLACE.

## Coverage

- Agent workspace prompts: 0 of 20 name `dispatch_action`.
- The agent-ops pack names it and is injected for 4,056 of 19,354
  routing decisions (21%); 11% get no pack at all.
