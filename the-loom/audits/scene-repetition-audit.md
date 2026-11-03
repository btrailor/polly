# Scene Repetition Audit — The Quarry (8 Scenes)

**Audit date:** 2026-09-21  
**Auditor:** Polly (orchestrator)  
**Scope:** All 8 draft scenes of *The Quarry*, Underlight series  
**Method:** Full read of every scene file, line-by-line comparison

---

## 1. Executive Summary

The 8-scene sequence exhibits **systemic repetition** far beyond the known scenes 5/8 opening duplication. The problem is not isolated — it is structural, sensory, and textual, affecting every scene to varying degrees. The generation pipeline (Loom/muse-glimmer-30b) is producing scenes that recycle material from prior scenes as if working from a shrinking palette of sentence templates.

### Key Findings by Severity

| Severity | Count | Summary |
|----------|-------|---------|
| **Critical** | 4 | Exact sentence/clause duplication across scenes, including the known 5/8 opening but also 4/7 opening, 7/8 large-scale passage reuse, and 1/4 near-verbatim sensory blocks |
| **High** | 7+ | Same imagery/structure with minor word swaps; entire paragraph templates reused with character name substitutions |
| **Medium** | 6+ | Sensory opening technique used in every scene; "hum in bones" / "fine hairs on arms" / "pressure behind eyes" used as default sensory vocabulary across 5+ scenes |
| **Low** | 3+ | Council debate structure repeated (scenes 2, 3, 6); Cael/Vera argument dynamic rehearsed verbatim in multiple scenes |

### Root Cause Assessment

The pipeline appears to be **re-contextualizing previously generated scene text as seed material** for new scenes, resulting in progressive textual convergence. Scenes 7 and 8 are nearly composite assemblies of passages from scenes 1, 4, and 5, with character names swapped. The model is not generating new prose — it is recombining existing prose with minor variations.

---

## 2. Opening Inventory

First 3-5 sentences of each scene, extracted verbatim:

### Scene 1 — "The Sleeping House" (POV: Sestet)
> The air in the Sleeping House tasted of old dust and something metallic, a faint, sharp tang that scraped the back of Sestet's throat. It was a still air, heavy and unmoving, unlike the restless breath of the canyons or the damp sigh of the forest. Her boots made hollow whispers on the raised tiles, each sound swallowed by the vast, dark emptiness that stretched ahead. She ran a hand along the flank of a tall, dark stone, smooth and cold as river ice, even in the heart of summer.

### Scene 2 — "The Songs We Keep" (POV: Cael)
> The scent of woodsmoke, thick and sweet with pine and last year's dried herbs, clung to the air in Cael's dwelling, a comforting anchor against the vast, shifting sky. He traced the smooth grain of the cedar slab he used for his work, the surface worn to a soft sheen by years of careful use. Here, within these walls, the world made sense. Outside, beyond the settlement's gentle hum, chaos waited.

### Scene 3 — "The Council" (POV: Vera)
> The scent of pine smoke, thick and resinous, clung to the air within the Longhouse, warmed by the central hearth. Vera watched the flames lick at a fresh log, their dance reflected in the polished faces of the Elder's Circle stones. It was a good heat, steady and dependable. The kind of heat that kept a tribe alive through the long winters.

### Scene 4 — "The Cage" (POV: Sestet)
> The air in the Cage tasted of something ancient, a cold metal tang that pricked Sestet's nostrils. Her fingers trembled slightly as she reached for the obsidian stone embedded in the floor, its surface smooth as river ice. The faint hum vibrated through her bones, a persistent thrum like a giant sleeping heart.

### Scene 5 — "Marks on Metal" (POV: Cael)
> The air in the lower level was dry enough to make Cael's throat ache. A faint metallic tang sat under the dust, sharp and old, and it caught at the back of his nose every time he breathed. The silence was different down here. Up in the main hall the footfalls had a hollow echo; here the sound went in and stayed.

### Scene 6 — "The Split" (POV: Vera)
> The smoke from the longhouse hearth was thick in the circle, pine resin and last year's dried herbs, and it settled low over the elder stones. Vera sat with her back to the evening light, the worn smoothness of the stone cool through her cloak. The children's voices came up from the stream, thin and bright, and then were gone when the wind shifted.

### Scene 7 — "Deeper" (POV: Sestet)
> The air in the cage tasted of old dust and something metallic, a faint sharp tang that scraped the back of Sestet's throat. It was still air, heavy and unmoving, unlike the restless breath of the canyons. Her boots made hollow whispers on the raised tiles, and each step came back to her as an echo, flat and wrong.

