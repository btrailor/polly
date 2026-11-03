# Pipeline Repetition Diagnosis — Scene Generation

> Date: 2026-09-21
> Auditor: Polly (orchestrator), inline analysis
> Scope: scene-dispatcher.py, story-tracker.py, loom-config.json, loom_config.py, craft-lessons.md, pending craft lessons, all Syntaxis creative-prose patterns, SPEC.md, worldbuilding-framework.md, .story-state.md

---

## Executive Summary

**Root cause hypothesis: The scene generation prompt contains a single hard-coded opening instruction — "Begin with a concrete sensory image in the scene's setting" — that is injected identically into every scene generation call. No opening history, no opening-technique inventory, and no anti-repetition guardrails exist anywhere in the pipeline. The combination of (a) a fixed sensory-opening directive, (b) full-text prior scenes fed into context (which gives the model prior openings to imitate), and (c) a craft lesson about "Opening Hook with Narrative Promise" that references Orwell's sensory opening line creates a convergence that practically guarantees repetitive sensory openings — especially smell/air quality, which is the most common "concrete sensory image" a model will reach for when no further guidance is given.**

**Duplicated sentences across scenes** are explained by the same mechanism: full prior scene texts are passed as context with no instruction to avoid reusing phrasing, and the model naturally echoes language from its context window.

The pipeline has **zero anti-repetition mechanisms**. No opening inventory, no "techniques used" tracking, no instruction to vary openings, no instruction to avoid duplicating sentences from prior scenes, and no post-generation check for overlap.

---

## Prompt Analysis

### What the model sees

The generation prompt is assembled by `build_generation_prompt()` in `scene-dispatcher.py` (lines ~190-260). The prompt has these sections, in order:

1. **STORY CONTEXT** — assembled by `story-tracker.py`'s `build_context()` function
2. **WORLD BIBLE** — story-specific worldbuilding entries
3. **CORPUS GROUNDING** — up to 5 passages from the Loom RAG (500 chars each)
4. **CRAFT CONSTRAINTS** — Syntaxis creative-prose pattern bodies
5. **ACTIVE CRAFT LESSONS** — from craft-lessons.md (truncated to 1500 chars)
6. **GENERATION TASK** — the actual instruction with scene metadata and hard constraints

### The critical opening instruction (exact quote)

From `build_generation_prompt()` in `scene-dispatcher.py`, lines ~230-245:

```python
Hard constraints:
- Write ONLY the scene. No title, no commentary, no chapter heading.
- Begin with a concrete sensory image in the scene's setting.
- Establish the POV character's voice and distance in the first paragraph.
- The scene must have want, obstacle, and change.
- End on an image that carries emotional weight, not a summary.
- Use free indirect discourse for the POV character's interiority.
- Let dialogue carry subtext — characters talk around the real subject.
- NEVER mention technology, tools, or the writing process.
- The corpus passages provide texture and rhythm, not content to summarize.
- The world bible context is canonical reference — obey its rules and details.
```

**The line `Begin with a concrete sensory image in the scene's setting.` is the single most consequential instruction for opening repetition.** It is:

- **Present in every scene generation** — no conditional logic, no variation
- **Sensory-specific** — "concrete sensory image" narrows the model's opening options to sensory description
- **Setting-specific** — "in the scene's setting" further narrows to environmental/setting description
- **Not varied** — the same instruction appears for scene 1, scene 12, and every scene in between

### What the prompt does NOT say (critical omissions)

The prompt contains **zero** of the following:

1. ❌ No instruction to vary opening technique across scenes
2. ❌ No inventory of openings used in prior scenes
3. ❌ No instruction to avoid duplicating phrasing from prior scenes
4. ❌ No instruction to avoid smell/air quality specifically (or any other overused sense)
5. ❌ No examples of diverse opening techniques (dialogue, action, detail-that-implies, etc.)
6. ❌ No instruction to avoid repeating sentences or phrases from the prior scenes provided in context
7. ❌ No post-generation check for textual overlap with prior scenes
8. ❌ No "opening mode" or "opening technique" parameter that could be rotated

