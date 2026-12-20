# Superseded PR drafts (2026-04-01)

The contents of GitHub PRs #1 and #2 on `btrailor/polly`. Both were opened
2026-04-01 by Copilot against the `development` branch, and both were closed on
2026-12-20 as superseded.

| PR | Branch | Contents |
|---|---|---|
| #1 | `copilot/integrate-new-specs-into-polly` | `GESTURE_LAYER.md`, `AGENT_BUILDER.md`, `WARD.md` (root-level spec docs) + edits to 7 other docs (under `_doc-edits/`) |
| #2 | `copilot/integrate-new-specs-into-polly-again` | the same three specs, rewritten (+1207/-995 vs PR #1), **plus** `polly-ios/app/(main)/gestures.tsx` |

**They are superseded.** The same specs were integrated properly into the
`openspec/` tree on `development` by commits `3fd4be2` and `cb0c63d`, which are
in the parent commit of this branch — see `../openspec/`. The spec document
`openspec/GESTURE_LAYER.md` there states: *"All spec actions incorporated into
openspec."*

These drafts are kept for two reasons:

1. They are the **root-level** form of the specs, so they show the original
   narrative that the openspec task-lists were derived from.
2. `polly-ios/app/(main)/gestures.tsx` (PR #2 only, 236 lines) is the **only**
   occurrence of that file anywhere in the repository. The Polly iOS app is no
   longer a product, so it is of historical interest only.

Recovered from `refs/pull/1/head` and `refs/pull/2/head`, which survive on the
remote even after the PR branches are deleted.