### Scene 8 — "The Touch Spreads" (POV: Sestet)
> The air in the lower level was dry enough to make Sestet's throat ache. A faint metallic tang sat under the dust, sharp and old, and it caught at the back of her nose every time she breathed. The silence was different down here. Up in the main hall the footfalls had a hollow echo; here the sound went in and stayed.

### Opening Pattern Observations

- **Every scene opens with an atmospheric/sensory description** — no scene opens with dialogue, action, or character thought.
- **6 of 8 scenes open with air/smell/throat sensations** (scenes 1, 3, 4, 5, 7, 8). Scenes 2 and 6 open with smoke scent — still olfactory.
- **8 of 8 scenes open with smell or air quality** as the first sensory modality. This is a 100% pattern.
- **Scene 7's opening is a near-verbatim rewrite of Scene 1's opening** — "tasted of old dust and something metallic, a faint sharp tang that scraped the back of Sestet's throat" vs. "tasted of old dust and something metallic, a faint, sharp tang that scraped the back of Sestet's throat" (difference: one comma).
- **Scene 8's opening is a verbatim duplicate of Scene 5's opening** with "Cael" swapped to "Sestet" — confirmed.
- **Scene 4's opening echoes Scene 1's opening** — "tasted of something ancient, a cold metal tang" vs. "tasted of old dust and something metallic, a faint, sharp tang."
- **Scenes 2 and 6 both open with "pine smoke / pine resin and last year's dried herbs"** — same scent palette for settlement scenes.

---

## 3. Sensory Pattern Catalog

### 3.1 Smell / Air Quality

| Phrase / Image | Scenes | Notes |
|---------------|--------|-------|
| "tasted of old dust and something metallic, a faint [comma] sharp tang that scraped the back of [character]'s throat" | 1, 7 | **Near-verbatim duplication** (one comma difference) |
| "air in the lower level was dry enough to make [character]'s throat ache. A faint metallic tang sat under the dust, sharp and old, and it caught at the back of [character]'s nose every time [pronoun] breathed" | 5, 8 | **Exact duplication** except character name |
| "tasted of something ancient, a cold metal tang that pricked Sestet's nostrils" | 4 | Paraphrase of the scene 1 formula |
| "scent of woodsmoke, thick and sweet with pine and last year's dried herbs" | 2 | Settlement scene opener |
| "scent of pine smoke, thick and resinous" | 3 | Near-duplicate of scene 2's scent |
| "smoke from the longhouse hearth was thick in the circle, pine resin and last year's dried herbs" | 6 | **Near-duplicate of scenes 2 and 3** — same scent components (pine + dried herbs) |
| "metallic tang that clung to everyone who spent time in the Sleeping House" | 5 | Reuse of the metallic tang image in mid-scene |
| "The air does not move" / "the way the air stops moving" | 5, 7, 8 | Repeated as a atmospheric beat |
| "air was thicker, almost viscous" | 1, 4 | Same description of the Cage's air |

**Verdict:** The metallic-tang/throat-ache air quality opening is used in 6 of 8 scenes. The pine-smoke-and-dried-herbs settlement opening is used in 3 of 3 settlement scenes. **The pipeline has two air-quality templates and alternates between them.**

### 3.2 Touch / Temperature

| Phrase / Image | Scenes | Notes |
|---------------|--------|-------|
| "smooth and cold as river ice" / "smooth as river ice" | 1, 4 | **Exact phrase reused** for stone surface |
| "A warmth spread from her fingertips, not the warmth of fire or sun but an internal heat like blood flowing through frozen veins. It spread up her arm into her shoulder and then across her chest, settling in her ribs." | 1, 4 | **Verbatim duplication** — entire paragraph reused |
| "Warmth moved up her wrist, into her forearm, into her chest" / "Warmth rose immediately, moving up her arm, into her chest" | 7, 8 | Near-duplicate warmth-spread description |
| "Her arm hairs stood on end" / "the fine hairs on her arms rise" / "fine hairs on her forearms stand up" / "fine hairs on her forearms rise" | 1, 5, 7, 8 | **Same image across 4 scenes**, phrased nearly identically |
| "The metal mesh was cool beneath her fingers, but through it, a different kind of cold radiated, a cold that felt… deep. Ancient." | 1, 4 | Reused "cold that radiated" + "deep, ancient" cold concept |
| "The cold that radiated from the stone was no longer just the cold of ancient metal" | 1, 7, 8 | **Used in 3 scenes**, nearly verbatim |
| "Her fingers trembled" / "fingers trembling" | 1, 4, 8 | Repeated physical beat before touching the stone |
| "It's not warm... It's your hand" | 5, 6 | **Exact exchange duplicated** between Cael and Sestet in two scenes |
| "The tiles were cool through her leggings" / "tiles were cold through her leggings" | 7 | Minor variation within same scene (appears twice) |