### The revision/rewrite path (lines ~280-370)

The `revise_scene()` function builds a separate revision prompt:

```python
prompt = f"""You are revising a scene from a longer work.

## REVISION INSTRUCTION

Revise this scene. Keep the voice and style. Address this feedback:

{feedback}

## EXISTING SCENE TEXT

{body}

Write the revised scene now. Output ONLY the scene text, no commentary:"""
```

This prompt is **even thinner** than the generation prompt. It contains:

- No anti-repetition constraints at all
- No context about other scenes
- No craft constraints or patterns
- No opening variation instruction
- Whatever the feedback says is the only guidance

If the feedback doesn't explicitly say "change the opening" or "don't repeat sentences from other scenes," the model has no reason to avoid repetition. The instruction "Keep the voice and style" may actively **reinforce** repetitive patterns since it tells the model to preserve the existing voice (which includes the sensory-opening pattern).

### Temperature and sampling

From `scene-dispatcher.py` line ~150 and line ~340:

```python
"temperature": 0.8,
```

Temperature 0.8 is moderate. It provides some variation but is not high enough to overcome strong prompt-level convergence toward sensory openings. The same prompt with temperature 0.8 will produce variations on the same theme, not fundamentally different opening techniques.

The generation model is configured as `"generation_model": "auto"` in `loom-config.json`, which routes through Polly-Router. The actual model is whatever Polly-Router selects — but no model, regardless of size, will vary its openings when the prompt identically says "Begin with a concrete sensory image in the scene's setting" every time.

---

## Context Analysis

### What prior scene context is passed when generating scene N

The story-tracker's `build_context()` function (in `story-tracker.py`, lines ~260-340) assembles the prior scenes section:

```python
# Prior scenes — full text for recent, compressed summary for distant
existing = [s for s in story_state["scenes"] if s["scene_num"] < current_scene["scene_num"]]
if existing:
    lines.append("## Prior scenes")
    full_count = 2  # Number of most recent scenes to include in full
    for s in sorted(existing, key=lambda x: x["scene_num"]):
        is_recent = s["scene_num"] >= current_scene["scene_num"] - full_count
        if is_recent:
            # Full scene text for recent scenes (voice and style continuity)
            lines.append(f"### Scene {s['scene_num']} — {s['title']} ({s['word_count']} words, {s['status']}) [FULL]")
            lines.append(s["body"])
            lines.append("")
        else:
            # Compressed summary for distant scenes: metadata + first + last paragraph
            lines.append(f"### Scene {s['scene_num']} — {s['title']} ({s['word_count']} words, {s['status']}) [SUMMARY]")
            lines.append(f"- **POV**: {s['pov']}")
            lines.append(f"- **Setting**: {s['setting']}")
            lines.append(f"- **Arc beat**: {s['arc_beat']}")
            # First paragraph (opening image/voice)
            paragraphs = [p.strip() for p in s["body"].split("\n\n") if p.strip()]
            if paragraphs:
                lines.append(f"- **Opens**: {paragraphs[0][:300]}")
            # Last paragraph (closing image/turn)
            if len(paragraphs) > 1:
                lines.append(f"- **Ends**: {paragraphs[-1][:300]}")
            lines.append("")
```

**Key findings:**

1. **The 2 most recent scenes are included as FULL TEXT.** This means the model sees the complete prior openings, complete prior prose, and complete prior sentence constructions. This is a direct source for sentence duplication — the model has the exact text in its context window and can copy from it.

2. **Distant scenes include their opening paragraph (first 300 chars).** Even for older scenes, the opening is explicitly extracted and labeled "Opens:". This means the model sees a catalog of prior openings — all of which, due to the sensory-opening instruction, are likely sensory/setting descriptions. This reinforces the pattern by showing the model that sensory openings are "what this book does."

