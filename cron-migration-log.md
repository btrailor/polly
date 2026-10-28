# Cron → Session Migration Log

**Date:** 2026-09-02  
**Operator:** Polly (main)  
**Goal:** Migrate 29 active Telegram-delivery cron jobs to dedicated OpenClaw UI sessions grouped by category.

## Summary

Migrated 28 of 29 cron jobs from Telegram delivery to dedicated UI sessions. 1 job (`1018b3ea` Continuation Nightly Sweep) was intentionally skipped per instructions (erroring, needs separate fix). All jobs now deliver output to category-grouped sessions visible in the OpenClaw Control UI sidebar instead of Telegram.

**Failure alert settings were preserved** on all jobs — Telegram alerts remain as a safety net for failures.

---

## Phase 1: agentTurn Jobs (3 jobs)

These jobs had `--message` prompts and only needed automation edits to switch delivery from Telegram to UI sessions.

| Job ID | Name | Agent | Session Target | Result |
|---|---|---|---|---|
| `f464e736` | AllDebrid Key Health Monitor | main | `session:cron-infra` | ✅ delivery: none |
| `21d6dd26` | Mac Studio Node Duplicate Count Monitor | main | `session:cron-infra` | ✅ delivery: none |
| `20fc56ac` | Janitor — Daily Vault Scan | the-janitor | `session:cron-vault` | ✅ delivery: none |

**Commands run:** `openclaw automations edit <id> --agent <agent> --session session:cron-<cat> --no-deliver --clear-to --clear-channel --clear-thread-id`

---

## Phase 2: Wrapped Command Jobs (16 jobs)

These jobs already had wrapper scripts at `/Users/brettgershon/.openclaw/scripts/cron-wrap/<job-id>.sh`. For each job:

1. **Edited the wrapper script:** Changed `SESSION_ARGS` to use the new category session key, and removed the Telegram delivery block (the `openclaw message send` call and associated formatting).
2. **Updated the automation:** Set `--session session:cron-<category> --no-deliver --clear-to --clear-channel --clear-thread-id`.

### Wrapper Script Changes

| Job ID | Name | Old SESSION_ARGS | New SESSION_ARGS | Telegram Block Removed |
|---|---|---|---|---|
| `7da3d6e9` | Learning Sweep | *(empty)* | `--session-key agent:main:cron-infra` | ✅ |
| `76e69475` | Ecosystem Scout | `agent:main:ecosystem-scout` | `agent:main:cron-infra` | ✅ |
| `aa517067` | Weekly Router Audit | `agent:main:router-audit` | `agent:main:cron-infra` | ✅ |
| `bcce5ef3` | Media Stack Weekly Health | `agent:main:cron:bcce5ef3` | `agent:main:cron-infra` | ✅ |
| `71976baa` | Model Landscape Scout | `agent:main:cron:71976baa` | `agent:main:cron-infra` | ✅ |
| `0e1d7348` | Morning Brief | `agent:main:morning-brief` | `agent:main:cron-knowledge` | ✅ |
| `f78f4d8e` | Daily Job Scan | `agent:main:job-scan` | `agent:main:cron-knowledge` | ✅ |
| `6b46ce51` | Sefirot Skill Pilot | *(empty)* | `agent:main:cron-knowledge` | ✅ |
| `85e2e00d` | Saturday Kenpo | `agent:main:cron:85e2e00d` | `agent:main:cron-knowledge` | ✅ |
| `b7168bb0` | Weekly Synthesis | `agent:main:weekly-synthesis` | `agent:main:cron-knowledge` | ✅ |
| `3feff276` | Overnight Polly Architecture | *(empty)* | `agent:main:cron-vault` | ✅ |
| `2114a874` | Janitor Weekly Deep Audit | `agent:the-janitor:cron:2114a874` | `agent:the-janitor:cron-vault` | ✅ |
| `f4db3c0c` | Continuation Morning Dispatcher | *(empty)* | `agent:main:cron-vault` | ✅ |
| `2f507d9a` | Daily Memory Log | *(empty)* | `agent:main:cron-memory` | ✅ |
| `a61633ae` | Daily Wiki Lint | *(empty)* | `agent:main:cron-memory` | ✅ |
| `5de6aab7` | Weekly Wiki Deep Audit | `agent:main:cron:5de6aab7` | `agent:main:cron-memory` | ✅ |

All 16 automation edits confirmed: `delivery: none`.

---

## Phase 3: Unwrapped Command Jobs (8 jobs)

These jobs ran shell scripts directly. Created a wrapper script + message file for each, following the existing wrapper pattern.

### Created Files

For each job, two files were created:
- `/Users/brettgershon/.openclaw/scripts/cron-wrap/<job-id>.sh` — wrapper script
- `/Users/brettgershon/.openclaw/scripts/cron-wrap/<job-id>.msg.md` — agent message file