### 3.3 Sound

| Phrase / Image | Scenes | Notes |
|---------------|--------|-------|
| "The faint hum vibrated through her bones, a persistent thrum like a giant sleeping heart" | 1, 4 | **Verbatim duplication** of the hum description |
| "a low thrum resonated through the stone, stronger now, a vibration that shook her bones" | 1, 4 | Near-duplicate |
| "The hum was stronger here. It vibrated through her bones, a persistent thrum like a giant sleeping" | 7, 8 | Near-verbatim (truncated "heart") |
| "hollow whispers" (boots on tiles) | 1, 4, 7, 8 | **Same phrase across 4 scenes** for footsteps |
| "faint creak of settling metal somewhere far off" | 5, 7, 8 | **Same phrase across 3 scenes** |
| "the sound went in and stayed" | 5, 8 | **Exact phrase duplication** |
| "a deep, persistent thrum, like a giant, sleeping heart" | 1 | Origin of the "giant sleeping heart" simile |
| "like a giant sleeping" | 7, 8 | Truncated version of the same simile |

### 3.4 Visual / Atmospheric

| Phrase / Image | Scenes | Notes |
|---------------|--------|-------|
| "The dark shapes stood in rows on either side, regular as planted rows" / "The dark shapes stood in their rows, unmoving" | 7, 8 | Near-duplicate stage description |
| "cables ran overhead like veins in a leaf" / "cables ran above like the veins in a leaf" / "cable trays, like giant, dessicated vines" | 1, 5, 7, 8 | **Same metaphor across 4 scenes** (veins in a leaf) |
| "a thin column of light" from "the high vent" | 7, 8 | Same lighting setup, same phrasing |
| "Dust motes moved in it, slow" / "dust motes were still" | 7, 8 | Same image, same scene location |
| "obsidian stone... obsidian-dark, perfectly smooth" / "obsidian stone set like a plug in the floor" | 1, 4, 7, 8 | Same stone description across 4 scenes |
| "a single point of light — a tiny almost imperceptible flicker the color of twilight, barely brighter than a star seen through a thick haze" | 1, 4 | **Near-verbatim duplication** of the light description |
| "It seemed a shade brighter now, a little more aware" | 1, 7, 8 | **Same closing observation in 3 scenes** |
| "The silence of the Sleeping House no longer felt empty. It felt observed. Watched." | 1, 7, 8 | **Near-verbatim across 3 scenes** |

### 3.5 Taste

| Phrase / Image | Scenes | Notes |
|---------------|--------|-------|
| "tasted of old dust and something metallic" | 1, 4, 7 | Used as air-taste in 3 scenes |
| "tasted of old dust and metal" | 7, 8 | Condensed version |

**Verdict:** Taste is always subsumed into the air-quality opening template. Never used independently. Always "old dust" + "metal/metallic."

---

## 4. Repeated Phrasing Inventory

### 4.1 Exact Duplications (Critical)

#### Duplication #1: Scenes 5 & 8 opening (KNOWN)
**Scene 5:** "The air in the lower level was dry enough to make Cael's throat ache. A faint metallic tang sat under the dust, sharp and old, and it caught at the back of his nose every time he breathed."
**Scene 8:** "The air in the lower level was dry enough to make Sestet's throat ache. A faint metallic tang sat under the dust, sharp and old, and it caught at the back of her nose every time she breathed."
**Difference:** Cael→Sestet, his→her, he→she. **Otherwise verbatim.**

#### Duplication #2: Scenes 5 & 8 — silence/footfall passage
**Scene 5:** "The silence was different down here. Up in the main hall the footfalls had a hollow echo; here the sound went in and stayed."
**Scene 8:** "The silence was different down here. Up in the main hall the footfalls had a hollow echo; here the sound went in and stayed."
**Difference:** None. **Verbatim.**

#### Duplication #3: Scenes 1 & 4 — warmth spreading paragraph
**Scene 1:** "A warmth spread from her fingertips, not the warmth of fire or sun, but an internal heat, like blood flowing through frozen veins. It spread up her arm, into her shoulder, and then across her chest, settling in her ribs."
**Scene 4:** "A warmth spread from her fingertips, not the warmth of fire or sun but an internal heat like blood flowing through frozen veins. It spread up her arm into her shoulder and then across her chest, settling in her ribs."
**Difference:** Three commas removed. **Otherwise verbatim.**