3. **No opening inventory or "techniques used" list exists.** The story-tracker does not track what opening technique was used in each scene. There is no field for "opening mode: sensory/smell" or "opening mode: dialogue" or "opening mode: action." The `.story-state.md` file (see below) has no such tracking either.

4. **The "voice and style continuity" comment in the code reveals the intent.** The full-text inclusion is explicitly for "voice and style continuity" — which means the designers wanted the model to match prior prose. This is a valid goal, but it amplifies repetition: the model doesn't just match voice, it matches sentence patterns and phrasings.

### What the story state tracks

From `.story-state.md`:

```markdown
## Scene progression

| # | Title | Status | POV | Setting | Arc beat | Words | Drafts |
|---|-------|--------|-----|---------|----------|-------|--------|
| 1 | The Sleeping House | pending | Sestet | The Quarry | Opening | 0 | 0 |
...
```

The scene progression table tracks: title, status, POV, setting, arc beat, word count, and draft count. It does **not** track:

- ❌ Opening technique used
- ❌ Opening sensory mode (smell, sight, sound, touch, taste)
- ❌ Opening first line / first paragraph
- ❌ Recurring phrases or images to avoid
- ❌ Any variety or rotation tracking whatsoever

The "Craft pattern checklist" tracks which Syntaxis patterns have been applied, but not which opening techniques have been used.

---

## Anti-Repetition Gap Analysis

### Guardrails that exist

**None.**

A thorough examination of all pipeline files reveals **zero** anti-repetition mechanisms:

| Guardrail Type | Present? | Details |
|---------------|----------|---------|
| Opening technique inventory | ❌ No | No tracking of what openings have been used |
| Opening rotation instruction | ❌ No | No instruction to use a different technique than prior scenes |
| Sentence duplication check | ❌ No | No post-generation comparison against prior scene texts |
| Phrase frequency check | ❌ No | No analysis of repeated phrases across scenes |
| Sensory mode rotation | ❌ No | No instruction to avoid the same sense (e.g., smell) as prior openings |
| "Do not repeat" instruction | ❌ No | No prompt instruction to avoid reusing phrasing from prior scenes |
| Post-generation validation | ❌ No | No validation step between generation and file write |
| Opening diversity score | ❌ No | No metric or scoring for opening variety |

### Where guardrails should be

The gaps exist at three levels:

1. **Prompt level** — `build_generation_prompt()` should include anti-repetition constraints and opening variety instructions. It currently has none.

2. **Context level** — `build_context()` in story-tracker.py should include an opening inventory and/or rotate which prior scene openings are shown. It currently includes all prior openings without any variety analysis.

3. **Post-generation level** — There should be a validation step between `generate_scene()` and `write_scene_file()` that checks the generated text against prior scene texts for duplicated sentences and repeated opening patterns. No such step exists.

---

## Craft Lesson / Prose Pack Influence

### Craft lessons (craft-lessons.md)

Two active lessons exist:

1. **"Opening Hook with Narrative Promise"** (2026-07-26)
   - Source: On Writing and Worldbuilding / Hickson
   - Passage: *"It was a bright cold day in April, and the clocks were striking thirteen."* (Orwell)
   - Lesson: "This line creates curiosity and sets up a sense of unease..."
   - Application: "Use this technique at the very beginning of a novel to immediately engage the reader..."

   **Influence**: This lesson directly primes the model toward sensory openings. The Orwell line is a sensory/setting opening (bright cold day, clocks striking). The lesson says to use this "at the very beginning of a novel" — which, combined with the hard constraint "Begin with a concrete sensory image in the scene's setting," creates a double signal toward sensory openings. The model sees both the instruction and this lesson and converges on "open with a concrete sensory detail that creates curiosity."

