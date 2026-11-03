# Syntaxis × Polly-Router Integration Spec

> Status: DRAFT
> Created: 2026-08-12
> Owner: Brett Gershon
> Related: Polly-Router (routing layer), Syntaxis (procedural capability system), Workboard (implementation tracking)

---

## 1. Purpose

Enable Polly-Router to route work to local models when Syntaxis has built-out capability for the task type, and fall back to cloud models when it hasn't. This generalizes the existing RAG-based routing pattern (local when knowledge context exists, cloud when absent) to cover procedural capability, not just knowledge retrieval.

## 2. Architecture Overview

```
Request → Polly-Router
               │
               ├─ 1. Classify task type (agent identity, request tags, keywords)
               │
               ├─ 2. RAG signal: is there relevant knowledge context? (existing)
               │
               ├─ 3. Syntaxis signal: does the capability manifest
               │    declare this task type as supported? (new)
               │
               ├─ 4. Routing decision:
               │    ├─ Syntaxis + RAG → local model (best case)
               │    ├─ Syntaxis only  → local model (procedure without deep context)
               │    ├─ RAG only      → cloud model (knowledge but no procedure)
               │    └─ Neither       → cloud model (fallback)
               │
               └─ 5. Degraded mode: if local model fails N consecutive times
                    for a capability, temporarily mark cloud-only
```

### Signal priority

Both Syntaxis and RAG signals independently influence routing. Syntaxis is the stronger signal — it means "a local model can handle this task type competently." RAG means "there's relevant context to draw from." The routing matrix:

| Syntaxis | RAG   | Route | Rationale |
|----------|-------|-------|-----------|
| Yes      | Yes   | Local | Best case — capability + context |
| Yes      | No    | Local | Procedure is strong enough to route local |
| No       | Yes   | Cloud | Context helps but no local capability |
| No       | No    | Cloud | Default fallback |

## 3. Capability Manifest

### Location
`~/.openclaw/workspace/syntaxis/capabilities.yaml`

### Format
YAML — human-readable, git-versionable, no build step.

### Schema
```yaml
# Default models per domain (override at task-type level if needed)
domain_defaults:
  coding:
    local_model: ollama-32b/qwen2.5-coder:32b
  general:
    local_model: muse-glimmer

# Capability declarations
capabilities:
  - domain: coding
    task_types:
      - id: norns-scripts
        status: active          # active | beta | deprecated
        local_model: null        # null = inherit from domain_defaults
      - id: avr32-firmware
        status: active
        local_model: null
      - id: python-data
        status: beta
        local_model: null
  - domain: general
    task_types:
      - id: summarization
        status: active
        local_model: null
      - id: email-drafting
        status: active
        local_model: null
```

### Design decisions

1. **Task-type granularity** — capabilities are declared at the task-type level (e.g., `norns-scripts`), not domain level. This prevents over-routing (sending Python to Qwen when Syntaxis only supports norns Lua) and under-routing (sending everything to cloud because not all coding is supported).

2. **Domain defaults with override** — `domain_defaults` declares a default local model per domain. Individual task types can override by setting `local_model` to a specific model. Setting it to `null` inherits the domain default. This means swapping the domain-wide model (e.g., installing a better coder model) is a one-line change in `domain_defaults`, not an edit to every task-type entry.

3. **Status field** — `active` means the router can route to it. `beta` means Syntaxis has partial support — the router can route to it but should log it for monitoring. `deprecated` means the capability is being retired — the router routes to cloud and flags for cleanup.

4. **Syntaxis owns the model mapping** — the manifest declares which local model per capability/domain. The router reads this and routes accordingly. The router's remaining job is fallback (when local is unreachable) and degraded-mode tracking.

## 4. Manifest Lifecycle

### Authoring responsibility
Whoever builds or modifies a Syntaxis capability domain updates the manifest as part of the same work. Adding a capability entry to the manifest is a completion step — the capability isn't "done" until the manifest reflects it.

### Update triggers

1. **Write-time (primary)** — when a Syntaxis capability is built, extended, or retired, the author updates the manifest. This is enforced by convention and the audit sweep, not by a pre-commit hook.

2. **Audit-time (safety net)** — a periodic sweep (cron job or workboard dispatch) scans the Syntaxis directory structure and compares against the manifest:
   - Capability directories without manifest entries → flag as "unregistered"
   - Manifest entries without corresponding directories → flag as "orphaned"
   - Model references that don't exist in the current Ollama installation → flag as "stale model"
   
   Mismatches are flagged for review, not auto-corrected. The audit writes results to `~/.openclaw/workspace/syntaxis/audit-report.md`.

### Validation
On startup (and on file-change watch), the router validates the manifest:
- Malformed YAML → log error, fall back to cloud-only, alert
- References to models not installed in Ollama → log warning, mark those capabilities as cloud-only, continue with valid entries
- Empty manifest → log warning, route everything to cloud (safe default)

