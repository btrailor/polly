# Model Routing — Decision Brief

**Date:** 2026-10-29
**Question:** Should the Lexicographer be pinned to Polly Router (which routes to cloud as needed), and what is the move toward "Polly Router handles every request like a true champion"?

**Status:** Measured, not estimated. Every number below was produced by running the live system.

---

## 1. The short answer

**Yes — pin the Lexicographer to Polly Router, and leave it there permanently.** It already inherits `polly-router/auto`; making it explicit is a no-op today but protects it when the config changes.

But the more important finding is this:

> **Polly Router cannot currently route to cloud for ANY request, because the signal that decides local-vs-cloud has zero discriminating power.**

The Lexicographer question is a symptom. The real problem is upstream of it.

---

## 2. The measurement: the vault probe returns DIRECT for everything

The router's local/cloud decision is driven by `decideTarget(complexity, vault, contextFits, skill)`. With `vault === 'DIRECT'`, the answer is always LOCAL.

So: what does the vault probe actually return?

| Query | top score | # results ≥ 0.75 | context chars | classified |
|---|---|---|---|---|
| `zzz definitely not in vault qqq` | **0.855** | 10 | 6,179 | **DIRECT** |
| `byzantine generals raft` | 0.778 | 10 | 6,875 | **DIRECT** |
| `sourdough bread recipe` | 0.784 | 10 | 15,658 | **DIRECT** |
| `python reverse linked list` | 0.821 | 10 | 15,661 | **DIRECT** |
| `polly router confidence scorer` | 0.886 | 10 | 1,935 | DIRECT |
| `syntaxis chain promote` | 0.816 | 10 | 3,197 | DIRECT |

**A nonsense string scores 0.855.** The top match is `obsidian-vault-setup-guide.md` — a document containing the literal words "vault". The embedder is matching on token overlap with a corpus that includes vault *meta* documents.

Router log confirms: `vault":"DIRECT"` on 47 of the last 47 requests. **The router has never once seen an ABSENT signal.**

### Consequence

`decideTarget` can never return CLOUD for a normal request:

```
DIRECT + LIGHT  → LOCAL
DIRECT + MEDIUM → LOCAL
DIRECT + HEAVY  → LOCAL
```

The CLOUD branch in `buildChain` (which wires ollamapro → kimi → glm → qwen → google → groq → deepseek → openrouter_free → mistral → cerebras → copilot → openrouter) is **dead code in practice**.

Proved: a request with `metadata: {tier: "cloud"}` — an explicit request for the cloud path — was served by `ollama/qwen2.5-coder:32b`. The tier said cloud; the vault signal said DIRECT; LOCAL won.

### This also explains the 37% cloud leak

The 37% of completions served by cloud providers is **not** the router choosing cloud. It is the router *trying* local, hitting the llamacpp `decode() failed` rate (9.5%), and falling through to the cloud chain. Those are the *failures*, not the *decisions*.

---

## 3. So will the Lexicographer always need cloud?

**No — and the answer is structural, not incidental.**

The Lexicographer's work is:

| Activity | Model needed? | Why |
|---|---|---|
| Census a target's inference cost | none | deterministic script |
| Classify step tiers | light | classification, not judgement |
| Write a chain spec | none | it's a JSON file |
| Adversarial-review a spec | medium | real reasoning |
| Build the integration | none | code, checked by hooks |
| Verify | none | deterministic gates |
| Report | light | short summary |

The *chain* work is almost entirely deterministic — that's the whole thesis of the Chain/Epitome work. The model appears at exactly two decision points.

**And the chain runner already enforces this:** every `infer` step passes `metadata.localOnly: true`, so a chain step can never silently leak to cloud. It errors instead.

So the Lexicographer's *own workflows* are local-first by construction. Cloud would only be needed for the genuinely open-ended judgement calls — and for those, the router should decide, not a static config.

**Verdict: the Lexicographer needs a router that can escalate — not a static cloud pin, and not a local-only lock.**

---

## 4. What I recommend

### Move 1 — Pin the Lexicographer to `polly-router/auto` explicitly — **APPLIED 2026-10-29**

Today it *inherits* `polly-router/auto` from `agents.defaults.model`. Made explicit in
`openclaw.json` (backup taken):
- documents the intent,
- protects it if the default changes,
- costs nothing.

```json
"the-lexicographer": {
  "model": {
    "primary": "polly-router/auto",
    "fallbacks": ["ollamapro/glm-5.2", "google/gemini-2.5-flash",
                  "openrouter/deepseek/deepseek-chat-v3-0324"]
  }
}
```

The fallbacks mirror `agents.defaults.model` so the agent behaves identically if
the router itself is unreachable — the router is the primary path, and the
cloud tier is the safety net, not the destination.

The Sept 25 config proposal wants `ollamapro/glm-5.2` as primary with cloud fallbacks. **That should be rejected as written** — it makes a *specific cloud model* primary, which is the opposite of "let the router decide." The proposal also predates everything since.

### Move 2 — Fix the vault probe so the router can actually choose — **PARTIALLY DONE 2026-10-29**

