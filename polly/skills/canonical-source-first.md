# Canonical Source First

This workspace has wrapper directories, legacy redirects, and stale copies. Editing the wrong copy wastes the work and, worse, makes two copies diverge. Locate the canonical source before your first edit.

## Rules

1. Before editing any project, check whether the directory is the implementation or a context wrapper. Read its `README.md` and `.context/STATE.md` first — wrappers say so ("This is the project context wrapper... canonical source lives at ...").
2. Known split: `projects/polly-router/` is the tracking wrapper; the canonical router repo is `~/.openclaw/workspace/polly-router/` (LaunchAgent `com.brett.polly-router` runs `dist/server.js` from there). The `polly-router.js` and `routing_config.yaml` inside the wrapper are outdated copies — never edit them (`projects/polly-router/.context/STATE.md`, Cleanup Plan).
3. A runtime pin defines canonicity: whatever path the LaunchAgent plist, cron job, or gateway config points at is canonical. Moving canonical source requires updating the plist and reloading the agent — treat that as an infra change (see infra-change-rollback).
4. Honor legacy redirects; don't resurrect them. `projects/polly/PROJECT_STATE.md` says "This file is now a legacy redirect. Active project state has moved to `.context/STATE.md`." Write to the new location only.
5. If you find two divergent copies of a file, do not merge by intuition. Determine which one the runtime uses, declare it canonical in `.context/MEMORY.md`, and reduce the other to a pointer.
6. Uncommitted operational files are a trap: the router's `com.brett.polly-router.plist` and `launchagent-update.sh` exist locally but not in the Git repo. If it isn't committed, it will be lost on the next clone — commit runtime config to the canonical repo.

## Worked example

The June 1 router outage was prolonged by exactly this split: the crash log said `Cannot find module '.../workspace/polly-router/dist/index.js'` — a path in the canonical repo — while a same-named `projects/polly-router/` directory sat in the projects tree with stale source. The 2026-07-05 state doc had to formalize the resolution: "leave the canonical repo where it is, but make `projects/polly-router/` a clean context wrapper, not a stale source copy," and flagged "Two directory names create confusion" as a standing risk. One minute of checking `launchctl`/plist paths tells you where the real code lives.
