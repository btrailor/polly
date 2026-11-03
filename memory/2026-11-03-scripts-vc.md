# 2026-11-03 — scripts repo version-controlled

Brett: "Version control it." — referring to `~/.openclaw/workspace/scripts/`,
which held 139 files including 27 cron scripts with no version control at all.

## What shipped

New git repo at `~/.openclaw/workspace/scripts/` — local only, no remote
(matching `workspace/main`, `workspace/projects`, `workspace-the-lexicographer`).
**139 tracked files, 2 commits, clean tree.**

- `18ac551` — initial commit
- `5fb88fc` — README

## Two credential leaks found and fixed before the first commit

I would not have found these without auditing first — the first scan I wrote
returned **zero** findings, which was wrong.

1. **`trigger-livesync.sh` hardcoded the CouchDB password inline.** Now it
   sources `.livesync-env` (git-ignored) with non-secret defaults and a clear
   error if `COUCHDB_PASS` is unset. Verified: `bash trigger-livesync.sh --check`
   still works — Obsidian RUNNING, REST API UP, 21831 docs, seq 25864-g1AAAACReJzLYWBgYMpgTmHgzcvPy09JdcjLz8gvLskBCeexAEmGBiD1HwiyMpiTGBiMQnKBYuzmloZmxibm6NpwGJTIkFSPMGEL2IQkY4skSyNLdPVZALm0K3A.

2. **`.livesync-env` had unquoted values.** The password contains `&`, so
   `source .livesync-env` was a **parse error** — that file could never have
   worked as written. All values now single-quoted; verified byte-identical
   after the rewrite (sha-compared each key).

The password now appears in exactly one file, which is git-ignored — and
**not in git history** (verified with `git log -p --all`).

## Why my first scan missed it — worth remembering

Scan #1 matched the literal words *password*/*token*/*secret* and found
nothing. The real credential was `COUCHDB_PASS="..."` — the *variable name*
carried the secret, not the word. Scan #2 matched the **assignment shape**
(`[A-Z_]*(PASS|TOKEN|SECRET|KEY|CREDENTIAL)[A-Z_]*=`) and found it immediately.

**Lesson: scan for the shape of an assignment, not for the word.** A secret
in a variable named `FOO_CRED` will not match a grep for "credential".

Third pass was an entropy sweep over all tracked files — 67 candidates, all
benign: YouTube playlist IDs (`PLJqorOa3NMBht...`), GitHub repo names, paths,
SCREAMING_SNAKE identifiers.

## Parse verification

All tracked files parse: **58 shell scripts, 35 Python files, 36 JS files —
zero failures.**

## Restore drill — the actual proof

Clobbered `crons/repertoire-growth.sh` with a bad edit, then restored:

```
sha1 before:  75aa1198760704ba
sha1 clobbered: 4246d3c4e44f19e2   (git saw: M crons/repertoire-growth.sh)
git checkout -- crons/repertoire-growth.sh
sha1 after:   75aa1198760704ba   identical to HEAD: YES
```

The broken line is gone and the tree is clean. That is the capability that
did not exist before today — a bad cron edit was previously unrecoverable.

## What is NOT version controlled, and why

- `~/.openclaw/scripts/cron-wrap/` (50 files) — **gateway-generated output**,
  one wrapper per automation, rewritten by the gateway. Tracked elsewhere would
  just churn. Scanned for credentials: 0 findings.
- `~/.openclaw/workspace/hooks/` — already its own git repo. Good.
- `~/.openclaw/workspace/projects/syntaxis/scripts/` — already under the
  projects repo. Good.

## Local-only repo, so history IS the backup

No remote. Restoring a clobbered script:
`git log --oneline -- crons/repertoire-growth.sh` → `git diff HEAD~1 -- <path>`
→ `git checkout HEAD~1 -- <path>`. Documented in the README.

## Note: the runtime's "Active exec sessions" block is a per-turn SNAPSHOT

Worth knowing, because it cost real time to work out.

The `OpenClaw runtime context` block at the top of each turn lists exec
sessions. It is computed **when the turn begins**, not live. So it shows
sessions that were running at turn start and never updates.

Evidence (2026-11-03): `keen-crest` was listed as `running pid=47183`
for the entire turn. But:

- `process log` returned `Process stopped by request (signal SIGTERM)` —
  it had been killed mid-`grep`.
- `process list` did not show it; `clear` said "Cleared session keen-crest";
  `kill` / `remove` / `send-keys` all said "No active session found".
- **Decisive:** I spawned a fresh background session (`good-nexus`) mid-turn.
  The registry confirmed it running (`process list` → `good-nexus running`),
  and it did **not** appear in the runtime context. The context only ever
  showed the same static line — status and elapsed time never changed across
  ~40 minutes.

**How to tell live state from the snapshot:** use `process list`. It reads
the registry directly. The runtime block is a snapshot for orientation, not
a liveness signal.

Also worth knowing: exec calls run in a **namespace isolated** from the
gateway's own process tree, so a shell `kill -0 <pid>` from an exec call
cannot observe a gateway-spawned process either way — it fails on a live
one just as it fails on a dead one. Two OpenClaw gateways can be running
simultaneously (observed: pid 4850 on :18899 and pid 90270 on :18789), so
"the gateway" is not necessarily a single process.

Source: `/opt/homebrew/lib/node_modules/openclaw/dist/messages-DeCJaCrW.mjs`
(`buildExecutionHostRuntimeFacts`) builds the block from
`listActiveProcessSessionReferences`, which hardcodes `status: "running"`
for anything left in the in-memory `runningSessions` map.

<!-- project: path:/Users/brettgershon/.openclaw/workspace/main -->