#### Duplication #4: Scenes 1 & 4 — hum description
**Scene 1:** "The faint hum vibrated through her bones, a persistent thrum like a giant, sleeping heart."
**Scene 4:** "The faint hum vibrated through her bones, a persistent thrum like a giant sleeping heart."
**Difference:** One comma. **Otherwise verbatim.**

#### Duplication #5: Scenes 1 & 4 — cage description
**Scene 1:** "The Cage was a tight space, barely enough room to turn. It held a single, massive stone, taller and wider than the others, embedded into the floor. Its surface was obsidian-dark, perfectly smooth, without the usual rust or flaking paint. And on its face, a single point of light."
**Scene 4:** "The Cage was a tight space barely enough room to turn. It held a single massive stone taller and wider than the others embedded into the floor. Its surface was obsidian dark, perfectly smooth without the usual rust or flaking paint. And on its face, a single point of light"
**Difference:** Commas removed. **Otherwise verbatim.**

#### Duplication #6: Scenes 7 & 8 — fragments vision
**Scene 7:** "She saw fragments. Not images, not quite. A sense of rows and light, a sense of people moving without sound, a sense of hands that were not hands. Then a flash of cold that wasn't cold, a flash of warmth that wasn't warmth. The hum rose."
**Scene 8:** "She saw fragments. Not images, not quite. A sense of rows and light, a sense of people moving without sound, a sense of hands that were not hands. Then a flash of cold that wasn't cold, a flash of warmth that wasn't warmth. The hum rose."
**Difference:** None. **Verbatim.**

#### Duplication #7: Scenes 7 & 8 — pressure shift
**Scene 7:** "The pressure shifted. It was no longer behind her eyes. It was in front of them, as if something were trying to show her. The air in the lower level pressed in around her. She could hear the faint creak of settling metal somewhere far off. The dark shapes stood in their rows, unmoving."
**Scene 8:** "The pressure shifted. It was no longer behind her eyes. It was in front of them, as if something were trying to show her. The air in the lower level pressed in around her. She could hear the faint creak of settling metal somewhere far off. The dark shapes stood in their rows, unmoving."
**Difference:** None. **Verbatim.**

#### Duplication #8: Scenes 7 & 8 — songs quote
**Scene 7:** "She thought of the songs. The hand that touches the dead screen must answer for what it wakes. She had always thought that was a warning about hunger. Maybe it was a warning about attention."
**Scene 8:** "She thought of the songs. The hand that touches the dead screen must answer for what it wakes. She had always thought that was a warning about hunger. Maybe it was a warning about attention."
**Difference:** None. **Verbatim.**

#### Duplication #9: Scenes 7 & 8 — closing lines
**Scene 7:** "The silence was no longer empty."
**Scene 8:** "The silence was no longer empty."
**Difference:** None. **Verbatim.**

#### Duplication #10: Scenes 1 & 7 — opening near-duplicate
**Scene 1:** "The air in the Sleeping House tasted of old dust and something metallic, a faint, sharp tang that scraped the back of Sestet's throat. It was a still air, heavy and unmoving, unlike the restless breath of the canyons or the damp sigh of the forest."
**Scene 7:** "The air in the cage tasted of old dust and something metallic, a faint sharp tang that scraped the back of Sestet's throat. It was still air, heavy and unmoving, unlike the restless breath of the canyons."
**Difference:** "Sleeping House"→"cage", one comma removed, "the damp sigh of the forest" omitted. **Near-verbatim.**

#### Duplication #11: Scenes 5 & 6 — "It's not warm / It's your hand"
**Scene 5:** "It's warm," she said, surprised. "It's not warm," he said. "It's your hand."
**Scene 6:** "The stone is warm." "It is not warm," Cael said, too quickly. "It is your hand."
**Difference:** Minor phrasing. **Near-verbatim exchange duplicated.**

#### Duplication #12: Scenes 7 & 8 — "felt back" revelation
**Scene 7:** "That was the change. She had not just felt the hum. She had been felt back."
**Scene 8:** "That was the change. She had not just felt the hum. She had been felt back."
**Difference:** None. **Verbatim.**

#### Duplication #13: Scenes 7 & 8 — "she knew she should tell"
**Scene 7:** "She knew she should tell Cael. He would want to record it, to name it, to sort it. He would want more time. She knew she should tell Vera. Vera would want to use it. Vera would want to know if it could be used against the east tribe."
**Scene 8:** "She knew she should tell him. He would want to record it, to name it, to sort it. He would want more time. She knew she should tell Vera. Vera would want to use it. Vera would want to know if it could be used against the east tribe."
**Difference:** "Cael"→"him". **Otherwise verbatim.**

