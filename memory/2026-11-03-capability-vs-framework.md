# 2026-11-03 — Is the Lexicographer a capability or a framework?

Brett: *"It feels like we are building design engine. I know the lexicographer
works in concrete way with building out other parts of my system… but if we are
just building the design engine without increasing capacity of lexicographer,
that is missing the mark."*

## The answer

**He's right to ask, and the answer is: the capability is real, but it has been
demonstrated exactly once.**

The method is 91% domain-general. But it was run end-to-end on one domain
(norns), and the framework grew around that one instance. `creative-prose` —
the second domain — was seeded and never onboarded.

> We have built a framework with one proven use, and a proven method that has
> been used once.

## The measurements

**Reusable vs project-specific:**
- `lexicon-development` SKILL.md: 9,184 bytes, **91% domain-general**
- Syntaxis repo: **11,779 lines** (runtime 1,317, conductor 1,995, SPEC 1,357)

**The 7-step procedure — 4 of 7 automated:**
| Step | Verdict |
|---|---|
| 1 Extraction | REUSABLE (script) |
| 2 Delivery architecture | bespoke |
| 3 Validation A/B | MOSTLY REUSABLE — 84% pack-agnostic |
| 4 Correction loop | REUSABLE (script) |
| 5 Fold-back | **bespoke** |
| 6 Codemap | REUSABLE (script) |
| 7 Ground truth | **bespoke** |

The 3 bespoke steps are exactly the ones that repeat every domain.

**Per-pack lifecycle:**
```
pack                   entries pattern  A/B valid log specialist  consumer
creative-prose               7       7   no        no         no        no
norns-lua                    5       5  YES        no norns-specialist       yes
spatial-composition         25       0   no        no         no        no
```

## The key technical finding

**The pack body is a contiguous PREFIX of the installed skill** — 100% prefix
match on all 5 norns entries. The pack is the *curated injection form*; the
installed skill is the *full standalone form* (723–1,594 chars longer).

| entry | installed | pack | delta |
|---|---|---|---|
| norns-script-lifecycle | 3,014 | 2,291 | −723 |
| norns-params | 2,289 | 2,289 | 0 |
| norns-engine-interface | 3,180 | 2,634 | −546 |
| norns-screen | 2,195 | 2,195 | 0 |
| norns-clock | 4,040 | 2,446 | −1,594 |

Two legitimate forms, **nothing syncing them**. Frontmatter also differs by a
rule: skill description = pack description + a "Load when…" clause.

**Therefore fold-back is scriptable** — it just was never scripted.

## The recommendation

**Onboard `creative-prose` end to end.** Cheapest possible proof of transfer:

1. **Write the fold-back script** (pack pattern JSON → installed SKILL.md).
   The transform is mechanical, and the script *is* the reusable capability.
2. **Generalize `run-ab-validation.js`** — move PROMPTS, system message, and
   report template into the pack. It's already 84% pack-agnostic; add a
   `validation` slot to the pack format.
3. **Run the A/B on creative-prose** — the experiment.
4. **Minimal specialist + validation log.**

Then: ground-truth harness, recorded delivery decision. Only then the
`syntaxis-pack` conductor domain — framework work, and it should come *after*
the capability is proven twice.

## On the design-engine framing

Direct answer: spatial-composition *is* effectively the design engine's
knowledge, and building it did build the design engine. Legitimate instance of
the method. The problem isn't that we built it — it's that **nothing in the
pipeline was reusable *because of* it.** The fold-back script, the A/B harness,
the ground-truth harness, and the delivery decision record are all things a
second domain would have forced into existence. They were hand-skipped for
norns and hand-skipped again for creative-prose.

**The mark being missed: the second instance — which is what proves the method —
was never paid for.**

Audit: `projects/syntaxis/reports/lexicographer-capability-audit-2026-11-03.md`

<!-- project: path:/Users/brettgershon/.openclaw/workspace/main -->