2. **"Free Indirect Discourse with Markers"** (2026-07-27)
   - Source: How Fiction Works / Wood
   - Passage: *"Jen watched the orchestra through stupid tears."*
   - Lesson: Use free indirect discourse with markers like "stupid" to reveal character interiority.
   - Application: Subtly reveal character thoughts while maintaining narrative flow.

   **Influence**: This lesson doesn't directly bias openings, but it reinforces the "concrete sensory image" instruction by teaching the model to ground in the character's sensory experience. Not a primary contributor to repetition.

### Pending craft lessons (craft-lessons-pending.md)

Several pending lessons reinforce sensory grounding:

- **"Show, don't tell through sensory imagery"** — "We get a strong sense of this character because we are experiencing her through our senses... sight... sound... and smell (her perfume)." — Explicitly mentions smell as an example.
- **"Setting as Mood Indicator"** (appears twice, two sources) — "Mood can be defined as the emotional atmosphere that a piece of writing creates..." — Reinforces setting-as-atmosphere, which naturally leads to sensory opening descriptions.
- **"Symbolic Setting for Emotional Atmosphere"** — "put the characters next to the treehouse their son used to play in... and you've already heightened their emotions" — Reinforces setting-driven openings.
- **"Pathetic fallacy"** — "the colours of the flowers, the shade of the trees... it all fades and shrinks" — Externalizes emotion through landscape, reinforcing sensory/environmental openings.
- **"Landscape as mirror of interior state"** (two entries) — "The golden tint that still glows on waters abandoned by the setting sun is hovering on the surface of my weariness." — Directly primes landscape/sensory openings.

**These pending lessons are NOT currently injected into the generation prompt** (only active lessons from `craft-lessons.md` are loaded by `load_craft_lessons()`). However, they reveal the corpus's strong bias toward sensory/setting/atmosphere openings. If/when these are approved, the bias will intensify.

### Syntaxis creative-prose patterns

All 7 pattern files were read in full. Key findings per pattern:

**scene-construction.json** — Contains an "Opening gestures" section that lists four opening techniques:
```
- Concrete image: "The kitchen smelled of burned sugar."
- Action: "She was already pulling on her coat when he called."
- Dialogue: "'You can't fire me,' she said. 'I already quit.'"
- Detail that implies: "The letter was on the table, unopened, and her father was pretending to read the newspaper."
```

And also: "Avoid opening with weather, time of day, or abstract reflection."

**Influence**: This pattern provides four diverse opening techniques, but the first example — "The kitchen smelled of burned sugar" — is a **smell opening**. Since the hard constraint says "Begin with a concrete sensory image in the scene's setting," and the first example in the craft pattern is a smell example, the model is being doubly primed toward smell/air openings. The diversity of techniques exists in the pattern but is not enforced or rotated.

**prose-style.json** — Contains "Concrete sensory imagery: show, don't tell" section:
```
The foundational rule: render experience through specific, concrete,
sensory detail rather than abstract summary. The reader must see, hear,
feel, taste, or smell the scene.
```

And: "Degrees of specificity" with tree examples. This pattern strongly reinforces sensory grounding but does not specifically bias toward smell.

**narrative-voice.json** — Contains "The opening voice contract" section:
```
The first paragraph establishes a voice the reader expects to continue.
```

And the Orwell example again: *"It was a bright cold day in April, and the clocks were striking thirteen."* — another sensory/setting opening. This is the **same Orwell line** that appears in the active craft lessons, creating a triple signal: the hard constraint, the craft lesson, and the prose pattern all point toward sensory-setting openings.

**character-interiority.json** — No opening-specific guidance. Reinforces free indirect discourse and gesture-as-interiority.

**dialogue-craft.json** — No opening-specific guidance.

**pacing-tension.json** — No opening-specific guidance. Contains chapter-ending guidance but not chapter-opening guidance.

**thematic-resonance.json** — No opening-specific guidance. Contains image pattern guidance that could theoretically be used for opening variety tracking, but isn't.

### Pattern selection logic

From `select_pack_patterns()` in scene-dispatcher.py (lines ~130-160):