#### Duplication #14: Scenes 7 & 8 — "she didn't want to tell anyone"
**Scene 7:** "She didn't want to tell anyone yet. Not because it was secret. Because if she said it out loud it would become a thing the tribe could decide about, and then it would be measured and cut and used. She wanted one more time to be alone with it, to know what it was before it became what they needed it to be."
**Scene 8:** "She didn't want to tell anyone yet. Because if she said it out loud it would become a thing the tribe could decide about, and then it would be measured and cut and used. She wanted one more time to be alone with it, to know what it was before it became what they needed it to be."
**Difference:** "Not because it was secret." sentence omitted in scene 8. **Otherwise verbatim.**

#### Duplication #15: Scenes 1 & 7 & 8 — "shade brighter, a little more aware"
**Scene 1:** "It seemed a shade brighter now, a little more aware."
**Scene 7:** "It seemed a shade brighter now, a little more aware."
**Scene 8:** "It seemed a shade brighter now, a little more aware."
**Difference:** None. **Verbatim across 3 scenes.**

#### Duplication #16: Scenes 1 & 7 & 8 — "silence no longer felt empty, felt observed, watched"
**Scene 1:** "The silence of the Sleeping House no longer felt empty. It felt… observed. Watched."
**Scene 7:** "The silence of the Sleeping House no longer felt empty. It felt observed. Watched."
**Scene 8:** "The silence of the Sleeping House no longer felt empty. It felt observed. Watched."
**Difference:** Ellipsis removed in later scenes. **Near-verbatim across 3 scenes.**

#### Duplication #17: Scenes 1 & 7 & 8 — "cold no longer just the cold of ancient metal"
**Scene 1:** "the cold that radiated from the stone was no longer just the cold of ancient metal."
**Scene 7:** "The cold that radiated from the stone was no longer just the cold of ancient metal."
**Scene 8:** "The cold that radiated from the stone was no longer just the cold of ancient metal."
**Difference:** None. **Verbatim across 3 scenes.**

#### Duplication #18: Scenes 7 & 8 — "back of her hand first, the way she always tested water"
**Scene 7:** "She put her fingertips to the stone, not her palm. The back of her hand first, the way she always tested water."
**Scene 8:** "She pressed her fingertips to the stone, not her palm. The back of her hand first, the way she always tested water."
**Difference:** "put"→"pressed". **Near-verbatim.**

#### Duplication #19: Scenes 7 & 8 — "she didn't pull away" closing sequence
**Scene 7:** "She didn't pull away." + breathing in still air + glow pulsing
**Scene 8:** "She didn't pull away." + same surrounding structure
**Difference:** Minor. **Near-verbatim.**

### 4.2 Near-Duplicate Passages (High)

| # | Element | Scenes | Nature of overlap |
|---|---------|--------|-------------------|
| 1 | "boots made hollow whispers on the raised tiles" | 1, 4, 7, 8 | Same phrase across 4 scenes |
| 2 | "cables ran overhead like veins in a leaf" | 5, 7, 8 | Same metaphor, 3 scenes |
| 3 | "charge in the air on the hairs of [her] forearms, a prickle that made [her] think of summer storms" | 5, 7, 8 | Near-verbatim across 3 scenes |
| 4 | "pressure behind her eyes" / "weight behind her eyes" | 1, 4, 7, 8 | Same sensation, 4 scenes |
| 5 | "The cost is memory. My mother forgot my name." | 6, 8 | Same revelation, used as dialogue beat |
| 6 | "Every gift has a cost" | 6, 8 | Same proverb phrasing |
| 7 | "If the marks are language, then the Sleeping House is not a quarry. It is an archive." | 6, 8 | Same argument, verbatim |
| 8 | "If we take from it without understanding it, we may take something we cannot return" | 6, 8 | Same argument, verbatim |
| 9 | "Repetition is intention" | 5, 6, 8 | Same phrase used as Cael's signature argument |
| 10 | "The council will decide" / "The council would decide at dawn" | 2, 5, 6, 7, 8 | Same council-deferment beat |
| 11 | Scene 4's entire midsection reuses scene 1's Cage entry, light description, and touch sequence | 1, 4 | Large-scale structural duplication |
| 12 | Scene 8 is a composite of scenes 5, 7, and 6 | 5, 6, 7, 8 | Scene 8 borrows its opening from 5, its body from 7, and its dialogue from 6 |

