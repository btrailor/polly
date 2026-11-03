# Vault Probe Diagnosis — why the router can't choose cloud

**Date:** 2026-10-29
**Status:** Measured. Every number produced by running the live system.

---

## 1. The symptom

`decideTarget(complexity, vault, contextFits, skill)` returns LOCAL whenever
`vault === 'DIRECT'`. The vault probe returns DIRECT for **every** request.

Router log: `vault":"DIRECT"` on **47 of the last 47** requests. The router has
never once observed ABSENT. The CLOUD branch in `buildChain` is therefore
dead code in practice.

---

## 2. What I ruled out

| Hypothesis | Verdict |
|---|---|
| Score is a distance, not a similarity | **Ruled out.** `faiss.METRIC_INNER_PRODUCT` with `normalize_embeddings=True` → cosine similarity. Higher = more similar. |
| Query prefix mismatch vs document prefix | **Ruled out.** Both sides use `Represent this sentence: ` (BGE instruction prefix). |
| Threshold is simply too low | **Partly true, but not the whole story.** See §3. |
| Embedding model is broken | **Unlikely.** `bge-large-en`, 1024-dim, normal embeddings. |

---

## 3. What the measurement actually shows

Top-1 similarity, 7 hopeless vs 7 in-vault queries:

| | mean top-1 | mean margin (peak − bulk) | mean # within 0.02 of peak |
|---|---|---|---|
| **Hopeless** | 0.7903 | **+0.0130** | **17.6** |
| **In-vault** | 0.8341 | **+0.0227** | **7.6** |

Examples:

```
HOPELESS
  0.8324  zzz qqq xyzzy nonsense gibberish string      margin +0.0098  nearPeak 20
  0.7527  how do I bake sourdough bread with high hydration  margin +0.0076  nearPeak 20
  0.8014  translate good morning into french             margin +0.0503  nearPeak 3

IN-VAULT
  0.8244  syntaxis conductor domain manifest action gates  margin +0.0247  nearPeak 1
  0.8855  polly router confidence scorer escalation       margin +0.0393  nearPeak 2
  0.8513  norns lua script params engine clock transport  margin +0.0317  nearPeak 1
```

### The actual mechanism

Two things are wrong, and they compound:

**(a) The absolute score has a high floor.** Everything lands in 0.75–0.89.
The `KS_DIRECT_THRESHOLD = 0.75` sits *below the floor*, so every query
qualifies as DIRECT. The corpus is large and topically heterogeneous; with
inner-product search the nearest neighbours of any query land in a narrow band.

**(b) The corpus is polluted with near-duplicate boilerplate.** For the query
`syntaxis` with top_k=100:

- **85 of 100** results came from `20-Active/` — a working directory of
  captured conversation transcripts
- only **64 distinct source documents** among 100 results
- one of those matched documents was
  `nal-context-conversation-data-data-not-i-6.md` — a captured transcript
  containing raw SSE output

A directory of captured chat transcripts is not domain knowledge, and it
contains thousands of near-duplicate, low-information chunks. Those chunks
match *everything* at a similar score, which flattens the score distribution
and destroys the peak.

---

## 4. The fix

### Step 1 — Stop embedding the instruction prefix into documents

BGE models are trained so that the **query** carries the instruction prefix
and the **document** does not. The current `embed_texts()` prefixes both.
Measured side by side on a 6-document toy index:

```
=== docs PREFIXED (current) ===        === docs RAW (bge-correct) ===
IN-VAULT      best=0.9704 margin=+0.2239    IN-VAULT      best=0.9279 margin=+0.1798
hopeless      best=0.7453 margin=+0.0089    hopeless      best=0.7599 margin=+0.0021
```

Raw-document embedding lowers the absolute score ceiling and **sharpens the
hopeless case** (margin +0.0089 → +0.0021) while keeping the in-vault case
clearly above it. Absolute scores drop ~0.04, so the threshold must be
recalibrated in the same change.

### Step 2 — Exclude captured-transcript noise from the vault collection

`20-Active/captured/` should not be in the retrieval corpus for the `vault`
collection. Those are working transcripts, not knowledge. Excluding them:
- restores the peak (fewer near-duplicates competing),
- removes the "vault-meta document" false positives
  (`obsidian-vault-setup-guide.md` matching "not in vault"),
- makes the score distribution meaningful.

### Step 3 — Recalibrate the thresholds against a labelled set

Build a small labelled set — ~20 queries with a known in-vault answer and
~20 known-out-of-vault — and set `KS_DIRECT_THRESHOLD` /
`KS_ADJACENT_THRESHOLD` where they actually separate. Also require a
**margin** condition, not just a top-1 threshold:

> DIRECT requires: top-1 ≥ threshold **AND** margin ≥ margin_threshold
> **AND** ≤ N results within 0.02 of the peak

The margin condition is what distinguishes "this document is THE answer"
from "these 20 near-duplicates all scored 0.83."

### Step 4 — Do not rely on the vault probe alone

Even with a fixed probe, a semantic similarity signal will always be
imperfect. The router should also escalate on **structural** grounds, which
it can do without any vault knowledge.

**This already exists and works** — the confidence scorer
(`src/confidenceScorer.ts`, 7 checks, wired into the dispatch path) escalates
to the next provider when a response is structurally weak.

But it has a gap: it scores **code blocks** (imports, types, API calls,
structure, hallucinated symbols, hooks, conductor gates). For **prose**, it
has nothing to inspect, so it returns a high score by default. Measured:
1,962 of 1,975 scored responses returned `score: 1` — and **escalation has
never fired once**.

---

## 5. Sequencing

| Step | Change | Risk | Effect |
|---|---|---|---|
| 1 | Raw document embedding | requires re-index | sharpens separation |
| 2 | Exclude captured transcripts from `vault` collection | requires re-index | restores peak, removes false positives |
| 3 | Recalibrate thresholds + add margin condition | low | makes DIRECT/ADJACENT/ABSENT meaningful |
| 4 | Extend confidence scoring to prose | medium | lets structural signal escalate non-code answers |

Steps 1–2 require a **re-index** of the vault collection. That is the
expensive part and it must not run while the router is serving traffic
against a half-updated index.

---

## 6. The honest caveat

A semantic probe is a *heuristic*. Even after steps 1–4, "is this answer in
the vault?" will sometimes be wrong. The goal is not perfection — it is that
the router has **more than one independent signal** for escalation:

1. **Vault probe** — "do I have the knowledge?" (needs fixing)
2. **Confidence scoring** — "is this answer structurally sound?" (works for
   code, blind to prose)
3. **Context fit** — "does it even fit in a local model?" (already works)
4. **Explicit caller intent** — `metadata.tier: 'cloud'` (implemented, but
   currently overridden by the vault signal — see the routing brief)

With three or four independent signals, no single one has to be perfect.
Today the router effectively has only one, and that one is broken.
