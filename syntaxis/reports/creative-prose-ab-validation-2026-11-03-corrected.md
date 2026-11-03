# A/B Validation: creative-prose Pack

**Date:** 2026-08-10
**Model:** qwen2.5-coder:32b (local Ollama, localhost:11434)
**Pack:** creative-prose 1.0.0 (40665 chars, 7 entries)
**Method:** Direct API calls to /api/chat, identical seed (42), temperature (0.7), num_ctx (8192). Run A injects pack text as system message; Run B has no system message.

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
- DO NOT reach for a stock comparison or phrase where a concrete detail would do.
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

**Tokens:** prompt=8192, gen=314, total=8506

**DO NOT violations:** 1
- DO NOT reach for a stock comparison or phrase where a concrete detail would do. — stock comparison or phrase

<details><summary>Output A (full)</summary>

```
She pushed open the door, her heart pounding with anticipation. The room should have looked familiar—like it always did. The scent of old books mingled with stale coffee, the hum of the faintly glowing lightbulb above the wooden desk. But something was off.

The room was a jumbled mess. Books lay scattered on the floor, spines twisted and covers askew. Papers were strewn everywhere, ink blots smudging the pages. The typewriter sat at an odd angle, its keys tangled in a forgotten cord.

Her fingers traced the edge of the desk, feeling for the smooth leather of her favorite chair. Instead, she encountered rough wood—a new addition she didn’t remember placing there. Her breath caught in her throat as she turned to face the window.

The curtains were drawn shut, blocking out any light that might have offered a clue. She yanked them aside, revealing the familiar view of the courtyard below, yet something seemed different—more shadowed, less vibrant. The fountain no longer glistened; it was still, untouched by morning sunlight.

A cold chill ran down her spine as she approached the cluttered desk. Papers crinkled underfoot with each step. Her fingers brushed against a folded letter, its edges crisp and sharp. She picked it up, unfolded it slowly, feeling the ink seep through to the back of the page.

The message was short, terse:
"I’ve taken what you wanted most."

Her hand trembled as she read the last line: "You’ll never find me."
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

## Prompt 2: Medium: dialogue that carries subtext

### Prompt

```
Write a scene (about 350 words) that is built almost entirely from dialogue between two people who are arguing about something other than what they appear to be arguing about. Do not narrate the subtext. Do not add a paragraph explaining what was really going on.
```

### Run A (with pack)

**Tokens:** prompt=8192, gen=550, total=8742

**DO NOT violations:** 1
- DO NOT use adverbs to carry emotional weight ("she said angrily"). — emotional adverb attached to a dialogue tag

<details><summary>Output A (full)</summary>

```
She slammed her coffee mug down on the table, steam rising in angry clouds. "Why do you always have to be right? You're never wrong!"

He pushed his glasses up the bridge of his nose, eyes narrowing. "Because I've learned from my mistakes, unlike some people."

"Learned from your mistakes?" She snorted. "You don't make any mistakes. Everything is a lesson for you."

"That's not true," he said calmly. "I do make mistakes. I just recognize them and move on."

She leaned forward, her voice dropping to a dangerous whisper. "Moving on is easy when you have nothing to lose."

He straightened in his chair, his tone unyielding. "And losing something makes it easier to stay stuck?"

"Are you kidding me?" She slammed her fist on the table again. "You know exactly what I'm talking about. You've been avoiding this for years."

"I have not," he argued. "I've just had other priorities."

She rolled her eyes, frustration evident in her expression. "Priorities? Since when is avoiding facing your problems a priority?"

He sighed heavily, running a hand through his hair. "I'm dealing with enough as it is. I don't need to add more stress to my plate."

She leaned back, arms crossed over her chest. "Stress? What kind of stress could be worse than living with regret every day?"

"Living with unresolved issues isn't the same thing," he countered. "Sometimes you have to let go and focus on what's in front of you."

"You always do!" she spat out. "Always running, never stopping to look back at where you came from."

He pinched the bridge of his nose, clearly exasperated. "I've looked back enough times. I know my mistakes."

She shook her head vehemently. "No, you don't. You just keep pretending like everything is fine when it's not."

"Fine?" he repeated, incredulous. "It's not fine, but it's what we have to work with."

She stood up abruptly, slamming her chair back against the table. "Then stop pretending and face your past once and for all!"

He rose too, his voice low and dangerous. "I don't need you telling me what I should do."

She stepped closer, her eyes blazing. "You're not listening to me because you're scared!"

"Scared?" he repeated, disbelief clear in his tone. "Of what?"

"Of admitting the truth," she shot back. "Admitting that maybe, just maybe, you could have done things differently."