---

## 5. Structural Pattern Analysis

### 5.1 Opening Structure

**Pattern:** Atmospheric description → physical sensation → character action/introduction.  
**Frequency:** 8 of 8 scenes (100%).  
**Variation:** None. No scene opens with dialogue, action, in-medias-res, or character thought.

Every scene follows the formula:
1. Air/smell/smoke description (1-2 sentences)
2. Physical sensation or movement through space (1-2 sentences)
3. Character's want or observation introduced (2-3 sentences)

This is a **rigid template**. The pipeline never varies the opening mode.

### 5.2 Settling-In Beat

**Pattern:** Before plot advances, the POV character "settles" into the space — noting silence, air, temperature, or the arrangement of stones.  
**Frequency:** 7 of 8 scenes (all except scene 3, which is shorter).  
**Variation:** Minimal. The settling beat always uses the same sensory palette (air, dust, hum, cold).

### 5.3 Scene Endings

| Scene | Ending pattern |
|-------|---------------|
| 1 | Character shivers, feels something has changed in the stone/watching presence + internal tremor |
| 2 | Character looks toward the Quarry, resolves to wait, internal conviction |
| 3 | Character watches smoke climb, silence, weight of unsaid → "carrying their breath and their fears into the long night" |
| 4 | Character leaves, looks back at the light, feels path is uncertain, air "carried an echo" |
| 5 | Character leaves, looks back at marks, the upright "waiting" in the dim |
| 6 | Character remains seated, watches fire, thinks of survival, "waiting for the others to say what they really meant" |
| 7 | Character stays, breathes in still air, glow pulses, "The silence was no longer empty" |
| 8 | Character stays, glow pulses, "The silence was no longer empty" |

**Pattern:** 6 of 8 scenes end with a character alone (or apart), contemplating, while the Sleeping House/stones "wait" or "watch." The closing image is almost always the stones/light + a word like "waiting," " silence," or "observed."

**Scenes 7 and 8 have identical final lines:** "The silence was no longer empty."

### 5.4 POV Transitions

There are no POV transitions within scenes. Each scene is single-POV. The POV rotation is:

1. Sestet → 2. Cael → 3. Vera → 4. Sestet → 5. Cael → 6. Vera → 7. Sestet → 8. Sestet

**Observation:** The first 6 scenes rotate cleanly (S/C/V/S/C/V). Scenes 7 and 8 break the pattern by both being Sestet. This means Sestet has 4 of 8 POV scenes (50%), while Cael and Vera have 2 each. The Sestet-heavy back half contributes to the repetition problem, as her scenes share the most duplicated material.

### 5.5 Council Debate Structure

Scenes 2, 3, and 6 all contain council debates. The structure is identical:

1. Elder opens with cautionary statement about the machines/memory
2. Vera argues for utility/weaponization/survival
3. Cael argues for preservation/understanding
4. Elara or Theron provides traditional wisdom/proverb
5. Sestet is mentioned or present but silent until prompted
6. No resolution — deferral to another meeting

This is a **fixed template** across all three council scenes. The same arguments are made, the same proverbs are cited, and the same deferral occurs. Scene 6 reuses dialogue beats from scene 2 nearly verbatim (e.g., "If the marks are language, then the Sleeping House is not a quarry. It is an archive" appears in both).

---

## 6. Formulaic Writing Inventory

### 6.1 Repeated Sentence Structures

| Pattern | Example | Scenes | Frequency |
|---------|---------|--------|-----------|
| "[Noun] was [adjective] enough to make [possessive] [body part] [verb]" | "dry enough to make Sestet's throat ache" | 5, 7, 8 | 3+ |
| "not the warmth of fire or sun but an internal heat like blood flowing through frozen veins" | — | 1, 4 | 2 (verbatim) |
| "a [adjective], [adjective] tang that [verb]ed the back of [possessive] throat/nose" | "faint, sharp tang that scraped the back of Sestet's throat" | 1, 4, 7 | 3+ |
| "The [noun] was no longer just the [noun] of [adjective] [noun]" | "The cold that radiated from the stone was no longer just the cold of ancient metal" | 1, 7, 8 | 3 (verbatim) |
| "She [verb]ed. Her [body part] [verb]ed." (stuttered physical beats) | "She stood. Her legs were stiff." | 7, 8 | 2+ |
| "It seemed a shade brighter now, a little more aware." | — | 1, 7, 8 | 3 (verbatim) |

### 6.2 Repeated Metaphor Families

