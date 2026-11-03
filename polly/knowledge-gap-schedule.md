# Knowledge Gap Job Schedule

Part of the Self-Learning Knowledge Gap Skill ([workboard parent](workboard://default/f1b4c17d-4f06-4dba-ad0b-0d503b1c33a3)).

## Active jobs

| Job | Script | Cadence | Delivery |
|-----|--------|---------|----------|
| Knowledge Gap Research Dispatcher | `scripts/crons/knowledge-gap-research.py` | hourly at :05 ET | Telegram topic 2 (Polly research) |
| Knowledge Gap Review Gate | `scripts/crons/knowledge-gap-review.sh` | daily at 09:00 ET | Telegram topic 2 (Polly research) |

Both jobs are registered as OpenClaw cron jobs with `declarationKey` idempotency.

- Dispatcher ID: `d050e85d-c952-4f3c-a214-b8a49b740902`
- Review Gate ID: `97ad9629-6b80-4874-b164-c4ea06cb1f2b`

## Telegram delivery topic

- Chat: `-1004332373852`
- Thread: `2` — Polly research / briefings thread (same as Morning Brief and Polly Research Portfolio).
- Mode: `announce` with `bestEffort: true` so a delivery glitch does not fail the run.

## How they interact with the nightly bloom job

1. **Nightly bloom** (`com.brett.bloom-captured`, 02:00 ET) reads `vault/20-Active/captured/`, promotes `bloom: raw-ingest` notes into domain folders, and reindexes the Knowledge Skill.
2. The `SelfLearningGapHook` in the Knowledge Skill indexer records new knowledge gaps in `system/knowledge-gaps.jsonl` whenever a captured note is indexed.
3. The **dispatcher** runs hourly at :05 ET, scans the ledger for `status: open` / `gap_type: knowledge_gap`, and — because `system/self-learning.json` keeps `progressive_autonomy: review` — writes scaffolds to `vault/20-Active/gaps/pending-review/`.
4. The **review gate** runs daily at 09:00 ET and posts the list of pending-review notes to Telegram topic 2 so the operator can move approved notes to `vault/20-Active/gaps/approved/`.

## Safety: no `auto` levels in cron

The dispatcher script supports `auto-topic`, `auto-domain`, and `auto` autonomy levels, but the cron schedule is only enabled while `progressive_autonomy` is set to `review`. Until the real subagent research path (`the-researcher` + web/cloud research) is proven safe, do **not** change `system/self-learning.json` to an auto level, and do **not** load the LaunchAgent plists if the OpenClaw cron jobs are already active (that would cause duplicate runs).

## LaunchAgent fallback

Plists are committed to the workspace for local-schedule fallback or log-only operation:

- `com.brett.knowledge-gap-research.plist`
- `com.brett.knowledge-gap-review.plist`

To use them instead of OpenClaw cron:

```sh
./scripts/crons/install-knowledge-gap-schedule.sh --method launchd
# or --method both (not recommended; causes duplicate runs)
```

## Management

```sh
# List jobs
openclaw cron list | grep -i 'Knowledge Gap'

# Run manually
openclaw cron run d050e85d-c952-4f3c-a214-b8a49b740902 --wait
openclaw cron run 97ad9629-6b80-4874-b164-c4ea06cb1f2b --wait

# Reinstall / repair
./scripts/crons/install-knowledge-gap-schedule.sh --method openclaw
```

## What remains

- The dispatcher currently creates **manual review scaffolds** only. Real subagent research (`auto-topic` / `auto-domain` / `auto`) is implemented in code but disabled at the config level until proven safe.
- No failure-alert wiring is installed on the cron jobs yet. Add with `openclaw cron edit --failure-alert ...` if desired after the jobs have run cleanly for a few days.
- The review gate posts a summary; it does not yet accept Telegram callback/reply actions to approve or decline a note.
