# Proposal: raise the subagent run timeout

**Date:** 2026-11-04
**Status:** PROPOSED — not applied. Brett applies it.
**Applies to:** `~/.openclaw/openclaw.json`

## The problem, measured

Two delegated lanes were killed at 600 seconds on 2026-11-04.

From the gateway log:

```
2026-11-04T08:45:12.525-05:00 [agents/subagent-registry] subagent wait timed out; deferring terminal state until session reconciliation
2026-11-04T08:45:27.384-05:00 [agents/subagent-registry] subagent wait timed out; deferring terminal state until session reconciliation
2026-11-04T08:46:58.736-05:00 [diagnostic] lane task error: lane=subagent:agent:main:dashboard:fb26aedc-... durationMs=705035 error="chat run timed out"
2026-11-04T08:46:58.736-05:00 [diagnostic] lane task error: lane=session:agent:the-lexicographer:subagent:772167d1-... durationMs=705036 error="chat run timed out"
```

The registry agrees:

```
status: timeout
execution.state: finished
runtimeMs: 600000
startedAt: 1793799312517   endedAt: 1793799913695   (601.2s)
startedAt: 1793799327377   endedAt: 1793799928016   (600.6s)
```

The configured cap is the cause:

```
agents.defaults.subagents.runTimeoutSeconds = 600
```

**What was lost:** the coverage lane (the-lexicographer) had drafted three
candidate checks, measured them against the real corpus, and then rolled
its own changes back because it ran out of time mid-iteration. Its
precision tooling survived; its findings did not get committed.

The test-quality lane (code-architect) did land a commit before dying,
but its commit **swept in files it did not write and deleted three
audit scripts** — a side effect of two agents working in one repo without
either knowing about the other.

## Why the per-call override was not enough

`runTimeoutSeconds` is a documented parameter of `sessions_spawn`. It
could not be set: every attempt was rejected by schema validation with

```
Invalid arguments for tool "openclaw:core:sessions_spawn": runTimeoutSeconds: must be integer.
```

…even when the value was passed as an integer literal. Whatever the
cause — a wrapper coercing arguments to strings, or the value being
validated against the already-elapsed default — the per-call escape
hatch does not work from this session. That is why the only lever is the
config.

## The change

```diff
  "agents": {
    "defaults": {
      "subagents": {
-       "runTimeoutSeconds": 600,
+       "runTimeoutSeconds": 3600,
        "maxConcurrent": 8,
        ...
      }
    }
  }
```

**Why 3600 (1 hour):** the coverage lane's task is "read the corpus,
decide which of 26 rules are mechanically checkable, write and validate
checks for them." Its own reasoning took more than 10 minutes before it
wrote a single check. The A/B run it depends on is ~23 minutes of GPU
time on its own. 3600 gives room for the reasoning plus a measurement
pass, without leaving a lane running indefinitely.

**What it costs:** a lane that is genuinely stuck now holds a slot for
up to an hour instead of 10 minutes. `maxConcurrent: 8` bounds the
blast radius. If a shorter-but-sufficient value is preferred, 1800
(30 minutes) is the next step down and would have been enough for this
lane.

## The alternative, if the config should not move

Run the coverage work inline rather than delegated. It needs the corpus,
the pack's tooling, and careful reading of real prose — all of which are
available in the main session, and all of which a single agent doing it
inline avoids the "two agents, one repo" problem entirely.

This costs main-session context, which is why delegation was worth
trying first.

## How to verify

```bash
# 1. confirm the value landed
/usr/bin/python3 -c "import json;d=json.load(open('$HOME/.openclaw/openclaw.json'));print(d['agents']['defaults']['subagents']['runTimeoutSeconds'])"

# 2. restart the gateway so the new default is read
#    (do NOT run this from a tool -- use /update in chat, or the operator
#     restarts it)

# 3. spawn a lane and confirm it is not killed at 600s
```

## A note on what this proposal does NOT fix

The second failure was not the timeout. The test-quality lane committed
a `git add -A` that swept in three files it had not written and deleted
three others. That is a **coordination** problem — two agents, one repo —
and no timeout setting addresses it.

The durable fix is to give each lane its own worktree, or to have lanes
commit only paths explicitly named in their brief. Until that exists,
dispatching multiple lanes into the same repo is a hazard regardless of
how long they run.
