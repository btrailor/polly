# Infra Changes Ship With Snapshot, Acceptance Test, and Rollback

Anything touching a running service — LaunchAgents, indexes, ports, gateway config, provider chains — gets three things written before you change it: a snapshot of current state, an acceptance test that proves the change worked, and a rollback path. This system's services fail in loops (see debug-from-logs); an untested change plus KeepAlive equals an outage.

## Rules

1. Snapshot first. Copy the live artifact (index files, config, plist) to a dated backup directory before touching it. Name it by date: `backup_2026-07-04/`.
2. Stop the service before mutating its data. `launchctl unload` the agent; verify the process is gone and the port is free (`lsof -i :<port>`) before proceeding. Mutating under a live watcher corrupts.
3. Write the acceptance test before making the change, and make it concrete: N specific commands with expected results, not "check it works."
4. Write the rollback as executable steps: which processes to kill, which files to restore where, which script args to revert. If you can't write the rollback, you don't understand the change well enough to make it.
5. Prefer clear errors over silent degradation in the change itself: "If a collection file is missing, return a clear error instead of empty results" — empty results get trusted; errors get fixed.
6. After the change: reload, run the acceptance test, record the result in `.context/STATE.md`. An infra change without a recorded verification is unfinished.

## Worked example

`projects/polly/.context/knowledge-implementation-plan_2026-07-04.md` (knowledge-skill collection split — separating wiki-bridge chat vectors from the vault index) is the template. It has all the parts, in order: stop (`launchctl unload ~/Library/LaunchAgents/com.polly.knowledge-skill.plist`), snapshot (`cp .../knowledge.db .../backup_2026-07-04/index/`), the change (per-collection `--vault-spec` args), relaunch, acceptance ("Run 5 test queries against `http://127.0.0.1:4201/search` with `"collection": "vault"` and confirm top results come from `/Volumes/polly-workspace/vault` notes, not bridge chat files"), and rollback ("Kill new processes. Restore ... knowledge.db and knowledge.faiss ... Temporarily revert start_knowledge_skill.sh").

Counter-example: the router LaunchAgent originally shipped with bare `KeepAlive=true` and no health verification — that unreviewed config choice became the 1,051-error restart spiral of June 1.
