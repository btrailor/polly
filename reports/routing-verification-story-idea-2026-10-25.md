# Routing Verification — story-idea vs loom conductor domains

**Date:** 2026-10-25
**Author:** The Ward (main)
**Spec:** `~/.openclaw/workspace/projects/syntaxis/specs/story-idea-pipeline.md` §2

## Why this matters

Polly-Router's conductor probe scans every domain manifest under
`config.conductor.domainsDir` and picks the single best-scoring match. The config
already points at the Syntaxis domains directory, so the new `story-idea` domain is
auto-discovered with **zero router code change**. That also means it could, in
principle, out-score `loom` for scene-generation queries and silently break the
existing scene workflow.

## Method

Executed the router's **actual compiled probe** (`dist/conductorProbe.js`) against the
**real** domain manifests — not a hand-derived reimplementation of the scoring
arithmetic. The `dist/` build is gitignored, so running it does not dirty the repo.

```js
import { probeConductor } from '/Users/brettgershon/.openclaw/workspace/polly-router/dist/conductorProbe.js';

const cfg = {
  port: 4200,
  ollama: { baseUrl: 'http://127.0.0.1:11434', models: [] },
  providers: {},
  conductor: {
    domainsDir: '/Users/brettgershon/.openclaw/workspace/projects/syntaxis/conductor/domains',
    timeoutMs: 2000,
    minScore: 0.25,
  },
};

for (const q of queries) {
  const sig = await probeConductor([{ role: 'user', content: q }], cfg);
  console.log(sig.matched, sig.domainId, sig.matchedActionId, sig.score);
}
```

## Results

| Query | Matched | Action | Score | Verdict |
|---|---|---|---|---|
| `a story idea about a lighthouse keeper who learns the sea is listening` | `story-idea` | `capture_idea` | 0.6543 | ✅ correct domain, correct action |
| `generate scene 3 of quarry` | `loom` | `generate_scene` | 0.7333 | ✅ `loom` retained |
| `write scene 5 of the quarry project` | `loom` | `generate_scene` | 0.6000 | ✅ `loom` retained |
| `review story state of quarry` | `loom` | `review_state` | 0.9000 | ✅ `loom` retained |
| `what is the weather tomorrow` | *(none)* | — | 0.0500 | ✅ below `minScore` 0.25, no domain matched |

## Conclusion

**No cross-stealing in either direction.**

- The story-idea query resolves to `story-idea` with the right action (`capture_idea`),
  and the trigger `"story idea"` (literal two-word phrase from Brett's own wording)
  supplies the boost.
- All three scene/story-state queries still resolve to `loom`. The `story-idea`
  manifest does not out-score it, and its `"world bible"` trigger does not fire on
  scene phrasing.
- The relevance gate holds: an unrelated query matches nothing.

`contextChars` for the story-idea context block: 5267 (well within the ~4KB *state
map* budget concern, which applies to the state map, not the action menu — the action
menu is 7 items and adds ~5.3KB of context, consistent with the existing `loom` pack's
5762).

## Related

- `code-architect` lane is writing a permanent regression test at
  `~/.openclaw/workspace/polly-router/tests/conductorProbe.test.ts` (the repo's first
  test for the probe), with fixture-based unit tests plus an integration test against
  the real domains dir.
- This file is the ad-hoc evidence log; the permanent test is the regression guard.
