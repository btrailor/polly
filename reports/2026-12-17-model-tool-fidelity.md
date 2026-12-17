# Tool-call fidelity by model — 2026-12-17

Measured with `scripts/measure-nas-tool-fidelity.py` (3 tools x 2 arms:
bare prompt vs prompt that names the tool).

## Results

| model | dispatch_action bare | dispatch_action named | tool_search | apply_patch |
|---|---|---|---|---|
| qwen2.5:1.5b (NAS) | **0%** (silent) | **100%** (user turn only) | 100% | 100% |
| qwen3-coder:30b-ctx131k (local) | 100% | 100% | 100% | 100% |
| qwen3:8b-ctx40k (local) | 100% | 100% | 100% | 100% |
| muse-glimmer-30b (llamacpp) | 100% | 100% | 100% | 100% |

## The defect is specific to the NAS 1.5B

Only qwen2.5:1.5b refuses to emit `dispatch_action`. Every other model
serving real traffic is at 100% on every tool in both arms.

Important detail, corrected from the first report: for the 1.5B the
fix is **naming the tool in the USER turn**, not in a system message.
Re-tested 4 trials per arm:

  bare                NONE 4/4
  system names it     NONE 4/4   <- system message does NOT help
  user names it       CALL 4/4   <- this is the fix

Earlier I reported that a system message naming the tool fixed it. That
was wrong: in the first run the "named" arm put the name in the system
message AND the tool_search arm had already primed the model with the
name via a different tool's description. The controlled re-test shows
the system message alone does nothing.

## Why this still matters

The NAS 1.5B is not yet a router provider, so it serves no traffic yet.
This is a property to know BEFORE registering it as one.

Also relevant: `dispatch_action`'s own tool description never names
itself:

  "Call an exact Tool Search result id or name through OpenClaw. ..."

The name appears only in the `tool_search` description ("Pass an exact
result id or name to dispatch_action") and in the agent-ops
tool-protocol pack (injected for 21% of routing decisions). A model
that has not been primed with the name has no textual reason to emit
it over another tool.

## Coverage summary

- Agent workspace prompts: 0 of 20 name `dispatch_action`.
- The agent-ops pack names it and is injected for 4,056 of 19,354
  routing decisions (21%) -- the second-most-injected pack.
- 11% of decisions get no pack injected at all.
- Pack injection is router-side and per-request, so from the model's
  point of view its presence is not guaranteed.
