# The Loom — Creative Output Diagnosis

**Date**: 2026-10-03
**Author**: The Lexicographer
**Scope**: Assessment of the writing-technique pipeline and creative output quality

---

## 1. Architecture Overview

The Loom has two creative generation pipelines:

| Pipeline | Script | Runs | Pack injection | Variation | Quality gate |
|---|---|---|---|---|---|
| **Daily draft** | `daily.py` | Daily (cron) | ❌ None | ❌ None | Word count only |
| **Scene generation** | `scene-dispatcher.py` | On demand | ✅ 7 patterns | ✅ Opening/structure/closing rotation, anti-repetition, banned images | Structural gates (frontmatter, word count, file exists) |

The scene-dispatcher is the sophisticated pipeline. The daily pipeline is the one that actually runs. The daily pipeline is where the quality problem lives.

## 2. The Daily Pipeline Problem

### 2.1 No pack injection

`daily.py` does not load the creative-prose pack. The generation prompt receives a single "craft lesson" line, which has been the placeholder `"No formal craft lesson recorded yet; write with concrete imagery, varied sentence rhythm, and emotional restraint."` since July 2026.

The 7 pattern entries — narrative voice, scene construction, dialogue craft, pacing and tension, thematic resonance, character interiority, prose style — are invisible to the only pipeline that runs.

**Evidence**: `daily.py` has no import or reference to `syntaxis/packs/creative-prose/`. The `PROSE_PACK_DIR` constant exists only in `scene-dispatcher.py`.

### 2.2 No structural variation

`scene-dispatcher.py` has:
- 6 opening techniques (rotated by scene number modulo)
- 6 structural templates (rotated by scene number modulo)
- 6 closing techniques (rotated by scene number modulo)
- 23 banned sensory images (accumulated from prior scenes)
- Anti-repetition duplication checking against prior scenes

`daily.py` has none of this. The prompt says "the form is yours to choose: poem, microfiction, fable fragment, concept collage, song lyric, short myth" — but nothing constrains the model to actually vary. Muse Glimmer defaults to the same form every time: quiet meditative present-tense lyric essay.

**Evidence**: Four drafts read (2026-09-20, 2026-09-21, 2026-10-01, 2026-10-03). All ~500 words. All quiet. All meditative. All present-tense or close first person. Same imagery rotation: water, light, silence, kitchen, walking, birds, leaves. Same closing pattern: a quiet question about time folding. No dialogue in any of them. No conflict. No character other than the solitary observer.

### 2.3 Theme extraction collapses to fallback

Three of four drafts sampled have the identical `source_theme: "silence and attention / the ordinary as sacred / what the day leaves behind"`. This is the hardcoded fallback when memory is empty or system-noise-dominated.

The theme abstraction step (`abstract_themes()`) works — it calls the LLM to transform raw themes into poetic phrases. But the input is stale: memory files are either empty or dominated by system noise (learning sweeps, cron outputs, workboard cards). The `has_personal_signal()` heuristic correctly filters this out, but then the fallback fires.

**Root cause**: The Loom's memory intake is system-generated, not human-generated. The daily pipeline was designed to find poetic essence in a person's daily notes, but the notes are mostly machine logs.

### 2.4 No quality gate

Daily drafts are generated, saved, sent to Telegram. Nobody evaluates whether they're good. The conductor has structural gates (word count, frontmatter) but nothing qualitative. No craft assessment, no comparison against prior drafts for repetition, no check for narrative elements.

The `scene-dispatcher.py` has `dup_check.py` for anti-repetition. `daily.py` has no such check. Drafts can repeat the same images, phrases, and structures indefinitely.

### 2.5 Corpus grounding is thin

`daily.py` queries Incisive with the (abstracted) themes and takes the top 3 passages by score. But the themes are often the same fallback, so the same corpus passages are retrieved. The drafts sampled all cite the same three sources: Meditations on the Tarot, The Myth of Religious Violence, Yurugu.

## 3. The Gleaner Problem

### 3.1 Extracts from craft manuals, not fiction