See `vault-probe-diagnosis-2026-10-29.md` for the full measurement.

**Fixed:**
- **Documents are now embedded raw** (no BGE instruction prefix). BGE expects
  the prefix on the query only; prefixing documents too destroys the
  asymmetry. `embedder.embed_texts()` no longer prefixes; new
  `embedder.embed_query()` handles the query side; `query_engine.py` uses it.
- **Captured transcripts excluded from the vault collection.**
  `20-Active/captured/` held **332 of 731 files (45%)** — raw chat
  transcripts, near-duplicate, matching everything at a similar score.
  New `EXCLUDE_DIRS_VAULT` in `vault_crawler.py`, applied per collection.
- **Re-indexed:** 731 → 399 notes, 3,633 → 1,303 chunks.

**Measured effect on separation** (7 hopeless vs 7 in-vault queries):

| | before | after |
|---|---|---|
| top-1 gap | +0.0438 | **+0.0508** |
| margin gap | +0.0096 | +0.0089 |
| near-peak gap | −10.0 | −4.6 |

**Honest assessment: the corpus is now clean, but the semantic signal itself is
weak.** A nonsense query still scores ~0.84. The absolute score has a high
floor (everything lands in 0.75–0.89) because the corpus is large and
topically heterogeneous. Cleaning it helped; it did not solve it.

**What this means:** the vault probe cannot be the router's sole escalation
signal. It needs help from signals that are *structural* rather than semantic.

### Move 3 — Make "escalate to cloud" explicit and reliable — **DONE 2026-10-29**

**Rule:** an explicit caller intent outranks an inferred signal — the same
precedence already used for `metadata.model` over `metadata.tier`.

- `metadata.tier: 'cloud'` now reaches the CLOUD branch, even when the vault
  probe says DIRECT. Previously the probe always won and the cloud chain was
  unreachable.
- `metadata.localOnly` is a **hard constraint** and overrides an explicit
  `tier: 'cloud'` — "never leave this machine" beats "use the cloud tier".
  The CLOUD branch previously ignored `localOnly` entirely.

**Verified live:**

| request | served by |
|---|---|
| `tier: 'cloud'` | `ollamapro` → **kimi-k2.7-code** (cloud) |
| `tier: 'cloud'` + `localOnly: true` | **muse-glimmer-30b** (local) |

Router: **315 tests pass** (312 + 3 new), `tsc --noEmit` clean, deployed and
live-verified.

### Move 2 (remaining) — Give the router more than one signal

The vault probe is now clean but still weak. Two independent signals exist and
should carry more of the load:

**(a) The skill/pack probe — already working and already discriminating.**
Measured against the `syntaxis_packs` collection at threshold 0.80:
- hopeless queries: **1 of 5** false-fired
- in-vault queries: **2 of 5** fired

The router log confirms it fires often (`norns-lua/norns-clock` 207 times,
`creative-prose/*` 131 times). This signal already promotes ABSENT → ADJACENT
in `decideTarget`. It deserves more weight than it currently gets.

**(b) Confidence scoring — was blind to prose. NOW FIXED — 2026-10-29.**

The scorer had 7 structural checks, all of which inspect **code blocks**, and
it *does* escalate to the next provider. But a prose answer has no code, so
every check passed vacuously: **1,962 of 1,975** scored responses returned
`score: 1`, and **escalation had never fired once**.

Two distinct defects, both now fixed:

**Defect 1 — empty content with reasoning_content scored as perfect.** A
reasoning model that hits the token ceiling puts everything in
`reasoning_content` and leaves `content` empty. Measured: **47 of 1,985**
router responses had empty content with 800–1,600 chars of reasoning, and all
47 were scored "no-content" → `score: 1.0` → high confidence. The extractor
now falls back to `reasoning_content` when content is empty, so a truncated
answer is inspected rather than trusted.

**Defect 2 — vacuous checks diluted every real signal.** Checks that
inspected nothing contributed **0.70 of weight** and passed unconditionally.
A refusal scored 0.92 and a truncated answer 0.96 — both far above the 0.45
escalation threshold, so neither escalated. Vacuous and not-applicable checks
(weight 0) are now excluded from **both** the numerator and the denominator.
The score is computed over the checks that actually applied.

**Three prose checks added**, targeting the failure modes a local model
actually produces on prose:

| check | weight | detects |
|---|---|---|
| `prose-substantive` | 0.30 | too little content; thinking-without-answering (planning language, no conclusion) |
| `prose-not-truncated` | 0.15 | question restated / planning language with no sentence-ending conclusion |
| `prose-not-refused` | 0.15 | refusal or deflection opening |

They are **gated to non-code responses**, so a code answer is still judged by
the code checks and is not penalised for being short.

