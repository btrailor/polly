# Craft-Lesson Loop — Repair Note (2026-12-12)

> What was broken, what changed, and what still needs to happen.
> Companion to `.context/STATE.md`.

## The short version

The craft-lesson loop had produced **zero** new active lessons since
2026-07-26, and the daily log showed "no new candidates" every single day.
It was not slow, and it was not that Brett wasn't reviewing. The loop was
**structurally disconnected** in five places. Lessons could be approved,
promoted, and sit in the vault, and still never reach a generation prompt.

## The five defects

| # | Where | What was wrong | Effect |
|---|-------|----------------|--------|
| 1 | `daily.py` | Looked for `### ` lesson headings; approval scripts write `## DATE — Title` | Zero lessons applied. Every draft carried the placeholder. |
| 2 | `scene-dispatcher.py` | Cut the Active section at the first `\n## ` — which is the first *lesson* heading | Zero lessons in scene prompts. |
| 3 | `glean.py` | Filtered by book classification but never recorded filtered-out chunks as mined | Query offset could never advance; every query dead after one run. |
| 4 | fiction exemplars | Written to a pending file never synced to the vault, never promoted, never read | A dead end with one entry in five months. |
| 5 | `daily.py` | Only `lessons[0]` applied — the same first lesson every day | A 12-lesson library produced exactly one lesson, forever. |

Defect 3 is the one that made the loop *look* like a slow leak rather than a
broken wire. The "no new candidates" message was true — every candidate had
already been extracted — but the mechanism for finding *new* passages could
never advance past the classification filter.

## What changed

### New files

- **`scripts/craft_lessons_lib.py`** — one parser for every consumer.
  Parses by heading level; the Active section ends at a heading that is *not*
  a lesson heading, not at the first heading of any kind.
- **`scripts/test_craft_lessons.py`** — regression tests for all five
  defects. No network, no model calls.
- **`scripts/promote-draft.py`** — publishes drafts to `03-Scrolls/Loom/`.
- **`fiction-exemplars.md`** — 10 worked examples seeded from real fiction.

### Changed files

| File | Change |
|------|--------|
| `daily.py` | Uses the shared parser; applies a rotating selection of up to 3 lessons/day; cites all applied lessons in frontmatter. |
| `scene-dispatcher.py` | Renders every active lesson as a prompt block; injects fiction exemplars as a separate "WORKED EXAMPLES" section. |
| `glean.py` | Replaces the frozen offset with a growing ranked pool (40 → 250); records classification-filtered chunks as mined so the pool can advance. |
| `craft-lessons-vault-sync.py` | Handles fiction exemplars (pending → review file, active → active file). |
| `craft-lessons-promote.py` | Handles both lesson kinds through one shared function. |
| `gleaner-cron.sh` | Runs fiction mode daily and craft mode on alternate days. |
| `craft-lessons.md` | Curated to 12 active lessons; the Orwell "Opening Hook" lesson retired. |

## Why the Orwell lesson was retired

It was the only active lesson besides the Wood free-indirect one, and it was
actively harmful.

`audits/pipeline-repetition-diagnosis.md` — the Loom's own diagnosis of why
every scene opened the same way — names that exact line, in that exact role,
as one of **three converging signals** forcing every scene toward a sensory
opening:

1. The hard-coded generation constraint "Begin with a concrete sensory image"
2. The scene-construction pattern's first opening example ("The kitchen
   smelled of burned sugar")
3. The Orwell line, appearing in both the craft lessons and the
   narrative-voice pattern

Keeping it active meant the Loom was **feeding the pack's known failure mode
back into itself on every run**. It is now in `## Retired Lessons` with that
reason recorded.

The Wood lesson was kept: it is the only lesson here that names a
*mechanism* (the judgmental marker) rather than a principle, and the pack's
own dictum is that an example outweighs an instruction.

## What still needs a human

- **The pending backlog is not empty.** 38 craft candidates and 1 fiction
  exemplar remain unreviewed. The path now works end to end — edit the vault
  review file's Status line, and the cron promotes it — but the triage is
  Brett's.
- **The published vault folder is new.** `03-Scrolls/Loom/` was created
  today. Nothing has been published into it yet; the first promotion is
  waiting on a decision about which drafts deserve it.

## Verification status

**The Python changes have NOT been executed.** The session that wrote them
had no shell access, so:

```bash
cd ~/.openclaw/workspace/projects/the-loom
python3 scripts/test_craft_lessons.py
```

must be run first. Then a live pass:

```bash
python3 scripts/glean.py --mode fiction --dry-run   # should now reach NEW passages
python3 scripts/daily.py --dry-run                   # should show real lessons applied
python3 scripts/promote-draft.py --list              # should list unpublished drafts
```

If `test_craft_lessons.py` fails, the parser and the files disagree about
what a lesson looks like — fix that before trusting anything else.

## Reconciliation pass (same day, after the first build)

Reading the code back — rather than assuming the edits landed correctly —
surfaced four residual defects that would have kept the loop partly broken:

1. **The auto-revise path still passed the single lesson.** The duplicate
   check calls `generate_draft` a second time; that call site was never
   updated to the rotating block, so a revised draft would have reverted to
   one lesson.
2. **The frontmatter call site still passed the single lesson.** The
   `craft_lessons_applied` list in every draft would have cited one lesson
   even though three were applied.
3. **`yaml_list` would have emitted doubled bullets.** The block is built as
   `- Lesson A\n- Lesson B`; splitting on newlines and re-adding a `- `
   prefix would have produced `- "- Lesson A"`. A `lesson_lines()` helper now
   strips the prefix.
4. **The twelve promoted lessons were still marked `pending` in the
   backlog.** They would have appeared in Brett's review queue a second
   time. The promotion script now marks any already-active lesson in the
   backlog as `approved` — a self-healing reconcile rather than a one-off
   bulk edit of a file full of typographic apostrophes.

The fiction pending file's single entry was promoted to
`fiction-exemplars.md` during the repair and is now marked `approved` for
the same reason.

These were found by reading, not by running. That is the limit of what
this session could verify, and it is why the test harness exists.

