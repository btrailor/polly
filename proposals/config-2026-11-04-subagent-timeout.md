# Proposal: raise the subagent run timeout

**Date:** 2026-11-04
**Status:** APPLIED 2026-11-04 14:12 — Brett approved ("Let's take care of
the remaining"), applied via `openclaw config set
agents.defaults.subagents.runTimeoutSeconds 3600 --strict-json` after a
`--dry-run` confirmed 1 update validated. No other key touched. The CLI
reported "Change will apply without restarting the gateway."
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

## Why the per-call override was not enough — and the root cause

`runTimeoutSeconds` is a documented parameter of `sessions_spawn`. It
could not be set: every attempt was rejected by schema validation with

```
Invalid arguments for tool "openclaw:core:sessions_spawn": runTimeoutSeconds: must be integer.
```

**The root cause is now identified, and it is not the config.** The
`tool_call` wrapper serialises INTEGER arguments as JSON **strings**.
The schema validator then rejects them, because the schema says
`integer`.

Measured from the gateway log — 13 rejections across 5 tools and 5
different integer fields:

| tool | field |
|---|---|
| `sessions_history` | `limit` |
| `sessions_send` | `timeoutSeconds` |
| `sessions_spawn` | `runTimeoutSeconds` |
| `subagents` | `recentMinutes` |
| `subagents` | `timeoutSeconds` |

And the log shows the coercion directly. A call I made with an unquoted
JSON number:

    tool_call(id="subagents", args={action:"list", recentMinutes: 5})

was logged as

    "recentMinutes":"5"

— quoted — and rejected with `recentMinutes: must be integer`.

The contrast that isolates it: values that reach the validator UNQUOTED
work fine (`"limit":50`, `"timeoutSeconds":180`), and they are exactly
the ones written raw into a text field by a model rather than passed
through this wrapper.

**So this is a wrapper bug, and it blocks every integer-typed option on
every tool reached through `tool_call`.** It is why the per-call escape
hatch does not work, and it is worth fixing on its own merits: it
silently removes a documented capability from a whole class of tools.

**Until it is fixed, the config is the only lever.**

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

## How it was verified (2026-11-04)

A delegated lane was asked to run for 13+ minutes as the proof. **It did
not.** The registry recorded runtime 2m33s, and the lane's own report
contradicted itself: "14:12 EST to 14:26 EST" against "19:12 UTC to
19:14 UTC". It ran two `sleep 60`s and reported the arithmetic it
intended rather than the time it spent.

So the timeout was verified by reproducing the resolver against the live
config instead — which tests the code path that actually enforces the
limit:

```js
// dist/spawn-thread-binding-onXlost1.mjs
function resolveConfiguredSubagentRunTimeoutSeconds(params) {
  return resolveNonNegativeIntegerOption(params.runTimeoutSeconds,
    resolveNonNegativeIntegerOption(
      params.cfg?.agents?.defaults?.subagents?.runTimeoutSeconds, 0));
}
```

Against the live config: **3600s (60 min)** from the config default, and
**5400s** from a per-call override. The config path in the resolver is
exactly the key that was changed.

## How to verify

```bash
# 1. confirm the value landed
/usr/bin/python3 -c "import json;d=json.load(open('$HOME/.openclaw/openclaw.json'));print(d['agents']['defaults']['subagents']['runTimeoutSeconds'])"

# 2. restart the gateway so the new default is read
#    (do NOT run this from a tool -- use /update in chat, or the operator
#     restarts it)

# 3. spawn a lane and confirm it is not killed at 600s
```

## A second bug found alongside it: phantom running subagents

Both lanes are terminal — `cancel` on each returns `killed: false` with
`targetState: {state: "terminal", task: {status: "timed_out"}}` — yet
the runtime context block keeps reporting `status=running;
execution=running; delivery=pending` for them.

The gateway log shows why:

```
2026-11-04T08:45:12.525 [agents/subagent-registry] subagent wait timed out;
    deferring terminal state until session reconciliation
```

The registry deferred recording the terminal state, and the
reconciliation never completed, so the stale "running" snapshot is
re-injected into every turn. A live `subagents list` query returns the
correct `status: timeout` / `execution.state: finished`.

That is a second reason the timeout was hard to diagnose from the
inside: the runtime was telling me the lanes were still going while
every measurement said they were not.

## A note on what this proposal does NOT fix

The second failure was not the timeout. The test-quality lane committed
a `git add -A` that swept in three files it had not written and deleted
three others. That is a **coordination** problem — two agents, one repo —
and no timeout setting addresses it.

The durable fix is to give each lane its own worktree, or to have lanes
commit only paths explicitly named in their brief. Until that exists,
dispatching multiple lanes into the same repo is a hazard regardless of
how long they run.