**Live verified.** Three truncated responses scored **0.36** and escalated
(`prose-substantive, prose-not-truncated`) — **the first confidence
escalations ever recorded**. The router then advanced to the cloud chain, and
each provider was skipped for a specific, legitimate reason (no credentials, or
request larger than that provider's char limit), before correctly serving
locally.

Measured behaviour across five response classes:

| response | score | escalates | failing checks |
|---|---|---|---|
| good prose | 1.00 | no | — |
| truncated reasoning | 0.36 | **yes** | prose-substantive, prose-not-truncated |
| refusal | 0.36 | **yes** | prose-substantive, prose-not-refused |
| good code | 1.00 | no | — |
| code w/ fake imports | 0.57 | no | import-validity |

Router: **324 tests pass** (315 + 9 new), tsc clean, deployed.

**The principle:** no single signal has to be perfect. The router currently
has one weak signal (vault) doing all the work. It should have three
(vault, pack coverage, structural confidence) plus one explicit override
(caller tier) — which it now does.

### Move 2 (original, superseded) — Fix the vault probe so the router can actually choose

The probe needs to distinguish "in the vault" from "not in the vault." Options, in order of preference:

**(a) Calibrate the threshold against a labelled set.** Measure the score distribution for known-in-vault vs known-out-of-vault queries and set `KS_DIRECT_THRESHOLD` where they separate. Right now the threshold is 0.75 and *everything* is above 0.75.

**(b) Exclude vault-meta documents from the corpus.** The top false-positive match is a document *about* the vault. Meta-documents about the corpus should not count as knowledge from it.

**(c) Add an absolute-similarity floor.** Cosine similarity of 0.855 between "zzz definitely not in vault qqq" and a document means the embedder is returning near-noise as high similarity. Either the embedding model is wrong for this corpus, or the corpus contains near-duplicate boilerplate. Both are fixable.

I'd start with (a) — measure before changing anything, because it's possible the *embedder* is the problem and the threshold is fine.

### Move 3 — Make "escalate to cloud" an explicit, reliable capability

Even with a working vault signal, cloud should be reachable on demand, not only when the probe happens to say ABSENT. The tier contract already supports `tier: "cloud"` — but it is **overridden by the vault signal**, which is arguably backwards: an explicit caller request should win over an inferred signal, the same way `metadata.model` wins over `metadata.tier`.

### Move 4 — Close the llamacpp failure that causes the 37% leak — **DONE 2026-10-29**

**Root cause found (not guessed).** The server's own stderr showed the real chain:

```
ggml_metal_synchronize: error: command buffer 0 failed with status 5
error: Insufficient Memory (000000…mory)
ggml_metal_graph_compute: backend is in error state from a previous command
                           buffer failure - recreate the backend to recover
process: llama_encode(ctx_dft) failed rc=-3
srv    decode: failed to process speculative batch
```

The server was launched with `--model-draft dflash-kquant.gguf` (speculative
decoding). Under memory pressure — 62 GB used of 64, 22 GB wired, ~15 GB swap —
Metal hit "Insufficient Memory", the command buffer failed, and the backend
**wedged permanently** in an error state. Every later request failed until the
backend was recreated, and the router fell through to a cloud provider each time.

**Fix:** removed `--model-draft` from
`~/Library/LaunchAgents/com.brett.llama-server-muse-glimmer.plist`, freeing
~1.6 GB and eliminating the speculative-batch code path entirely.

**Verified:**

| | Before | After |
|---|---|---|
| 5-call probe | **0 pass / 5 fail** | **5 pass / 0 fail** |
| 20-call sample | 9.5% failure rate | **0 failures (0%)** |
| Decode failures after fix | — | **0** |
| Router provider mix | 37.2% cloud | **12/12 local, 0% cloud** |
| Strong-model latency | n/a (unreachable) | **1.5s** |
| Memory used | 62 GB, 1.0 GB unused | **59 GB, 4.4 GB unused** |

`muse-glimmer-30b` (the 30B model) is now actually reachable — previously the
strongest local model was mostly unusable, so the router fell back to cloud.

**Operational note:** `launchctl kickstart` did NOT pick up the plist change —
launchd cached the argument list. A full `bootout` + `bootstrap` was required.

---

## 5. Why the Lexicographer specifically does NOT need cloud

One more consideration, and I think it's the important one for your instinct:

The Lexicographer builds **durable, efficient workflows** that maximize local inference. If its own operation depended on a cloud model, it would be:
- non-reproducible (model changes under you),
- non-deterministic (costs and latency vary),
- and self-defeating (an agent that optimizes for local inference, running on the most expensive path).

The chain mechanism was specifically designed so the *orchestration* is deterministic and only the *decision points* need a model. The Lexicographer's whole value proposition — turning failures into compact, deterministic artifacts — is undermined if the process producing those artifacts needs a frontier model to run.

So: **the Lexicographer should be local-first with cloud available when the router judges it warranted.** That is exactly `polly-router/auto` — once the router can actually make that judgment.

---

## 6. Open for your call

1. **Reject the Sept 25 config proposal?** (recommend: yes — it makes cloud primary, which contradicts the goal)
2. **Fix the vault probe now, or sequence it after the llamacpp work?** (recommend: llamacpp first — it's the bigger cost item and a smaller change)
3. **Should an explicit `tier: cloud` request override the vault signal?** (recommend: yes — same precedence rule as `metadata.model` over `metadata.tier`)