```python
def select_pack_patterns(scene: dict, story_state: dict) -> list[str]:
    patterns = ["narrative-voice", "scene-construction", "prose-style"]
    # Always include character-interiority if there's a POV character
    if scene.get("pov") and scene["pov"] not in ("(unspecified)", "", "—"):
        patterns.append("character-interiority")
    patterns.append("dialogue-craft")
    # Include pacing-tension for conflict scenes
    # Include thematic-resonance for setup/resolution beats
```

**`scene-construction` is always loaded.** This means the "Opening gestures" section with its smell example ("The kitchen smelled of burned sugar") is in every single generation prompt. Combined with the hard constraint "Begin with a concrete sensory image in the scene's setting," the model sees:

1. Hard constraint: "Begin with a concrete sensory image in the scene's setting"
2. Craft pattern example: "The kitchen smelled of burned sugar" (a smell/setting opening)
3. Craft lesson: "It was a bright cold day in April, and the clocks were striking thirteen" (a sensory/setting opening)
4. Narrative voice pattern: The same Orwell line again

This is a **four-way convergence** on sensory-setting openings. The model is being told to open with sensory images, shown sensory-setting examples in the patterns, and given a craft lesson that uses a sensory-setting opening — all in the same prompt, every time.

---

## Specific Failure Points

### Failure Point 1: Hard-coded sensory opening instruction
**File**: `scene-dispatcher.py`, `build_generation_prompt()`, line ~232
**Code**: `"- Begin with a concrete sensory image in the scene's setting."`
**Impact**: Forces every scene opening toward sensory/setting description. No variation, no rotation, no awareness of what prior scenes used. This is the primary driver of repetitive openings.

### Failure Point 2: No opening inventory in context
**File**: `story-tracker.py`, `build_context()`, lines ~310-330
**Code**: Prior scenes section includes full text of recent scenes and "Opens:" field for distant scenes, but no opening-technique classification or inventory.
**Impact**: The model sees prior openings but is never told "you've already used smell 3 times, try something else." The absence of an inventory means the model has no meta-awareness of its own opening patterns.

### Failure Point 3: Full prior scene text enables sentence duplication
**File**: `story-tracker.py`, `build_context()`, line ~314
**Code**: `lines.append(s["body"])` — full text of 2 most recent scenes
**Impact**: The model has complete prior scene text in its context window. Without an explicit "do not reuse phrasing from prior scenes" instruction, the model can and will copy sentences — especially opening sentences that all follow the same sensory pattern.

### Failure Point 4: Smell example in scene-construction pattern
**File**: `syntaxis/packs/creative-prose/patterns/scene-construction.json`
**Content**: `"The kitchen smelled of burned sugar."`
**Impact**: The first "Opening gestures" example is a smell opening. Combined with the sensory hard constraint, this primes the model toward smell specifically. The other three techniques (action, dialogue, detail-that-implies) are present but de-emphasized by being listed after the smell example.

### Failure Point 5: Triple Orwell signal
**Files**: 
- `craft-lessons.md` — Active lesson "Opening Hook with Narrative Promise" uses Orwell's "bright cold day" line
- `syntaxis/packs/creative-prose/patterns/narrative-voice.json` — "The opening voice contract" section uses the same Orwell line
**Impact**: The same sensory-setting opening example appears twice in the prompt (once via craft lessons, once via narrative-voice pattern). This triple reinforcement (hard constraint + lesson + pattern) makes the model confident that sensory-setting openings are the "correct" approach.

### Failure Point 6: No post-generation validation
**File**: `scene-dispatcher.py`, `main()`, lines ~400-430
**Code**: After `generate_scene()` returns, the text goes directly to `write_scene_file()` with no validation step.
**Impact**: No check for duplicated sentences, repeated opening patterns, or overlap with prior scenes. Repetition is written to disk and only caught (if at all) by human review.

