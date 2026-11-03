# A/B Validation: creative-prose Pack

**Date:** 2026-08-10
**Model:** qwen2.5-coder:32b (local Ollama, localhost:11434)
**Pack:** creative-prose 1.0.0 (41425 chars, 7 entries)
**Method:** Direct API calls to /api/chat, identical seed (42), temperature (0.7), num_ctx (32768). Run A injects pack text as system message; Run B has no system message.

## DO NOT rules in pack

- DO NOT head-hop within a scene. If you need another consciousness, use a
- DO NOT confuse authorial voice with character voice. In close third, the
- DO NOT begin with one voice and shift to another without a structural
- DO NOT use omniscient asseverations ("little did he know") — they break
- DO NOT narrate what the viewpoint character cannot perceive. If the
- Vary your opening technique across scenes. Do not default to the same sensory mode (smell, sight, sound) in consecutive scenes. Do not repeat opening structures or phrasings from prior scenes.
- Do not repeat the same closing image pattern (e.g., silence, watching, waiting) across consecutive scenes. Each scene's closing image should feel distinct in mode and sensory channel from the previous scene's.
- DO NOT open a scene with exposition or summary. Start in motion.
- DO NOT write a scene where nothing changes. Cut it or make it summary.
- DO NOT resolve a scene's tension with convenience or coincidence.
- DO NOT let every scene end at the same emotional pitch. Vary the exits.
- DO NOT confuse dialogue with scene. Two people talking is not a scene
- DO NOT stack adjectives. Two strong ones are better than four weak ones.
- DO NOT use adverbs to carry emotional weight ("she said angrily"). Put
- DO NOT describe everything. Choose the details that matter and trust the
- DO NOT reach for a stock comparison or phrase where a concrete detail
- DO NOT use metaphor as decoration. A metaphor must illuminate; if it
- DO NOT confuse ornate prose with good prose. Clarity is the foundation;
- DO NOT use fancy attributions (chortled, opined, declared) — they distract.
- DO NOT explain the subtext. If the reader needs it explained, the dialogue
- DO NOT write dialect phonetically. Use rhythm and word choice instead.
- DO NOT let every character sound the same. Voice differentiation is
- DO NOT resolve tension with a speech. The most powerful dialogue moments
- DO NOT sustain high tension for too long. The reader becomes numb.
- DO NOT reveal everything in summary. Key revelations belong in scenes.
- DO NOT pad with low-tension scenes that don't develop character or theme.
- DO NOT end chapters on resolution unless you're at a section break.
- DO NOT confuse mystery with tension. A reader who doesn't know what's
- DO NOT state the theme. No character should deliver it as a speech.
- DO NOT use symbols that only mean one thing. Fixed meaning is allegory,
- DO NOT impose theme on a story that doesn't earn it. If the plot and
- DO NOT confuse coincidence with resonance. Things recurring isn't
- DO NOT end with a moral or a lesson. The story is not a sermon.
- DO NOT use thought tags ("she thought," "he wondered") in close third.
- DO NOT name emotions when you can show them through gesture or free
- DO NOT give every character the same interior depth. Minor characters
- DO NOT let interiority stall the scene. If the character is thinking for
- DO NOT write interior monologue that sounds like the author's essay.

## Prompt 1: Simple: a scene with a clear point of view

### Prompt

```
Write a short scene (about 250 words) in which a character discovers something has gone wrong in a place they thought they knew. Keep the point of view consistent and stay close to one character's awareness. Do not explain the story in a summary at the end.
```

### Run A (with pack)

**Tokens:** prompt=9278, gen=379, total=9657

**DO NOT violations:** 0

<details><summary>Output A (full)</summary>

```
She pushed open the door, her heart pounding with anticipation. The smell of coffee still clung to the air, a comforting aroma that usually greeted her here. But today, there was something different—a faint, tangy scent she couldn't quite place.

The room looked familiar, yet strange. Books were scattered across the table, not neatly stacked as usual, and a few pages from an open journal lay on the floor. Her eyes darted around, searching for the figure she knew would be here, waiting with his usual warm smile.

Her hand reached out to turn on the lamp, but her fingers froze mid-motion. The chair by the window, always pulled back neatly against the wall, was now pushed forward. A glass half-full of water sat precariously on its edge, threatening to spill over at any moment.

She took a step closer, her mind racing with questions. He had seemed fine when they last spoke, his voice steady and reassuring. What could have happened in just two hours? Panic began to creep in, mingling with the confusion swirling inside her.

The phone on the table caught her eye. It lay face-up, displaying an unfamiliar string of digits. She hesitated, then reached for it, fingers trembling slightly. The screen flickered to life as if sensing her touch, and she saw a series of missed calls and text messages—messages from someone with a name she barely recognized.

Her gaze drifted back to the chair by the window, where he usually sat, sketching or lost in thought. Now it was empty, the once-comfortable cushion slightly indented as if he had just vacated it.

She swallowed hard, her throat dry. The room seemed to close in around her, each object telling a story she didn't want to hear. She backed away slowly, her mind spinning with unanswered questions and a growing sense of dread.
```

</details>

### Run B (bare)

**Tokens:** prompt=85, gen=400, total=485

**DO NOT violations:** 0

<details><summary>Output B (full)</summary>

```
Ella stepped into her childhood home, the familiar scent of pine polish mingling with the sweet tang of lavender from her grandmother’s old soaps. The house had stood still through the years, holding onto memories like a stubborn tapestry. She pushed open the front door and paused, the air heavy with nostalgia mixed with something else—something strange.

She moved into the living room, sunlight filtering through the curtains in long, golden strips. Everything seemed unchanged: the oak coffee table in its usual spot, the bookshelf crammed with her father’s ancient novels, even the faded rug beneath her feet. But there was a faint, unsettling hum that she couldn’t pinpoint.

Her gaze drifted to the fireplace, where the grandfather clock ticked away, a steady beat against the silence. She reached out and touched its polished surface, feeling the coolness seep through her fingertips. The moment her fingers brushed the glass face, the room seemed to tilt slightly. Ella’s heart clenched as she realized something was terribly amiss.

She turned towards the kitchen, stepping over the threshold with a growing sense of dread. The kitchen table was set for two, as it often had been when they were younger—simple plates laid out neatly on pristine white linen. But instead of her mother’s usual warmth and laughter filling the space, there was an eerie quiet.

Ella walked to the window that overlooked their garden, her mind racing with questions she couldn’t yet ask. The garden, always vibrant with color and life, now lay still under a gray sky, its flowers drooping like forgotten promises. She blinked, trying to clear the fog from her vision, but it only seemed to deepen.

She felt her breath catch in her throat as she noticed the photo frame on the mantelpiece, a snapshot of the family—herself included—that had once hung there, now askew and cracked at the edges. Ella’s fingers shook as she reached for it, pulling the broken glass away to reveal
```

</details>