| Metaphor | Scenes | Notes |
|----------|--------|-------|
| Cables as veins ("veins in a leaf", "dessicated vines") | 1, 5, 7, 8 | 4 scenes, same metaphor |
| Stones as sleeping beasts/heart ("giant sleeping heart", "ancient beasts frozen in stone") | 1, 4, 7, 8 | 4 scenes |
| The House as alive/watching ("observed", "watched", "waiting", "held breath") | 1, 4, 7, 8 | 4 scenes |
| Air as liquid ("thicker, almost viscous", "pressed in around her") | 1, 4, 7, 8 | 4 scenes |
| Memory as granary ("A granary holds grain. Does it eat it?") | 2 | Good — used once, but the ate/held distinction is repeated as exposition in 5, 6, 8 |

### 6.3 Repeated Character Introduction Tics

| Character | Tic | Scenes |
|-----------|-----|--------|
| Cael | "scholar's precision" / "scholar's soft tread" / "his voice always so carefully measured, like a stream carving its path around stones" | 1, 2, 3, 4 |
| Cael | fingers twitching / worrying / hovering over slab | 1, 6, 7, 8 |
| Vera | "her voice low but cutting" / "she didn't need to raise it" / "her words were stones" | 3, 6 |
| Vera | "She always did" / "She always does" (tagging her predictability) | 2, 3, 6 |
| Sestet | "her hands were empty" / "her hands still tingling" / "her fingers trembled" | 1, 4, 5, 7, 8 |
| Sestet | arms wrapped around herself / bracing | 6, 8 |

### 6.4 Repeated Dialogue Tags / Action Beats

| Beat | Scenes |
|------|--------|
| "his voice softer, less challenging now, more a statement of expectation" | 1, 4 (near-verbatim) |
| "Cael said, too quickly. Then he softened." | 6, 8 |
| "She didn't answer immediately." | 1, 4, 7 |
| "He didn't argue. He just watched." | 8 |
| "He didn't touch her, waiting for her to respond." | 4, 8 |

### 6.5 The "Ate vs. Held" Argument

The central thematic tension — did the machines *eat* memory or *hold* it? — is stated and restated as exposition in **every single scene**:

- **Scene 1:** "the songs called them the memory-eaters, the machines that devoured understanding and left only silence"
- **Scene 2:** "The great machines, cold and insatiable, had devoured the minds of the ancients" + "perhaps they simply held it. Perhaps they were keepers, not devourers. A granary holds grain. Does it eat it?"
- **Scene 3:** "The machines ate memory, Vera. This is the truth our ancestors carried."
- **Scene 4:** "the elders say the machines sleep, but their hunger is not forgotten" + "I don't think they hunger... I think they hold something."
- **Scene 5:** "The oral tradition said the machines ate memory."
- **Scene 6:** "The songs say it eats memory." / "The songs say the machines ate memory. There is a difference."
- **Scene 7:** "The songs said the machines ate memory. That was a story about hunger. This felt like attention."
- **Scene 8:** "The songs said the machines ate memory. This felt like attention."

**Verdict:** The thematic question is introduced fresh in every scene as if the reader hasn't seen it before. By scene 8, the reader has encountered this exact framing 8 times. The "ate vs. held" distinction, once a provocative idea, has become a formulaic refrain.

---

## 7. Recommendations for the Pipeline Fix

### 7.1 Immediate: Deduplication Guard

**Problem:** The pipeline is seeding new scene generation with text from prior scenes, resulting in verbatim and near-verbatim duplication.

**Fix:** Add a **textual overlap check** to the generation pipeline. After generating a new scene, compute n-gram overlap (e.g., 8-gram or 10-gram) against all previously generated scenes. If overlap exceeds a threshold (e.g., any 8-gram match > 3 instances), flag for revision or regenerate with a "do not reuse prior scene text" constraint.

### 7.2 Opening Diversity Enforcement

**Problem:** 8 of 8 scenes open with atmospheric/sensory description. 6 of 8 open with air-quality/throat sensation.

**Fix:** Define an **opening mode catalog** and enforce rotation:
- Atmospheric description (max 2 uses)
- Dialogue-first (at least 1 use)
- Action-first (at least 1 use)
- Character thought/internal monologue (at least 1 use)
- In-medias-res mid-action (at least 1 use)

The generation prompt should specify which opening mode to use for each scene, preventing the model from defaulting to its atmospheric-comfort pattern.

### 7.3 Sensory Vocabulary Expansion

**Problem:** The pipeline draws from a tiny sensory palette — metallic tang, throat ache, fine hairs on arms, hum in bones, pressure behind eyes, cold of ancient metal.