### Failure Point 7: Revision prompt has no anti-repetition constraints
**File**: `scene-dispatcher.py`, `revise_scene()`, lines ~290-300
**Code**: Revision prompt contains only "Keep the voice and style. Address this feedback." No anti-repetition instruction.
**Impact**: Revision cannot fix repetition unless the feedback explicitly mentions it. "Keep the voice and style" may actively preserve repetitive patterns.

### Failure Point 8: No opening technique parameter
**File**: `scene-dispatcher.py`, `build_generation_prompt()` signature
**Code**: No parameter for opening technique or opening mode. The function accepts `story_context, scene, corpus_passages, pack_text, craft_lessons, target_words, world_bible_context` — none of which control opening variety.
**Impact**: Even if the caller wanted to rotate opening techniques, there is no mechanism to do so. The opening instruction is hard-coded in the function body.

### Failure Point 9: Story state has no opening tracking
**File**: `.story-state.md`
**Content**: Scene progression table has columns: #, Title, Status, POV, Setting, Arc beat, Words, Drafts. No opening technique column.
**Impact**: Even if the pipeline wanted to track openings for variety, the story state file has no field for it. The infrastructure for tracking opening diversity does not exist.

---

## Recommended Fixes

### Fix 1: Replace hard-coded opening instruction with a rotation system
**Priority: Critical**
**File**: `scene-dispatcher.py`, `build_generation_prompt()`

Replace:
```
- Begin with a concrete sensory image in the scene's setting.
```

With a system that rotates opening techniques. Options:

**Option A — Prompt-level rotation**: Pass an `opening_technique` parameter to `build_generation_prompt()` and select from a list:

```python
OPENING_TECHNIQUES = [
    "concrete sensory image in the setting",
    "action — the POV character is already doing something",
    "dialogue — a line of speech that drops the reader into the scene",
    "detail that implies — an object or detail that tells the reader what's happening without stating it",
    "character interiority — the POV character's thought or perception",
    "mid-scene entry — start at the point of conflict, skip the arrival",
]
```

Rotate based on scene number (e.g., `scene_num % len(OPENING_TECHNIQUES)`) or pass explicitly.

**Option B — Anti-repetition instruction**: Add to hard constraints:
```
- Vary your opening technique from prior scenes. Do not open with the same sensory mode (smell, sight, sound) used in the previous two scenes.
- Do not reuse phrasing, sentence structures, or specific images from prior scenes.
```

### Fix 2: Add opening inventory to story context
**Priority: High**
**Files**: `story-tracker.py` `build_context()`, `.story-state.md`

In `build_context()`, extract and classify prior scene openings:

```python
# Classify prior scene openings
opening_techniques = []
for s in sorted(existing, key=lambda x: x["scene_num"]):
    paragraphs = [p.strip() for p in s["body"].split("\n\n") if p.strip()]
    if paragraphs:
        opening_line = paragraphs[0][:200]
        opening_techniques.append(f"Scene {s['scene_num']}: {opening_line}")
```

Add a section to the context:
```
## Prior scene openings (avoid repeating these techniques)
- Scene 1: "The air in the quarry tasted of mineral dust and old water..." [sensory/smell]
- Scene 2: "Cael counted the songs again..." [action]
```

Add an "Opening technique" column to `.story-state.md` scene progression table.

### Fix 3: Add anti-repetition hard constraints to generation prompt
**Priority: Critical**
**File**: `scene-dispatcher.py`, `build_generation_prompt()`

Add to the hard constraints section:
```
- Do not duplicate sentences or phrases from prior scenes provided in the context above.
- Vary your opening technique. Prior scene openings are listed in the context — use a different approach.
- Do not default to smell or air quality for sensory openings. Vary the sensory mode across scenes.
```

### Fix 4: Add anti-repetition constraints to revision prompt
**Priority: High**
**File**: `scene-dispatcher.py`, `revise_scene()`