The 56 technique queries are all craft-instruction categories: "show don't tell concrete sensory imagery", "dialogue subtext and unspoken tension", etc. The extraction prompt asks: "If this passage clearly illustrates a specific storytelling or craft technique, extract a lesson."

Fiction passages demonstrate technique rather than explain it. A passage from a novel doesn't say "this is an example of free indirect discourse" — it just does it. The gleaner's prompt biases toward instructional non-fiction: writing manuals, craft essays, thesauruses.

**Evidence**: Of 49 pending candidates, the most common sources are Writing Fiction (Gotham Writers' Workshop), DIY MFA, The Conflict Thesaurus, Rural Setting Thesaurus, Creating Characters (Writer's Digest). Almost no fiction. The lessons extracted are generic restatements: "Show, don't tell through sensory imagery" — the pack already says this better.

### 3.2 Lessons are redundant with the pack

The creative-prose pack's 7 entries are hand-authored, specific, and grounded in real examples. The gleaner's 49 pending candidates are mostly weaker versions of the same principles. Promoting them to `craft-lessons.md` would add noise without adding craft knowledge.

### 3.3 The promotion pipeline is stalled

49 candidates have accumulated since July. Zero have been approved since the initial 2. The `approve-craft-lessons.py` script exists but Brett hasn't been prompted to review. The cron job runs `glean.py` daily, producing candidates that pile up without triage.

## 4. The Scene Pipeline (Dormant)

`scene-dispatcher.py` is the better pipeline by far:
- Loads 4-7 creative-prose patterns per scene (selected by scene content)
- Queries corpus with scene-specific terms (arc beat + setting + thematic throughline)
- Loads world bible context (relevant entries matched to scene attributes)
- Rotates opening/closing/structure techniques
- Checks for duplication against prior scenes
- Auto-revises if duplication detected
- Writes structured frontmatter with generation metadata

But `stories/` is empty. No story projects exist. The one live test (2026-09-14) wrote a scene to the vault SMB mount, which is not currently accessible.

The conductor + Loom domain manifest works: it cycles through review_state → generate_scene → validate_arc with deterministic gates. But with no story projects, it has nothing to conduct.

## 5. What the Drafts Are Missing

Comparing the four daily drafts against the craft patterns in the pack:

| Craft element | Pack says | Drafts do |
|---|---|---|
| Want/obstacle/change | Every scene needs all three | None present |
| Dialogue | Subtext, interruption, overlap | Zero dialogue in any draft |
| Conflict | The scene's tension comes from obstacle | No conflict in any draft |
| Turn | Reversal, revelation, recognition, refusal | No turn in any draft |
| Character | POV character with specific desire | Generic solitary observer |
| Distance variation | Far/mid/close zoom | Stays at one zoom level throughout |
| Sentence rhythm | Long/medium/short variation | Uniform medium-length sentences |
| Opening variety | 6 opening techniques | Same quiet observational opening |
| Closing variety | 6 closing techniques | Same quiet question/reflection closing |

The drafts are not fiction. They are lyrical essays or prose poems — the form the model defaults to when nothing constrains it. The pack knows how to fix this; the pipeline just doesn't invoke the pack.

## 6. Immediate Fixes

### 6.1 Wire the creative-prose pack into daily.py

Load 2-3 pack patterns per daily draft, rotated by day. The pack is already there; the loading function exists in scene-dispatcher.py. Port it.

### 6.2 Add form and technique rotation to daily.py

Borrow scene-dispatcher's rotation system:
- 6-8 form templates (microfiction, dialogue scene, fable fragment, prose poem, epistolary, landscape sketch, character portrait, myth rewrite)
- 6 opening techniques (already defined in scene-dispatcher)
- 6 closing techniques (already defined in scene-dispatcher)
- Rotate by day-of-year modulo

### 6.3 Add anti-repetition to daily.py

Port `dup_check.py` usage from scene-dispatcher. Compare each new draft against the last 7-14 drafts. Ban repeated phrases, repeated opening structures, repeated closing patterns. Maintain a banned-images list that accumulates.