### Versioning
The manifest is a plain text file in the workspace git repo. Git history is the version history. No internal version field needed. The router reads whatever is on disk.

### Changing a capability's model
- **Domain-wide change** (e.g., new coder model installed): edit `domain_defaults` — one line, affects all task types that inherit.
- **Task-type-specific change** (e.g., AVR32 firmware works better on GLM 5.2 than Qwen): set `local_model` on that task type to override the domain default.
- **Removing a model** (e.g., model uninstalled): remove or update the entry. The router's validation will catch stale references on next startup.

## 5. Router behavior

### Task-type classification
The router identifies the task type from the incoming request using:
- **Agent identity** — coding agent → coding domain; main agent → general domain
- **Request tags** — explicit tags in the request metadata (if available)
- **Keyword matching** — fallback heuristic (e.g., "norns", "lua", "crow" → `norns-scripts`)

This classification already exists for RAG routing; the Syntaxis signal adds a second lookup using the same classified task type.

### Routing decision
```
task_type = classify(request)
syntaxis_supported = manifest.lookup(task_type)
rag_context = rag.search(request)

if syntaxis_supported and local_model_available:
    route_to(local_model)
elif rag_context and not syntaxis_supported:
    route_to(cloud_model)
else:
    route_to(cloud_model)
```

### Fallback chain (two-tier)
1. **Local** — the model declared in the manifest for this task type
2. **Cloud** — the router's configured cloud fallback (Kimi K2.7/K3 for general, GLM 5.2 for coding)

No middle tier. The decision is binary: local can handle this, or cloud does.

### Degraded mode
- If a local model fails (timeout, OOM, node down), the router falls back to cloud and logs the failure
- After 3 consecutive local failures for the same capability, the router temporarily marks that capability as cloud-only
- Cloud-only is a runtime flag, not a manifest change — it resets on router restart or after a manual "retry local" command
- Failures are logged to `~/.openclaw/workspace/syntaxis/failure-log.md` for diagnosis

## 6. Model assignments (initial)

| Domain | Task types | Local model | Cloud fallback |
|--------|-----------|-------------|----------------|
| General | summarization, drafting, email | Muse-Glimmer | Ollama Pro Kimi K2.7 (or K3 when available) |
| Coding | norns-scripts, avr32-firmware, python-data | Qwen 2.5 Coder 32B (local) | Ollama Pro GLM 5.2 |

These are starting points. The manifest's `domain_defaults` makes domain-wide swaps a one-line change.

## 7. Current Syntaxis state

Survey completed 2026-08-12. Full inventory: `~/.openclaw/workspace/projects/polly/.context/syntaxis-survey.md`

**Summary:** Syntaxis is substantially built out — 108+ files across the workspace. All material lives in the workspace; nothing in the vault.

### Operational capabilities (active)

| Domain | Task type | Pack/Scaffold | Status | Validated |
|--------|-----------|---------------|--------|-----------|
| Coding | norns-scripts | `norns-lua` pattern pack (5 entries) | Active | A/B validated: 87.5% violation reduction vs bare model |
| General | spatial-composition | `spatial-composition` technique pack (13 canonical + 2 derived moves) | Active | Calibration baselined at avg 0.797, human-gated promotion verified |

### Infrastructure (cross-domain, active)

| Component | Lines | Status | Notes |
|-----------|-------|--------|-------|
| Codemap generator (shell) | 778 | Active | Tested on aleph codebase (1244 files, ~12.5K tokens) |
| Codemap call graph extractor (Python) | 321 | Active | Tested on aleph codebase |
| Pre-validation hooks | 6 hooks + 2 wrappers | Active | 2 test suites, skill doc written |
| Context budget calculator | 240 | Active | 366-line test suite |
| Confidence scorer (TypeScript) | 482 | Active | Lives in Polly-Router — existing integration point |

### Scaffolds (active)

| Scaffold | Purpose |
|----------|--------|
| norns-script | Norns Lua script generation |
| design-engine | Design task scaffolding |
| nodejs-generic | Node.js project scaffolding |

### Stubs (declared in spec, no tooling built)

| Domain | Task type | Status |
|--------|-----------|--------|
| Coding | avr32-firmware | Stub |
| Coding | python-data | Stub (spec marks as beta) |
| General | summarization | Stub |
| General | email-drafting | Stub |

### Not yet created

- `capabilities.yaml` — the manifest file this spec defines. Does not exist yet.
- Polly-Router routing logic for Syntaxis signal — draft spec only, no implementation.
- `~/.openclaw/workspace/syntaxis/` directory — not yet created.

### Pending work

- 30 staged candidates in spatial-composition staging queue are unreviewed
- Syntaxis SPEC is still v2.0.0-draft — all prerequisite tools built but draft status not lifted

