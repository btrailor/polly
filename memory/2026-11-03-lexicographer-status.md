# 2026-11-03 — The Lexicographer status assessment

Brett asked: "Where are we in terms of building out the lexicographer à la the
original intention of the session? What still can be done?"

## The headline finding

**`spatial-composition.inject()` returns 0 characters.**

```
spatial-composition    inject() -> 0 chars        (25 entries, 0 pattern, 0 with body)
norns-lua              inject() -> 11868 chars    (5 entries, 5 pattern, 5 with body)
creative-prose          inject() -> 39834 chars    (7 entries, 7 pattern, 7 with body)
```

This is not a bug — it is what the pack *is*. Per SPEC §3.1, `technique` entries
are "deterministic functions/recipes that transform an input plan into output
structures. **No AI inference at consumption time.**" The flagship pack is a
**geometry library, not model-facing knowledge.**

The technique entries carry a one-line label from the JS module — e.g.
`asymmetric-balance`: *"Off-center mass with counterweight; visual weight is
intentionally unequal."* That names the move; it never tells a model when to use
it, what it costs, or what to avoid.

And the 13 technique IDs (`003`, `011`, `035`, …) resolve to **no registry
anywhere** — verified by resolving each against every pack manifest. They are
inherited and copied, and point at nothing.

## What this reframes

The Lexicographer's DOMAIN.md says its job is "agent augmentation through small,
validated packs of domain knowledge" and that success means "every entry must
beat the bare model in A/B, pass through the specialist agent path, and survive
ground-truth interaction."

**The flagship pack has never been consumed by a model in the way its own
method requires.** It has been scored, reviewed by eye, and promoted — but
nothing has measured whether it makes a model better at composing space.

And the mutation engine can't fix this: it blends technique entries to produce
more technique entries. A blend of two techniques is still a technique. **The
engine can grow the pack indefinitely without ever producing model-facing
knowledge.**

So the last two days' work — the 10 promotions, the density gate, the queue
rebuild — was *necessary infrastructure work*, not movement on the north star.
It was real and correct, but it improved a geometry library.

## The scorecard

| Capability | State |
|---|---|
| Framework (7 tools, SPEC §1–§11) | Built, all live-tested |
| Packs | 3 — spatial-composition (25), norns-lua (5), creative-prose (7) |
| Mutation + human-gated promotion | Built, working end to end |
| Cross-tool integration (§11) | Complete |
| **A/B validation of the flagship pack** | **NOT DONE** — the runner defaults to norns-lua |
| **Specialist agent path** | Only norns-specialist exists |
| **Ground-truth interaction** | **NOT DONE** — norns hardware test still pending |
| Correction loop at scale | Proven on one specialist (17 violations, 0 FP) |
| Open-source publication | Not started — no LICENSE, no repo, no registry |

**Everything that made the Lexicographer valuable was demonstrated on the pack
with 5 entries, not the pack with 25.** `norns-lua` is the proof the method
works: 5 pattern entries, A/B validated (87.5% violation reduction), specialist
path, correction loop, exported as 5 flat skills.

## Fixed today: the knowledge-skill mirror

`~/.openclaw/skills/knowledge/syntaxis_packs_src/` was stale in **two** ways:

1. Missing the 10 entries promoted 2026-11-02.
2. **Diverged content** in two creative-prose entries — `narrative-voice.md` still
   carried the Orwell example while the canonical pack carried the Kafka one.

Both the canonical packs and the mirror were first committed on 2026-11-02, so the
mirror was seeded from a pre-edit copy of the pack.

**Root cause:** `start_knowledge_skill.sh` built the collection only
`if [[ ! -f syntaxis_packs.db ]]` — built once, never refreshed. The indexer
itself was always correct (it unlinks all `.md` first, then regenerates from
canonical).

**Fixed:** now rebuilds when any canonical pack file is newer than the index
(verified both directions). Rebuilt: 37 entries / 128 chunks, all 12 pattern
entries verified byte-equivalent to canonical.

## The recommendation, ranked by leverage

1. **Give spatial-composition a model-facing surface** — write 5–8 `pattern`
   entries over the 13 techniques (when-to-use, cost, do-not), then A/B them with
   `run-ab-validation.js --pack`, which already exists and has never been pointed
   here. Exactly the path that worked for norns-lua.
2. **Back or drop the technique IDs** — build the registry they imply, or stop
   emitting them.
3. **A specialist for the second domain** — the correction loop is unexercised
   outside norns.
4. **Publish** — SPEC §12 names a coherent MIT-licensed toolkit; there is no
   LICENSE file, README, or repo.

## Lessons worth keeping

- **Scan the mirror too.** The canonical pack was right; the *derived* copy was
  stale in content, not just in count. A mirror can drift in ways a "did it
  rebuild?" check won't catch.
- **A growth engine can be perfectly healthy and optimizing the wrong thing.**
  The mutation engine was doing its job; the job just wasn't the mission.
- **"The pipeline works" is not "the pack works."** Worth separating explicitly
  whenever a system has a growth loop and a purpose.

<!-- project: path:/Users/brettgershon/.openclaw/workspace/main -->