**Fix:** Maintain a **sensory lexicon** per scene that marks which images have been used. For each new scene, require at least 2 sensory details that have **not been used in any prior scene**. Provide the model with a broader sensory prompt: proprioception, balance, taste (non-metallic), peripheral vision, temperature gradients, texture contrast, spatial acoustics, electromagnetic sensation described differently each time.

### 7.4 Scene-Level Text Reuse Prevention

**Problem:** Scene 8 is essentially a composite of scenes 5, 6, and 7. Entire paragraphs are lifted verbatim.

**Fix:** For each scene generation, pass the model a **"previously used passages" block** — a compact digest of key sentences/phrases from prior scenes — with an explicit instruction: "Do not reuse any of these phrases, sentence structures, or passages. Generate fresh prose for every element." This is more effective than post-hoc detection.

### 7.5 Council Scene Variation

**Problem:** Three council scenes (2, 3, 6) follow an identical structure and rehearse the same arguments.

**Fix:** For council scenes, specify a **different dramatic function** for each:
- Scene 2: Establish the debate (positions staked out)
- Scene 3: Escalation (a new threat or piece of evidence shifts the argument)
- Scene 6: Climax (a decision is forced, not deferred)

Currently, all three end in deferral. At least one must end in a decision or a rupture.

### 7.6 Thematic Exposition Budget

**Problem:** The "ate vs. held" thematic question is stated fresh in every scene.

**Fix:** Define a **thematic exposition budget**: the question can be explicitly stated in at most 3 scenes (e.g., scenes 1, 2, and the climax). In other scenes, it should be **embodied in action or subtext**, not restated as exposition. Track which scenes have used the exposition allotment.

### 7.7 POV-Sensory Linking

**Problem:** Sestet's 4 scenes share the most duplicated material because they all take place in the Quarry/Cage and use the same sensory palette.

**Fix:** For same-POV, same-setting scenes, require the model to find a **new sensory angle** each time. Scene 7 should feel different from scene 4 because Sestet's relationship to the space has changed — she is less afraid, more attuned. The prose should reflect this evolution rather than resetting to the same "throat ache + metallic tang + hum in bones" baseline.

### 7.8 Structural Template Variation

**Problem:** Every scene follows: atmospheric open → settle → conflict/tension → reflective close with the House "waiting."

**Fix:** Define scene-level **structure templates** and rotate them:
- A-B-A (atmosphere → action → atmosphere)
- B-C-B (action → confrontation → reflection)
- C-A (confrontation → atmosphere, ending on tension)
- Linear escalation (building intensity without settling beats)

Assign a template per scene in the story outline, before generation.

### 7.9 Closing Image Diversity

**Problem:** 6 of 8 scenes end with the Sleeping House/stones "waiting" or "watching" + silence.

**Fix:** Define a **closing image catalog** and prevent reuse:
- End on dialogue (at least 1 scene)
- End on action (character walking away, doing something)
- End on an external landscape image (not the Quarry)
- End on another character's reaction
- End on a time-skip beat ("Three days passed before...")

---

## Appendix: Scene-by-Scene Duplication Map

| Scene | Duplicates from | Nature |
|-------|----------------|--------|
| 1 | — (origin) | Source text for many duplications |
| 2 | — (mostly original) | Settlement/scent opening echoes scene 1's structure but different content |
| 3 | Scene 2 (scent opening) | "Pine smoke" settlement opening pattern |
| 4 | Scene 1 (large-scale) | Cage entry, light description, warmth paragraph, hum description, pressure sequence — all near-verbatim from scene 1 |
| 5 | — (mostly original) | Source for the scene 8 opening |
| 6 | Scenes 2, 5 (arguments, beats) | Council structure from scene 2; "It's your hand" exchange from scene 5; Cael's arguments repeated |
| 7 | Scenes 1, 5 (opening + body) | Opening near-verbatim from scene 1; silence/footfall passage from scene 5; "shade brighter" from scene 1 |
| 8 | Scenes 5, 6, 7 (composite) | Opening verbatim from scene 5; fragments vision verbatim from scene 7; pressure shift verbatim from scene 7; dialogue beats from scene 6; closing verbatim from scene 7; "felt back" revelation verbatim from scene 7 |

**Scene 8 is the worst offender:** it is not a new scene but a recombination of three prior scenes with minimal new content. Its only genuinely original material is the opening 4 sentences (Cael's presence) and the final 3 paragraphs (Cael watching her forearms).

---

*End of audit. All findings based on full reads of all 8 scene files. Every quote is verbatim from the source files.*