### Key integration insight

The confidence scorer (482 lines of TypeScript) already lives inside Polly-Router. This is an existing integration point — the router already has Syntaxis-aware code. The manifest + routing logic builds on this foundation rather than starting from scratch.

## 8. Loom integration (routing client)

Loom is a local-first creative writing engine that RAGs a 314-book Calibre library and generates daily fiction via cron jobs. It is currently self-contained: 1,063 files, 566 MB RAG database, Python + bash scripts, zero integration with Polly-Router or the agent network.

### Current problem
Loom hardcodes `qwen2.5-coder:32b` for all prose generation. A coder model is being used for creative writing — a known mismatch.

### Integration: Loom becomes a Polly-Router client

Loom does not add a new signal to the router. It becomes a *client* — its scripts call Polly-Router instead of hitting Ollama directly. Polly-Router sees a `creative-writing` task type, checks the manifest, and routes accordingly.

**Before:**
```
Loom cron → Loom script → localhost:4210 (qwen2.5-coder:32b)
```

**After:**
```
Loom cron → Loom script → Polly-Router → manifest lookup → local (Muse-Glimmer) or cloud (Kimi K2.7/K3)
```

### Manifest entry

```yaml
capabilities:
  - domain: general
    task_types:
      - id: creative-writing
        status: active
        local_model: muse-glimmer
```

Cloud fallback: Ollama Pro Kimi K2.7 (or K3 when available). Kimi is likely the better prose model, so the router may route creative writing to cloud by default until Muse-Glimmer is proven for long-form fiction.

### Loom's own RAG stays separate

Loom RAGs the Calibre library for prose generation context (character voices, style patterns, plot fragments). This is domain-specific generation RAG, not routing RAG. It stays inside Loom's pipeline and does not feed Polly-Router's routing decision. The two RAG systems serve different purposes:
- **Polly-Router RAG** — "is there knowledge context relevant to routing this request?"
- **Loom RAG** — "is there stylistic/narrative context relevant to generating this prose?"

### Implementation changes to Loom

Minimal — Loom's scripts change the inference endpoint from `localhost:4210` to the Polly-Router endpoint. Everything else (RAG retrieval, prompt assembly, post-processing) stays as-is. The model selection moves from Loom's hardcoded config to the manifest.

### Syntaxis capability for creative writing

Syntaxis could eventually build out a creative-writing pack (prose structure patterns, voice consistency rules, narrative arc grammar). Until then, the manifest declares `creative-writing` as `status: active` with Muse-Glimmer — the router routes based on the manifest entry, not on Syntaxis having a full pack. When a Syntaxis creative-writing pack is built, the manifest entry already exists; no router change needed.

## 9. Gaps and open questions

- **Task-type classification reliability** — keyword matching is a heuristic. How confident does classification need to be before routing to local? Consider a confidence threshold with cloud fallback on low confidence.
- **Audit cadence** — how often should the audit sweep run? Daily is noisy, weekly might miss stale entries. Recommend: weekly with on-demand trigger after major Syntaxis changes.
- **Multi-model local routing** — if multiple local models could handle a task (e.g., Qwen 32B and Qwen 72B both installed), should the manifest support a ranked list, or is one model per capability sufficient? Recommend: one model per capability for now; revisit if model selection becomes a bottleneck.
- **Observability** — what metrics should the router expose? Route decisions (local vs cloud), failure rates, degraded-mode triggers. Recommend: structured log to a file, surfaced in a weekly health check.

## 10. Implementation phases

### Phase 1: Foundation
- Create `~/.openclaw/workspace/syntaxis/` directory
- Write initial `capabilities.yaml` from survey results
- Implement manifest validation in the router

### Phase 2: Router integration
- Add Syntaxis signal lookup to the routing decision
- Implement degraded-mode tracking
- Add failure logging

### Phase 3: Loom client integration
- Update Loom scripts to call Polly-Router endpoint instead of localhost:4210
- Add `creative-writing` task type to manifest with Muse-Glimmer as local model
- Verify daily generation cron routes correctly (local when Muse-Glimmer available, cloud fallback otherwise)
- Confirm Loom's internal RAG pipeline is unaffected

### Phase 4: Audit and observability
- Build the audit sweep script
- Schedule weekly audit cron
- Add routing metrics to a health dashboard

### Phase 5: Capability expansion
- Each new Syntaxis capability domain adds its manifest entry at build time
- Router picks it up on next startup or file-change watch

## 11. Workboard card

Card created: `ccc7f6db-3d33-4368-b0f1-c96930c30372` — "Syntaxis × Polly-Router Integration"
Status: `todo` — DO NOT START until Brett reviews and approves this spec.

---

## Revision history
- 2026-08-12: Initial draft
- 2026-08-12: Added Loom integration (section 8), Phase 3 Loom client integration, creative-writing task type in manifest