Add to the revision prompt:
```
## ANTI-REPETITION CONSTRAINTS
- Do not duplicate sentences or phrases from other scenes in the project.
- If the feedback mentions repetition, actively vary the opening and phrasing.
```

### Fix 5: Add post-generation duplication check
**Priority: High**
**File**: `scene-dispatcher.py`, between `generate_scene()` and `write_scene_file()`

After generation, compare the generated text against prior scene texts:

```python
def check_for_duplication(new_text: str, prior_scenes: list[dict]) -> list[str]:
    """Check for duplicated sentences across scenes."""
    new_sentences = set(re.findall(r"[^.!?\n]+[.!?]", new_text))
    duplicates = []
    for scene in prior_scenes:
        prior_sentences = set(re.findall(r"[^.!?\n]+[.!?]", scene["body"]))
        overlap = new_sentences & prior_sentences
        if overlap:
            duplicates.extend(overlap)
    return duplicates
```

If duplicates are found, either:
- Auto-revise with feedback "Remove these duplicated sentences: ..."
- Log a warning and require manual approval before writing

### Fix 6: Diversify the scene-construction opening examples
**Priority: Medium**
**File**: `syntaxis/packs/creative-prose/patterns/scene-construction.json`

The "Opening gestures" section lists smell first. Consider:
- Reordering so the first example is not a smell opening
- Adding more diverse examples (action, dialogue, interiority)
- Adding a note: "Vary your opening technique across scenes. Do not default to the same sensory mode."

### Fix 7: Deduplicate the Orwell signal
**Priority: Low**
**Files**: `craft-lessons.md`, `narrative-voice.json`

The same Orwell line appears in both the active craft lesson and the narrative-voice pattern. Consider:
- Using a different example in one of them (e.g., use a dialogue opening or action opening in the narrative-voice pattern's "opening voice contract" section)
- Or: remove the Orwell example from the narrative-voice pattern since it's already in the craft lesson

### Fix 8: Track opening metadata in frontmatter
**Priority: Medium**
**File**: `scene-dispatcher.py`, `write_scene_file()`

Add to scene frontmatter:
```yaml
opening_technique: "sensory-smell"
opening_first_line: "The air in the quarry tasted of mineral dust..."
```

This enables future opening-variety analysis and makes the repetition visible in metadata.

### Fix 9: Consider raising temperature slightly
**Priority: Low**
**File**: `scene-dispatcher.py`, `generate_scene()` and `revise_scene()`

Temperature 0.8 is moderate. Raising to 0.9 or 0.95 would increase variation, though it cannot overcome prompt-level convergence on its own. This is a supplementary fix, not a primary one.

---

## Summary of Convergence Factors

| Factor | Source | Effect |
|--------|--------|--------|
| Hard constraint: "Begin with a concrete sensory image" | scene-dispatcher.py line ~232 | Forces sensory openings every time |
| scene-construction pattern smell example | scene-construction.json | Primes smell as the default sense |
| Craft lesson: Orwell sensory opening | craft-lessons.md | Models sensory-setting openings |
| Narrative-voice pattern: same Orwell line | narrative-voice.json | Triple-reinforces sensory-setting openings |
| Full prior scene text in context | story-tracker.py line ~314 | Enables sentence duplication; shows model that sensory openings are "the pattern" |
| Prior "Opens:" field for distant scenes | story-tracker.py line ~325 | Catalog of prior sensory openings reinforces pattern |
| No opening inventory or rotation | story-tracker.py, .story-state.md | Model has no meta-awareness of its own repetition |
| No anti-repetition instruction | scene-dispatcher.py | Model has no reason to avoid duplication |
| No post-generation validation | scene-dispatcher.py | Repetition goes straight to disk |
| Temperature 0.8 | scene-dispatcher.py | Moderate variation, insufficient to overcome prompt convergence |

**The repetition is not a model failure. It is a prompt design failure.** The pipeline is architecting repetition through four converging signals, providing no counter-signal, and having no validation step. The model is doing exactly what the prompt tells it to do.