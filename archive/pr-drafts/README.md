# Superseded PR drafts (2026-04-01)

These are the contents of GitHub PRs #1 and #2 on `btrailor/polly`, both opened
2026-04-01 by Copilot against the `development` branch and both closed on
2026-12-20 as superseded.

| PR | Branch | Contents |
|---|---|---|
| #1 | `copilot/integrate-new-specs-into-polly` | `GESTURE_LAYER.md`, `AGENT_BUILDER.md`, `WARD.md` (root-level spec docs) + 7 doc edits |
| #2 | `copilot/integrate-new-specs-into-polly-again` | the same three specs, rewritten (+1207/-995 vs PR #1), **plus** `polly-ios/app/(main)/gestures.tsx` |

**They are superseded.** The same specs were integrated properly into the
`openspec/` tree on `development` by commits `3fd4be2` and `cb0c63d` — see
`../openspec/` on the parent commit. `development:openspec/GESTURE_LAYER.md`
states: *"All spec actions incorporated into openspec."*

These drafts are kept only because they are the **root-level** form of the specs
and, in PR #2, contain the one React Native file — `gestures.tsx` — which has no
equivalent anywhere else. The Polly iOS app is no longer a product, so
`gestures.tsx` is of historical interest only.
