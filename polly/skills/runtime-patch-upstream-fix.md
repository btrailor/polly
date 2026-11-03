# Runtime Patch, Upstream Fix — Always Paired

Patching a generated, vendored, or dist file makes the system work today and silently break on the next upgrade. Every runtime patch must be paired, at creation time, with a recorded durable fix.

## Rules

1. A runtime patch is any edit to: `node_modules/`, `dist/` output, Homebrew-installed package internals, or any file a build/upgrade will regenerate.
2. Never ship a runtime patch alone. In the same session, record the upstream fix: what file/config/repo would make the patch unnecessary, and where that work is tracked (workboard card, STATE.md blocker, or notes entry).
3. Write the pairing where the next reader will find it: the project's `.context/STATE.md` under Blockers or Risks, with the exact patched path. An unpaired patch discovered later is treated as an incident.
4. After any OpenClaw (or other patched package) upgrade, re-check every recorded runtime patch. Assume it was overwritten until verified.
5. Prefer config over patch when possible. Half the time the "bug" is a missing env var or a mis-shaped secret ref, not the code.

## Worked example

Week 1's web-search blocker: OpenClaw's Gemini provider passed the API key via the `x-goog-api-key` header, which the grounding endpoint rejects — it needs a `?key=` query param. The fix required editing `/opt/homebrew/lib/node_modules/openclaw/dist/gemini-web-search-provider.runtime-DkXJvYLT.js` — a dist file inside a Homebrew-installed package. `2026-07-01-week1-synthesis.md` did this correctly: it shipped the patch and recorded, under Risks: "The local patch to `gemini-web-search-provider.runtime-DkXJvYLT.js` will be overwritten on OpenClaw upgrade. A durable upstream fix is still needed." Note the same fix also needed two config changes (`GEMINI_API_KEY` in the gateway env, `id: "value"` secret-ref shape in `openclaw.json`) — rule 5: the patch was only a third of the repair.

The overnight report generalized this as anti-sprawl rule #1 ("the runtime patch is the bandage; the upstream fix removes the bandage") — one of the few parts the audit kept as "engineering-ready policy. Can be adopted immediately."
