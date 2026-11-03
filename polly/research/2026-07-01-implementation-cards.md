# Promoted Implementation Cards
**Parent:** `89690c71-743e-4400-95e2-7f955b4d76b6` — Recursive Research Portfolio
**Date:** 2026-07-01

These cards should be created as children of the parent portfolio card. They are ready to be assigned.

---

## Card 1: Implement Dual Persona / Mode System

**Title:** Implement Dual Persona / Mode System
**Board:** polly
**Priority:** high
**Status:** todo
**Skills:** config-editing, openclaw
**Parents:** `89690c71-743e-4400-95e2-7f955b4d76b6`

**Notes:**
Implementation of the R2 research brief at `research/dual-persona-mode-design.md`.

Deliverables:
1. Define `~/.openclaw/modes.json` schema with at least two modes (e.g., `default`, `sage` / `focused`).
2. Each mode specifies: preferred model cost tier, allowed tool sets, routing behavior, and system-prompt emphasis.
3. Add mode resolution logic to agent startup: session-level `mode` field in request or per-agent default.
4. Ensure mode overrides are explicit, reversible, and safe by default.
5. Smoke test with a real OpenClaw session switching modes.

Reference: `research/dual-persona-mode-design.md`

---

## Card 2: Revive Polly-Router

**Title:** Revive Polly-Router
**Board:** polly
**Priority:** high
**Status:** todo
**Skills:** node, openclaw, launchd
**Parents:** `89690c71-743e-4400-95e2-7f955b4d76b6`

**Notes:**
Resurrect the Polly-Router per `projects/polly/POLLY_ROUTER_SPEC.md`.

Deliverables:
1. Audit `polly-router/` repo: identify stale keys, stale provider references, and broken dependencies.
2. Move all live API keys out of `polly-router/config.json` into `~/.openclaw/secrets/` with file mode 600; update config to use env/secret refs.
3. Start the Node.js service on `http://127.0.0.1:4200/v1` and create a LaunchAgent plist for auto-start.
4. Register `polly-router` as an OpenClaw provider in `~/.openclaw/openclaw.json` with a single `auto` model.
5. End-to-end smoke test: route a simple chat completion through Polly-Router and confirm response.
6. Document any provider adapters that are currently broken (Copilot OAuth refresh, Kimi/GLM direct APIs, etc.).

Reference: `projects/polly/POLLY_ROUTER_SPEC.md`, `projects/polly/notes/local-ai-harness-research-2026-06-28.md`

---

## Card 3: Design Explicit Pattern Extraction in OpenClaw

**Title:** Design Explicit Pattern Extraction in OpenClaw
**Board:** polly
**Priority:** normal
**Status:** todo
**Skills:** research, skill_workshop
**Parents:** `89690c71-743e-4400-95e2-7f955b4d76b6`

**Notes:**
R4 design spike. Map the prior context-continuity work (`research/context-continuity-solutions.md`) onto explicit pattern extraction.

Deliverables:
1. A design brief (markdown) that defines what an "explicit pattern" is in the OpenClaw/Polly context: recurring file edits, recurring subagent briefs, recurring debug sequences, recurring routing decisions.
2. A proposed mechanism for the agent to notice these patterns, suggest a skill or procedure, and request human approval.
3. Integration points with the existing Skill Workshop tool and `skill_workshop` action.
4. Use now-working `web_search` to verify any prior art (OpenAI operator patterns, Claude projects, etc.).
5. Open questions and risks section.

Reference: `research/context-continuity-solutions.md`

---

## Optional / Deferred Cards

### Card 4: Compression Language Feasibility (R1)
**Status:** Research not produced. Either close or rescope as a short spike.

### Card 5: Agentic Personas Reliability & Frictionless Local Operation (R5)
**Status:** Research not produced. Likely folds into Card 2 (Polly-Router) and Card 1 (Mode System).

### Card 6: Skill Workshop Process Design (R6)
**Status:** No formal brief produced, but Skill Workshop tool is operational. Could be a short process-design doc or folded into Card 3.
