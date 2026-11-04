# 2026-11-04 — continuing the prose-pack work

## Two lanes dispatched

**Lane A — coverage (the-lexicographer, kimi-k2.7-code).** Raise the
creative-prose pack's mechanical rule coverage from 12 of 38 (31.6%).
The brief carries the method that worked: produce real output, read it,
write the check against what actually broke. Six proxy candidates
written by guessing all fired on nothing, so the brief forbids guessing
and requires measuring true positives AND false positives per check
against the 36-block real corpus.

**Lane B — source-text assertions (code-architect, kimi-k2.7-code).**
Audit the Syntaxis test suites for tests that assert on source text
instead of behaviour. The motivating instance: the A/B verdict test
passed while the report contradicted its own headline, because it
asserted the source CONTAINED a string rather than that the decision was
right. The brief requires proving each replacement by breaking the
implementation and showing old-passes/new-fails.

## Model choice — why not the local 32B

Probed `qwen2.5-coder:32b` directly against the OpenAI-compatible API
with a tool schema: it returns NO tool_calls, i.e. the silent failure
the `tool-using-subagent-delegation` skill warns about. Probed the
ollamapro models the same way — nemotron-3-super, minimax-m3.1-flash,
kimi-k2.7-code — all three return real tool_calls. Pinned
`ollamapro/kimi-k2.7-code` on both lanes.

Note the ollamapro key is in the environment as `OLLAMA_PRO_API_KEY`;
a raw curl to https://ollama.com/v1 without it returns Unauthorized.

## Write path

Both lanes target `/Users/brettgershon/.openclaw/workspace/projects/syntaxis`,
which is NOT either agent's own workspace. Per the skill, `apply_patch`
and `write` are sandboxed to the child's workspace and would fail
"Path escapes sandbox root" while the child reported success. `exec` is
not restricted, so both briefs instruct `exec`-only writes.

Also: the repo root is `workspace/projects`, not `workspace/projects/syntaxis`.
There is no nested .git in syntaxis. A branch named main.

## Pack-vs-pack comparison — feasible, and now scoped

The audit's §7 flagged that "the bare arm is not a control for everything.
It never sees the rules, so it measures only what a model does unprompted.
A stricter comparison would be pack-vs-pack: the pre-fix pack against the
post-fix pack."

Feasibility measured 2026-11-04 with `scripts/pack_vs_pack_feasibility.js`
(CPU only, no GPU):

| version | injected chars | meaning |
|---|---|---|
| 868a55d | 39834 | baseline, pack onboarded |
| 44cdb89 | 40582 | after the adverb regression fix |
| fef4015 | 41425 | after the guidance fix |
| HEAD   | 41425 | current |

The three historical packs load through the same `SyntaxisRuntime.inject()`,
and the runner needs no `rules.json` — neither `run-ab-validation.js` nor
`runtime/js/syntaxis-runtime.js` references it. So a pack-vs-pack arm is
just a pack directory.

**The design point:** the ARM that differs is the pack's injected text. The
prompts and the checks must be IDENTICAL across arms, so the current
`validation.json` is copied into each historical pack dir. Same question
asked, same ruler used to score both arms.

**The caveat that decides the experiment:** a historical pack may state
rules the current one does not, or word them differently, so a check
written against the current wording can miss a historical violation. That
biases toward "no difference" — which is the safe direction for a claim of
improvement, but must be stated.

Cost: ~47 minutes per comparison on the same local GPU the A/B already uses.