### 6.4 Triage the 49 pending craft lessons

Separate the wheat from the chaff. Promote the few that add genuine new territory. Reject the rest. (In progress — subagent.)

## 7. Structural Redesign Proposals

### 7.1 Gleaner: extract from fiction, not just manuals

**Problem**: The gleaner finds lessons in writing manuals because the extraction prompt asks "is this a craft technique?" — fiction doesn't label its own techniques.

**Proposal**: Add a second extraction mode that analyzes fiction passages and asks "what technique is this passage demonstrating?" instead of "is this passage about a technique?" The query roster should include fiction-oriented queries: "passages of dialogue with heavy subtext", "openings that drop the reader into action", "scenes ending on a concrete image", "free indirect discourse in close third person". The prompt should ask the LLM to identify the technique being demonstrated, not whether the passage is instructional.

### 7.2 Quality assessment gate

**Problem**: No qualitative evaluation of output.

**Proposal**: Add a post-generation assessment step that checks drafts against a small set of craft criteria:
- Does the draft contain at least one of: dialogue, conflict, turn, character action?
- Does the draft's opening technique differ from the last 3 drafts?
- Does the draft contain any banned/repeated phrases?
- Does the draft vary sentence length (shortest sentence < 8 words, longest > 20)?

Failed assessments trigger an auto-revise with targeted feedback. This mirrors scene-dispatcher's auto-revision on duplication detection.

### 7.3 Form rotation system

**Problem**: The model defaults to the same form every time.

**Proposal**: Define 8 form templates with distinct structural constraints:

1. **Microfiction** — complete story in 500 words: character, conflict, turn, resolution
2. **Dialogue scene** — 60%+ dialogue, two speakers, subtext, power shift
3. **Fable fragment** — parable structure, concrete setting, moral resonance without stated moral
4. **Prose poem** — lyrical, image-driven, no narrative requirement
5. **Epistolary** — letter or journal entry, first person, temporal distance
6. **Landscape sketch** — setting as protagonist, no human character, atmosphere
7. **Character portrait** — single character study, revealed through action and thought
8. **Myth rewrite** — take a known myth and recast it in 500 words

Rotate by day-of-year modulo 8. Each template has hard constraints the prompt enforces.

### 7.4 Activate a story project

**Problem**: The scene-dispatcher is dormant because no story projects exist.

**Proposal**: The scene-dispatcher is the better pipeline and the pack is designed for scene-level fiction. A story project — even a small one (3-5 scenes) — would exercise the full pipeline: pack injection, corpus grounding, world bible, anti-repetition, conductor orchestration. This is where the pack earns its keep.

The story project needs: an outline/arc.md with scene beats, a world bible, and character definitions. The conductor handles the rest.

### 7.5 Theme source diversification

**Problem**: Memory files are system-dominated, producing stale fallback themes.

**Proposal**: Add alternative theme sources:
- **Corpus-driven themes**: pick a craft technique from the pack and use it as the day's theme ("today: write something that demonstrates dialogue subtext")
- **Tarot draw themes**: the Loom already has a tarot system — use the daily draw as a theme seed
- **Rotation seeds**: a curated list of 30-40 thematic seeds rotated by day, ensuring variety across the month
- **Pensive-driven themes**: use the Pensive report's "strongest connections" as theme seeds (already partially implemented)

## 8. Summary

The Loom has strong craft knowledge (the creative-prose pack) and a sophisticated generation pipeline (scene-dispatcher.py), but the two are not connected in the pipeline that actually runs (daily.py). The daily pipeline produces competent but monotonous lyrical essays — same form, same imagery, same voice, same structure, day after day. The gleaner extracts from manuals rather than fiction, producing 49 pending candidates that are mostly redundant with the pack. No quality gate exists.

The immediate fixes (wire the pack, add variation, triage the backlog) will produce visible improvement within a week. The structural changes (fiction-oriented gleaning, quality gates, form rotation, story project activation) will transform the Loom from a daily-essay generator into a creative writing pipeline that exercises the full range of craft techniques.