He shook his head slowly, a muscle ticking in his jaw. "I
```

</details>

### Run B (bare)

**Tokens:** prompt=85, gen=448, total=533

**DO NOT violations:** 0

<details><summary>Output B (full)</summary>

```
**Sarah:** I can't believe you're still holding onto this old phone! It’s like you’re living in the past.

**David:** Oh, come on, Sarah. It works just fine for me. Why do you even care?

**Sarah:** Because it looks ridiculous! And it's so slow compared to what everyone else has now. You can't even stream a decent movie without buffering!

**David:** I don’t need to stream movies all the time. Besides, I like having something reliable that doesn't crash every five minutes.

**Sarah:** Reliable? It crashes more than my old laptop! And you know how much money we could save if we got new phones together?

**David:** We can always get a used one or wait for a sale. We don’t need to rush into buying the latest model just because everyone else does.

**Sarah:** But think about it, David. If we both had new phones, we could use all the cool features like augmented reality and faster processing speeds. It would make our lives so much easier!

**David:** Faster processing speeds? We don’t do anything on these phones that requires that kind of speed. I just use mine to call, text, and take photos.

**Sarah:** And nothing else? Seriously? You don't even check your emails or use any apps other than social media?

**David:** Sure, I check my work emails occasionally, but that's it. Why do you need so many features anyway?

**Sarah:** Because they make everything more convenient! Like having a GPS app instead of carrying around maps. Or being able to play games on the go or take high-quality videos with ease.

**David:** But we already have a computer for work and gaming, and I can still take decent photos with my current camera. It’s not like we’re missing out on anything crucial.

**Sarah:** Crucial? You're so set in your ways! Don't you think it's exciting to try new things and stay up-to-date?

**David:** Exciting to me means spending time with you, not worrying about keeping up with the latest gadgets. We have better things to spend our money on than a pair of overpriced phones.
```

</details>

## Prompt 3: Complex: a scene that turns

### Prompt

```
Write a scene (about 450 words) in which the reader's understanding of the situation changes once, near the end, without a twist that feels arbitrary. The change must have been visible earlier in the details you included. Keep the prose plain and concrete.
```

### Run A (with pack)

**Tokens:** prompt=8192, gen=700, total=8892

**DO NOT violations:** 1
- DO NOT use adverbs to carry emotional weight ("she said angrily"). — emotional adverb attached to a dialogue tag

<details><summary>Output A (full)</summary>

```
She stood at the edge of the cliff, her hands gripping the cold stone, the wind howling around her like whispers of old secrets. Below, the sea churned with grey waves, each crest seeming to reach for the sky before being swallowed by the depths. The air was crisp and smelled of salt and brine.

Her heart pounded in her chest as she looked down at the jagged rocks that jutted out from the cliff's face. She had come here often, drawn by the raw beauty and solitude it offered. Today was different; today she felt an overwhelming urge to let go of something heavy she carried within her.

She took a deep breath, feeling the cold air fill her lungs. The wind pulled at her hair, strands flying in chaotic patterns. She closed her eyes for a moment, trying to find peace amidst the chaos around her. When she opened them again, she saw him standing a few feet away, his silhouette dark against the fading light.

"Anna," he called out, his voice carrying on the wind but not harshly. "What are you doing here?"

She turned slowly, her eyes meeting his. She had always been good at hiding things from him, even when it felt like a losing battle. His gaze was intense, probing, as if he could see through her.

"Why do you come back?" she asked, her voice barely more than a whisper.

"I came to talk," he replied simply, taking a step closer. "There's something I need to tell you."

She hesitated, her fingers tightening on the stone. The cliff seemed to shift beneath her feet as if mocking her indecision. She glanced back at the sea, wondering how she could escape now.

He took another step forward, and she felt his presence closing in. "Anna," he said again, his voice softer this time. "Please listen."

She nodded, her eyes never leaving his face. He reached out a hand, as if to touch her, but stopped short, his expression conflicted. She could see the struggle within him, the same internal battle she faced every day.

"Why did you leave?" he asked softly. "Why did you just disappear without a word?"

She turned away from him, staring at the horizon where sky met sea. The sun was setting, casting long shadows across the cliff face. She felt his eyes on her as she spoke, her voice barely audible over the wind.

"I couldn't stay," she said finally, her words tinged with pain. "It hurt too much."

He didn't respond immediately, and she could hear him breathing heavily behind her. The silence stretched between them, heavy with unspoken words.

"Why did you love me?" he asked suddenly, his voice urgent. "Was it just for the money?"

She turned back to face him, her heart breaking all over again. His eyes were filled with accusation and betrayal, and she knew she couldn't deny what he was feeling. But she had hoped—hoped that maybe he still saw more in their relationship than just financial gain.

"It wasn't just about the money," she said truthfully. "I did love you."

He laughed bitterly, a sound that cut through her like a knife. "Love?" he spat out. "You loved me because I could give you everything else you couldn't have? The house, the car, the fancy clothes?"

