# The Loom — Structural Redesign Proposals

**Date**: 2026-10-03
**Author**: The Lexicographer
**Status**: Proposals for Brett review — do not implement without approval

---

## Proposal A: Fiction-Oriented Gleaning

### Problem

The gleaner (`glean.py`) extracts craft lessons from writing manuals, not fiction. Its 56 queries are craft-instruction categories ("show don't tell concrete sensory imagery"), and the extraction prompt asks "is this passage a craft technique?" — fiction doesn't label its own techniques. Result: 49 pending candidates, 27 rejected as redundant with the pack, almost all sourced from how-to-write books.

### Proposal

Add a second extraction mode to `glean.py` that analyzes fiction passages and asks "what technique is this passage demonstrating?" instead of "is this passage about a technique?"

**New fiction-oriented queries** (examples, to be expanded):
- "passages of dialogue with heavy subtext between two characters"
- "openings that drop the reader into the middle of an action"
- "scenes ending on a concrete image that resonates"
- "free indirect discourse in close third person"
- "interior monologue contradicting spoken dialogue"
- "time skip transitions between scenes"
- "physical gesture revealing hidden emotion"
- "landscape mirroring character's interior state"

**New extraction prompt** (for fiction passages):
```
You are a craft analyst reading a passage of fiction.

Source: {attribution}
Passage:
{excerpt}

Identify the specific craft technique this passage demonstrates. Not what the passage is about — HOW it is written. Look at: sentence rhythm, POV distance, dialogue mechanics, image placement, information release, structural turn, character revelation method.

TECHNIQUE: name the technique being demonstrated
PASSAGE: quote the sentence or phrase that best shows it
WHY_IT_WORKS: one sentence on the effect achieved
HOW_TO_APPLY: one sentence on when a writer should use this

If the passage does not clearly demonstrate a identifiable technique, reply: NOT_TECHNIQUE
```

**Implementation**: Add a `--mode fiction` flag to glean.py. The cron job alternates: manual-mode one day, fiction-mode the next. The fiction query roster is separate from the manual query roster.

**Expected impact**: Lessons extracted from fiction passages will be specific, demonstrated techniques rather than generic restatements of principles. "This sentence uses free indirect discourse by merging the narrator's formal voice with the character's colloquial judgment ('stupid')" is more useful than "Use free indirect discourse to reveal character thoughts."

---

## Proposal B: Quality Assessment Gate

### Problem

No qualitative evaluation of daily output. Drafts are generated, saved, sent to Telegram. The only checks are word count (implicit in the draft being non-empty) and the new anti-repetition check I just added. Nothing checks whether the draft actually exercises craft techniques.

### Proposal

Add a post-generation assessment step in `daily.py` that checks drafts against craft criteria:

```python
def assess_draft(draft_text: str, form_name: str, prior_drafts: list) -> dict:
    """Assess a draft against craft criteria. Returns {passed: bool, issues: list}."""
    issues = []
    
    # 1. Sentence length variation
    sentences = re.split(r'[.!?]', draft_text)
    lengths = [len(s.split()) for s in sentences if len(s.strip()) > 3]
    if lengths:
        if min(lengths) > 12:
            issues.append("No short sentences (all > 12 words) — rhythm is monotonous")
        if max(lengths) < 25:
            issues.append("No long sentences (all < 25 words) — no flowing passages")
    
    # 2. Form-specific checks
    if form_name == "dialogue scene":
        # Count dialogue vs narration
        dialogue_lines = len(re.findall(r'"[^"]*"', draft_text))
        if dialogue_lines < 4:
            issues.append("Form is 'dialogue scene' but has fewer than 4 dialogue lines")
    elif form_name == "microfiction":
        # Check for conflict indicators
        if not any(w in draft_text.lower() for w in ["but", "however", "though", "except", "until", "no", "not"]):
            issues.append("No conflict markers found — microfiction needs an obstacle")
    
    # 3. Opening diversity
    if prior_drafts:
        new_opening = draft_text[:80].lower()
        for prior in prior_drafts[:3]:
            prior_opening = prior.get("body", "")[:80].lower()
            # Check for same first-word pattern
            if new_opening.split()[:3] == prior_opening.split()[:3]:
                issues.append(f"Opening words match draft {prior.get('date')}")
    
    # 4. Banned phrase check
    banned = ["silence is not", "not a lack", "the day folds", "the ordinary holds"]
    for phrase in banned:
        if phrase in draft_text.lower():
            issues.append(f"Banned phrase used: '{phrase}'")
    
    return {"passed": len(issues) == 0, "issues": issues}
```

When assessment fails, log the issues and include them in the frontmatter as `assessment_issues`. Don't auto-revise for quality (that's a different problem from duplication) — just flag for Brett's review.

**Implementation**: Add `assess_draft()` to `daily.py`, call it after generation and before saving. Write issues to frontmatter and stderr.

**Expected impact**: Brett sees quality flags in the daily Telegram delivery. Patterns of failure (e.g., "dialogue scene with no dialogue") become visible and actionable.

---

## Proposal C: Theme Source Diversification

### Problem

Three of four sampled drafts have the identical fallback themes: "silence and attention / the ordinary as sacred / what the day leaves behind". Memory files are system-dominated, so `extract_themes()` falls back to hardcoded defaults. The same themes produce the same corpus queries, the same passages, the same drafts.

### Proposal

Add three alternative theme sources, rotated or blended:

1. **Pack-driven themes**: pick a craft technique from the creative-prose pack and use it as the day's creative seed. E.g., "today: write something that demonstrates dialogue subtext" or "today: write a scene where the closing image contradicts the opening image."

2. **Tarot-driven themes**: the Loom already has `tarot-draw.py` producing daily draws. Parse the draw's card name and keywords into a theme seed. E.g., "The Tower — upheaval, revelation, what breaks and what remains."

3. **Rotation seeds**: a curated list of 30 thematic seeds, rotated by day-of-year, ensuring variety across the month:
   ```python
   ROTATION_SEEDS = [
       "the weight of an inherited object",
       "what a room remembers of its former occupant",
       "two people failing to say the important thing",
       "the hour before a decision is made",
       "a return to a place that has changed",
       "the sound of someone else's routine through a wall",
       # ... 24 more
   ]
   ```

**Implementation**: Add a `select_theme_source(run_date)` function that picks from memory → tarot → rotation → pack-driven, falling through when each source is empty/stale. Blend two sources when possible (e.g., tarot card + pack technique).

**Expected impact**: No more repeated fallback themes. Each day's draft starts from different creative material, forcing different corpus queries and different output.

---

## Proposal D: Activate a Story Project

### Problem

`scene-dispatcher.py` is the sophisticated pipeline — pack injection, corpus grounding, world bible, anti-repetition, opening/closing rotation. But `stories/` is empty. The best pipeline is dormant.

### Proposal

Create a minimal story project to exercise the scene-dispatcher and conductor:

1. **Project**: A 5-scene short story. Outline, world bible, character definitions.
2. **Setup**: Use `story-init.py` to scaffold the project, or hand-author the outline/arc.md and world bible.
3. **Generation**: Use the conductor to generate scenes 1-5, each through the full scene-dispatcher pipeline.
4. **Validation**: Run `arc-validator.py` after each scene. Review the conductor's gate results.
5. **Assessment**: Read the generated scenes. Compare against the daily drafts. The same pack patterns, the same model, but with structural constraints (want/obstacle/change, opening/closing rotation, anti-repetition) — does the output quality improve?

This is the test that matters. If the scene-dispatcher produces better fiction than the daily pipeline, the path forward is clear: invest in story projects, not daily drafts.

**Implementation**: Brett would need to define the story project's outline and world bible. The conductor handles the rest. This proposal is for the setup work — I can scaffold a project if Brett provides a premise.

---

## Proposal E: Form-Specific Pack Selection

### Problem

The daily.py fix I just implemented selects 3 pack patterns by rotation (narrative-voice always + 2 rotating). But the form template and the pack patterns aren't coordinated. A "dialogue scene" form should load dialogue-craft; a "character portrait" should load character-interiority; a "fable fragment" should load thematic-resonance.

### Proposal

Replace `select_daily_patterns()` with a form-aware version:

```python
FORM_PATTERN_MAP = {
    "microfiction": ["narrative-voice", "scene-construction", "prose-style"],
    "dialogue scene": ["narrative-voice", "dialogue-craft", "character-interiority"],
    "fable fragment": ["narrative-voice", "thematic-resonance", "scene-construction"],
    "prose poem": ["prose-style", "thematic-resonance"],
    "epistolary": ["narrative-voice", "character-interiority", "prose-style"],
    "landscape sketch": ["prose-style", "thematic-resonance", "pacing-tension"],
    "character portrait": ["narrative-voice", "character-interiority", "prose-style"],
    "myth rewrite": ["narrative-voice", "thematic-resonance", "scene-construction"],
}
```

Each form gets the 2-3 most relevant patterns. This ensures the pack constraints match the form being attempted.

**Implementation**: Replace `select_daily_patterns()` with a lookup. Simple, no risk.

---

## Proposal F: Gleaner Triage Automation

### Problem

49 pending candidates accumulated over 3 months with zero triage. The gleaner runs daily, producing candidates that pile up. `approve-craft-lessons.py` exists but requires Brett to manually review and approve.

### Proposal

Add a weekly triage cron job that:
1. Runs the triage logic (now proven by the subagent's work)
2. Writes a triage report to `pending/triage-report-{date}.md`
3. Auto-promotes candidates scored as "PROMOTE" with high confidence
4. Flags borderline candidates for Brett's review in the Telegram delivery

**Implementation**: A new `scripts/triage-pending.py` that encodes the triage rules. Cron weekly (e.g., Sundays at 10am ET). The auto-promotion threshold should be conservative — only promote when the lesson covers territory not in the pack, the passage is from fiction (not a manual), and the application guidance is specific.

**Expected impact**: No more backlog accumulation. Brett reviews 2-3 borderline candidates per week instead of 49 at once.

---

## Priority Order

| Priority | Proposal | Effort | Impact |
|---|---|---|---|
| 1 | E: Form-specific pack selection | Low (1 function change) | High — pack constraints match form |
| 2 | C: Theme source diversification | Medium (new theme sources) | High — breaks the fallback loop |
| 3 | B: Quality assessment gate | Medium (new function) | Medium — makes quality visible |
| 4 | A: Fiction-oriented gleaning | Medium (new gleaner mode) | High — better lesson extraction |
| 5 | D: Activate a story project | Medium (needs Brett input) | Highest — tests the real pipeline |
| 6 | F: Gleaner triage automation | Medium (new script + cron) | Medium — prevents backlog |

Proposals E and C can be implemented immediately. B and A need design work. D needs Brett's premise. F needs the triage logic formalized.