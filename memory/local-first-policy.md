# Local-First Enforcement — Must Not Regress

**Observed:** 2026-10-25 · **Status:** active

<!-- project: path:/Users/brettgershon/.openclaw/workspace/main -->

- Never let Syntaxis pipeline work route to a cloud model. The point of Syntaxis is to make
  small local models capable through script chaining, constrained action menus, and
  deterministic gates. Cloud models are a fallback of last resort, never a default.
- The `story-idea` conductor must always run against `http://localhost:11434` with
  `qwen2.5-coder:32b`. Never Muse Glimmer (4211) for conductor action selection — it runs
  `--parallel 1` and deadlocks against a script's internal generation call.
- On a 64 GB Mac Studio, `qwen2.5:72b` (47.4 GB) cannot coexist with a resident
  `qwen2.5-coder:32b` (19.9 GB) — 67.3 GB > 64 GB. The Ollama runner dies with
  `GGML_ASSERT([rsets->data count] == 0)` and the router silently falls through to cloud
  (`ollamapro/kimi-k2.7-code`). The 32B is the heavy-tier local model for this reason, and
  that is set in the **source default** (`DEFAULT_OLLAMA_MODELS` in
  `polly-router/src/config.ts`) as well as the live `config.json` — `config.json` is
  gitignored, so a fix living only there would not be committed.
- `modes.json` (repo root of `workspace/polly-router/`, tracked in git) defines the modes.
  `~/.openclaw/modes.json` is a **symlink** to it, so there is one source of truth. The
  router prefers the repo copy, then falls back to the legacy path.
- The `syntaxis` mode: `flags.absolute: true` (strips the entire cloud chain) with
  `disableSubagents: false` (still allows delegation). Use it for Syntaxis pipeline work.
  `ops` and `lockdown` both disable subagents and so cannot be used.
- When a local model fails and the router falls through to a cloud provider, check the
  Ollama runner health first — the local-first gate is usually working correctly and the
  local endpoint is what broke.
- Verify a regression test can actually fail. A test that read the live (already-fixed)
  `config.json` passed against the bug and proved nothing; asserting the source default
  and re-injecting the bug is what makes it a real guard.

**Details:** `main/reports/local-first-enforcement-2026-10-25.md`
**Routing policy:** `projects/syntaxis/specs/story-idea-pipeline.md` §7
