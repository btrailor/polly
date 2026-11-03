# Debug From Logs — Count, Separate, Stop the Bleeding

When a service misbehaves, do not read the log top to bottom and do not fix the first error you see. Count error types, separate independent failure modes, stop the active damage, then root-cause.

## Rules

1. First move: count occurrences by error signature, not read prose. `grep -c "Port 4200 in use" ~/.openclaw/logs/polly-router.err.log`, `grep -c '"status":413' ...`, `grep -c "timeout after" ...`. The counts tell you which failure is systemic and which is noise.
2. Assume multiple independent failure modes until proven otherwise. List them separately with their own evidence, severity, and fix. One symptom (subagent timeouts) can have four causes.
3. Stop the bleeding before diagnosing: kill the restart loop, unload the LaunchAgent, free the port, verify with `lsof -i :4200`. A crash-restart spiral generates thousands of log lines that bury the original error.
4. Watch for `KeepAlive` respawn spirals specifically: process crashes → launchd respawns instantly → old process still holds the port → new one fails → repeat. Fix: unload, `pkill`, sleep, verify port free, then reload. Long-term: `KeepAlive: SuccessfulExit=false` + `ThrottleInterval` (applied 2026-06-01).
5. End every incident writeup with checkable success criteria ("No 'Port 4200 in use' errors for 24h", "Router uptime >99% over 7 days") and a diagnostic-commands block so the next incident starts warm.
6. Standard router diagnostics live in `projects/polly-router/polly-router-recovery-plan-2026-06-01.md` §Diagnostic Commands. Start there for anything on port 4200.

## Worked example

June 2026: subagents were failing to route. `polly-router-recovery-plan-2026-06-01.md` shows the method. Counting found `Port 4200 in use` × 1,051 against only 4 successful starts — a LaunchAgent crash-restart loop, not a routing bug. Separating modes found four independent causes: (1) the restart loop, (2) missing `dist/index.js` (`Cannot find module '/Users/brettgershon/.openclaw/workspace/polly-router/dist/index.js'` — plist pointed at `dist/server.js`, something required `index`), (3) Groq 413/429 limits (`llama-3.3-70b-versatile`, 12K TPM), (4) knowledge-skill/QMD probe timeouts. Fixing any one alone would have left the system broken. The plan ordered them: stop loop → fix module path → rebuild → reload → then the provider-chain work.