The wrapper calls `openclaw agent --agent main --session-key agent:main:cron-<category> --message-file <msg-file> --json`, extracts the result text, and prints it (no Telegram delivery).

| Job ID | Name | Original Script | Category | Session Target |
|---|---|---|---|---|
| `ee176466` | Janitor Daily | `scripts/crons/janitor-daily.sh` | infra | `session:cron-infra` |
| `6a20cf63` | Knowledge Skill Health | `scripts/crons/knowledge-health.sh` | infra | `session:cron-infra` |
| `d050e85d` | Knowledge Gap Research Dispatcher | `scripts/crons/knowledge-gap-research.py` | knowledge | `session:cron-knowledge` |
| `97ad9629` | Knowledge Gap Review Gate | `scripts/crons/knowledge-gap-review.sh` | knowledge | `session:cron-knowledge` |
| `51e2dee0` | Vault Mount Watchdog | `scripts/crons/mount-watchdog.sh` | vault | `session:cron-vault` |
| `a746bf7d` | Loom Index Update | `projects/the-loom/scripts/loom-cron.sh` | loom | `session:cron-loom` |
| `d5bb9bd7` | Repertoire Growth | `scripts/crons/repertoire-growth.sh` | projects | `session:cron-projects` |
| `80581f0f` | Quarterly Workspace Review | `scripts/crons/quarterly-review.sh` | quarterly | `session:cron-quarterly` |

Automation update command for each:
```
openclaw automations edit <id> --agent main --session session:cron-<category> --command "sh -lc /Users/brettgershon/.openclaw/scripts/cron-wrap/<id>.sh" --no-deliver --clear-to --clear-channel --clear-thread-id
```

All 8 confirmed: `delivery: none`.

---

## Phase 4: Session Groups

Created 7 new session groups via `openclaw gateway call sessions.groups.put`, preserving the 2 existing groups.

**Final group catalog:**

| Position | Group Name |
|---|---|
| 0 | Claw Work *(existing)* |
| 1 | Dev Migration *(existing)* |
| 2 | Cron — Infra |
| 3 | Cron — Knowledge |
| 4 | Cron — Vault |
| 5 | Cron — Memory |
| 6 | Cron — Loom |
| 7 | Cron — Projects |
| 8 | Cron — Quarterly |

Sessions will appear in their group once the cron jobs run and create session entries. The `agent:main:cron-infra` session was patched to the "Cron — Infra" group during verification.

---

## Phase 5: AllDebrid Cleanup Fix

| Job ID | Name | Change |
|---|---|---|
| `7a63c16f` | AllDebrid Cleanup | `--announce` → `--no-deliver`, cleared `--to`, `--channel`, `--thread-id` |

Result: `delivery: none`, `sessionTarget: session:cron-infra`.

---

## Verification

1. **Triggered:** `openclaw automations run f464e736-d522-45f9-8f5f-fc4ec3e74ebf` (AllDebrid Key Health Monitor)
2. **Waited 12 seconds**
3. **Confirmed:** Session `agent:main:cron-infra` exists in the session store:
   - Key: `agent:main:cron-infra`
   - Session ID: `8258dd45-496a-4c95-937b-1965705a0e37`
   - Status: `done`
   - Model: `kimi-k2.7-code` (via ollamapro)
   - Runtime: 8.8 seconds
   - Created via: `cron`
4. **Group assignment:** Patched session `category` to "Cron — Infra" via `sessions.patch`

---

## Not Touched (per instructions)

- `1018b3ea` — Continuation Nightly Sweep (erroring, needs separate fix)
- All failure alert settings (Telegram alerts remain as safety net)
- All disabled jobs
- Skill-collection-review jobs
- Heartbeat jobs

---

## File Inventory

### Wrapper scripts edited (16):
- `/Users/brettgershon/.openclaw/scripts/cron-wrap/{7da3d6e9,76e69475,aa517067,bcce5ef3,71976baa,0e1d7348,f78f4d8e,6b46ce51,85e2e00d,b7168bb0,3feff276,2114a874,f4db3c0c,2f507d9a,a61633ae,5de6aab7}.sh`

### Wrapper scripts + message files created (8):
- `/Users/brettgershon/.openclaw/scripts/cron-wrap/{ee176466,6a20cf63,d050e85d,97ad9629,51e2dee0,a746bf7d,d5bb9bd7,80581f0f}.sh`
- `/Users/brettgershon/.openclaw/scripts/cron-wrap/{ee176466,6a20cf63,d050e85d,97ad9629,51e2dee0,a746bf7d,d5bb9bd7,80581f0f}.msg.md`

### Automations updated (28 total):
- 3 agentTurn jobs (Phase 1)
- 16 wrapped command jobs (Phase 2)
- 8 unwrapped command jobs (Phase 3)
- 1 AllDebrid Cleanup fix (Phase 5)