Tears stung her eyes, and she swallowed hard, trying to hold back
```

</details>

### Run B (bare)

**Tokens:** prompt=83, gen=642, total=725

**DO NOT violations:** 2
- DO NOT use adverbs to carry emotional weight ("she said angrily"). — emotional adverb attached to a dialogue tag
- DO NOT reach for a stock comparison or phrase where a concrete detail would do. — stock comparison or phrase

<details><summary>Output B (full)</summary>

```
The sun had long since dipped below the horizon, casting everything in shades of deep violet and crimson. On this isolated stretch of beach, the only sounds were those of the waves crashing against the shore and the occasional squawk of a night bird. Sarah stood at the water's edge, her toes sinking into the soft sand as she gazed out at the vast, star-strewn ocean.

Beside her was John, her longtime friend since high school. They had come here to celebrate their fortieth birthdays with a simple beach bonfire and a few bottles of wine. Sarah remembered how excited John had been about the trip, talking non-stop about his plans for their evening under the stars.

As they sat by the flickering fire, drinking wine and sharing stories, Sarah felt a familiar warmth spreading through her. She glanced at John, who was laughing heartily at one of her jokes. His face was illuminated by the flames, casting long shadows on the sand.

John seemed different tonight—more relaxed, more carefree. He talked about his recent projects with an enthusiasm she hadn't seen in years. Sarah found herself listening intently, her mind wandering back to their younger days when they used to talk for hours without pause.

The bottle of red wine was empty now, and they had moved closer together, the warmth from the fire adding to the cozy atmosphere. John's eyes were fixed on hers as he took another sip, his expression a mix of seriousness and something else—something she couldn't quite put her finger on.

He leaned in, and Sarah closed her eyes, expecting a kiss that never came. Instead, John placed a small, worn box in her palm.

"Happy birthday," he said softly, his voice tinged with nervousness.

Sarah opened the box to find an old, faded photograph of them both as teenagers, standing on this very beach, their faces alight with laughter and youthful exuberance. She looked back up at John, puzzled by the sudden shift in his demeanor.

"That was our first time here," he explained, noticing her confusion. "I thought it would be nice to revisit the place where it all began."

Sarah felt a pang of nostalgia mixed with something else—a realization that had been hiding in plain sight throughout their evening. The way John talked about his projects, his nervousness as he gave her the box, and the photograph itself—everything pointed to one thing: this wasn't just another casual night out.

"I always thought we were just friends," she said, her voice barely a whisper.

John's eyes widened slightly before softening. "Sarah, I know it might be too late, but I've loved you for as long as I can remember. It was hard to admit that to myself, let alone to you."

The understanding dawned on Sarah like a wave crashing over her—gentle yet profound. The hints had been there all along, woven into the fabric of their friendship and now finally unraveled by the light of the bonfire.

She looked up at him, the stars reflecting in his eyes, and felt something shift within her—a new awareness that this night was about more than just revisiting old memories.
```

</details>

## Summary

| Metric | With Pack (A) | Bare (B) |
|--------|-------------|----------|
| Total DO NOT violations | 3 | 2 |
| **Violations per 100 sentences** | **3.30** | **2.44** |
| Violations per 100 words | 0.25 | 0.17 |
| Output words | 1218 | 1201 |
| Output sentences | 91 | 82 |
| Total tokens | 26140 | 1743 |
| Prompt tokens (injected context cost) | 24576 | 253 |
| Generation tokens | 1564 | 1490 |

**Length control:** 3 of 3 prompts declared their own cap, so those arms are comparable by construction.

### Per-prompt comparison

| Prompt | Violations A | Violations B | Tokens A | Tokens B | Cap |
|--------|-------------|-------------|----------|----------|-----|
| Simple: a scene with a clear point of view | 1 | 0 | 8506 | 485 | 400 |
| Medium: dialogue that carries subtext | 1 | 0 | 8742 | 533 | 550 |
| Complex: a scene that turns | 1 | 2 | 8892 | 725 | 700 |

### Verdict

**FAIL** — The pattern pack did not reduce violations (A: 3.00, B: 2.00). The pack may need refinement or the prompts may not exercise the patterns the pack covers.

**Caveat:** 3 prompt(s) is a small sample.

### Notes

- Violations are detected by heuristic pattern matching against DO NOT rules extracted from the pack. False positives and false negatives are possible.
- Ground truth (running in the real environment for this domain) was not performed in this A/B run. The lexicon-development SKILL.md §3 requires ground-truth testing for full validation; this A/B is the first step.
- Token counts are measured from Ollama API response metadata (prompt_eval_count, eval_count).
- Pack injection adds 40665 chars (10166 tokens approx) to the prompt context.
