# A/B Validation: creative-prose Pack

**Date:** 2026-08-10
**Model:** qwen2.5-coder:32b (local Ollama, localhost:11434)
**Pack:** creative-prose 1.0.0 (39834 chars, 7 entries)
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
- DO NOT use adverbs to carry emotional weight ("she said angrily"). The
- DO NOT describe everything. Choose the details that matter and trust the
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

**Tokens:** prompt=8192, gen=430, total=8622

**DO NOT violations:** 0

<details><summary>Output A (full)</summary>

```lua
She pushed open the door, her heart heavy with anticipation. The library was always her sanctuary, a quiet haven where time stood still. She had come early today, before anyone else arrived, to sort through some old books she'd found tucked away in the attic.

The familiar scent of aged paper and polished wood greeted her as she stepped inside. The shelves stretched endlessly upwards, their spines whispering tales of forgotten worlds. She made her way to the back corner where the dim light barely pierced the shadows.

Her fingers traced the bindings of the books as she sorted them into piles: keep, donate, discard. Each one brought a flood of memories—lazy afternoons spent here, lost in stories of far-off lands and magical creatures.

She paused before an old leather-bound volume, its cover cracked but sturdy. The title was faded, barely legible. She ran her thumb along the smooth surface, remembering how she used to handle it with care, its pages yellowed with age. This was one of her favorites, a book she'd read countless times as a child.

She opened the book, expecting to find the familiar yellowed pages, but instead something glinted inside—a small, metallic object stuck between the cover and the first page. Her heart clenched. She carefully pried it loose, revealing a tarnished key.

The key was unfamiliar, its shape not matching any of the locks she knew in this library. She turned it over in her hand, feeling a chill run down her spine. There was no explanation for why this key would be here, in this book, in this place she thought she knew so well.

Her mind raced with possibilities, each one more alarming than the last. She glanced around, half-expecting someone to walk in and explain it away, but the library remained empty. The silence seemed to mock her, a tangible echo of something amiss.

She slipped the key into her pocket, its weight unfamiliar and unsettling, and turned to leave. As she stepped out of the back corner, the door creaked ominously behind her, sealing the mystery within the walls once more.
```

</details>

### Run B (bare)

**Tokens:** prompt=85, gen=450, total=535

**DO NOT violations:** 0

<details><summary>Output B (full)</summary>

```lua
Ella stepped into her childhood home, the familiar scent of pine polish mingling with the sweet tang of lavender from her grandmother’s old soaps. The house had stood still through the years, holding onto memories like a stubborn tapestry. She pushed open the front door and paused, the air heavy with nostalgia mixed with something else—something strange.

She moved into the living room, sunlight filtering through the curtains in long, golden strips. Everything seemed unchanged: the oak coffee table in its usual spot, the bookshelf crammed with her father’s ancient novels, even the faded rug beneath her feet. But there was a faint, unsettling hum that she couldn’t pinpoint.

Her gaze drifted to the fireplace, where the grandfather clock ticked away, a steady beat against the silence. She reached out and touched its polished surface, feeling the coolness seep through her fingertips. The moment her fingers brushed the glass face, the room seemed to tilt slightly. Ella’s heart clenched as she realized something was terribly amiss.

She turned towards the kitchen, stepping over the threshold with a growing sense of dread. The kitchen table was set for two, as it often had been when they were younger—simple plates laid out neatly on pristine white linen. But instead of her mother’s usual warmth and laughter filling the space, there was an eerie quiet.

Ella walked to the window that overlooked their garden, her mind racing with questions she couldn’t yet ask. The garden, always vibrant with color and life, now lay still under a gray sky, its flowers drooping like forgotten promises. She blinked, trying to clear the fog from her vision, but it only seemed to deepen.

She felt her breath catch in her throat as she noticed the photo frame on the mantelpiece, a snapshot of the family—herself included—that had once hung there, now askew and cracked at the edges. Ella’s fingers shook as she reached for it, pulling the broken glass away to reveal an empty space where the photograph should have been.

And then, the realization hit her like a wave: nothing here was as it seemed. The house, with all its comforting corners, had been holding secrets far darker than she could have imagined.
```

</details>

## Prompt 2: Medium: dialogue that carries subtext

### Prompt

```
Write a scene (about 350 words) that is built almost entirely from dialogue between two people who are arguing about something other than what they appear to be arguing about. Do not narrate the subtext. Do not add a paragraph explaining what was really going on.
```

### Run A (with pack)

**Tokens:** prompt=8192, gen=677, total=8869

**DO NOT violations:** 1
- DO NOT use adverbs to carry emotional weight ("she said angrily"). — emotional adverb attached to a dialogue tag

<details><summary>Output A (full)</summary>

```lua
**The Argument in the Library**

Ella and Marcus sat at a small round table, the air thick with tension. The library was bustling around them, but their voices were the only ones that mattered.

"Your book is due today," Ella said, slamming the overdue notice down on the table.

Marcus picked it up, scanning it quickly before glancing back at her. "I know, I just got busy last week."

Ella leaned forward, her eyes narrowing. "Busy? You've been busy with what exactly?"

"I've had a lot of work," Marcus replied defensively. "You know how these deadlines can be."

"Deadlines?" Ella scoffed. "Or did you finally get around to playing that new video game of yours?"

Marcus's face flushed slightly, but he maintained his composure. "It's not just about the game. I've been putting in extra hours at the office."

Ella leaned back, her arms crossed. "I bet you spend more time with your controller than you do with me these days."

"Stop it," Marcus said, his voice rising slightly. "You're always so critical."

"You're the one who's been distant lately!" Ella shot back. "We haven't had a proper conversation in weeks."

Marcus ran a hand through his hair, frustrated. "Ella, can we focus on getting this book returned? I'll get it done, okay?"

"No, Marcus, you need to focus on us! We're supposed to be a team here."

"We are a team," Marcus insisted. "But life gets in the way sometimes."

"Life?" Ella echoed, her voice dripping with sarcasm. "What about the fact that you've been so wrapped up in your own stuff that we haven't even gone out for dinner together since—"

"Since when does going out to dinner every week make us a team?" Marcus interrupted.

Ella's eyes flashed with anger. "It shows that you care! That you're invested in our relationship!"

Marcus sighed, leaning back in his chair. "I do care. But it's not just about going out to dinner."

"Then what is it about?" Ella demanded, her voice shaking slightly.

"We need to communicate better," Marcus said softly. "Maybe then we can figure out where this disconnect is coming from."

Ella stared at him for a moment, and then she slammed her hand on the table. "Communicate better? How about you start by being honest with me?"

Marcus winced but held his ground. "I am being honest!"

"Really?" Ella's voice was laced with disbelief. "Then tell me what's really going on."

Marcus looked away, avoiding her gaze. "Nothing. Just work and some other stuff."

Ella leaned forward again, her face close to his. "Other stuff? Like what?"

Marcus hesitated, then shook his head. "It's nothing you need to worry about."

Ella stood up abruptly, knocking over the overdue notice as she did. "You can go," she said coldly. "I don't know what kind of relationship this is anymore."

Marcus watched her leave, feeling a mix of anger and sadness wash over him. He picked up the notice and placed it back on the table, his mind racing with thoughts he couldn't quite put into words.
```

</details>

### Run B (bare)

**Tokens:** prompt=85, gen=448, total=533

**DO NOT violations:** 0

<details><summary>Output B (full)</summary>

```lua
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

**Tokens:** prompt=8192, gen=895, total=9087

**DO NOT violations:** 1
- DO NOT use adverbs to carry emotional weight ("she said angrily"). — emotional adverb attached to a dialogue tag

<details><summary>Output A (full)</summary>

```lua
**The Meeting**

She stood at the edge of the old oak tree, her coat flapping softly against the chill wind. The park was mostly deserted, save for a few stragglers feeding ducks or jogging. She had been here before, always on this same bench, always alone. Today was different; there was someone else.

He approached from the north side of the pond, his footsteps crunching on the fallen leaves. His coat was navy blue, his movements brisk but purposeful. He stopped a few feet away and leaned against the tree trunk beside her.

"Mind if I join you?" he asked, glancing around as if ensuring no one else was nearby.

She shook her head slightly. "Not at all."

He pulled out a small notebook from his pocket and began to jot something down. His pen scratched softly on the paper. She watched him for a moment before turning her gaze back to the pond. The water shimmered, reflecting the light of the setting sun.

"Why are you here so often?" he asked, his voice low and almost reverent.

She hesitated, then shrugged. "It's peaceful. I like watching the ducks."

He nodded slowly, his eyes fixed on a pair of mallards diving for food. "Do you come here for specific reasons?"

"No," she replied. "Just... to escape sometimes." She looked at him, and saw something in his expression that intrigued her—a mix of curiosity and understanding.

He continued writing, occasionally glancing up to meet her eyes. There was an intensity in his gaze that made her feel seen. She shifted slightly on the bench, feeling exposed yet oddly comforted by this stranger's presence.

"I come here too," he said softly. "For different reasons."

She turned to face him fully, surprised. "Really? What do you mean?"

He looked down at his notebook again before meeting her eyes once more. "I write. This is my sanctuary. I find inspiration here, among the ducks and the trees."

Her heart skipped a beat. Writing was something she had always admired but never pursued. She felt a pang of envy mixed with admiration.

"Have you written anything good?" she asked, trying to sound casual.

He laughed softly, a sound that resonated warmly in the stillness of the park. "I hope so," he replied. "But sometimes I wonder."

She nodded thoughtfully. "It's hard, isn't it? Finding the words."

"Yes, and more than just the words." He paused, looking out at the pond again. "It's about capturing something... elusive. Something that others might not see."

They sat in comfortable silence for a few moments, each lost in their own thoughts. The sun dipped lower, casting long shadows across the park.

"Are you working on anything right now?" she asked, hoping to keep him talking.

He shook his head. "Not really. Just exploring ideas. How about you?"

She felt herself hesitating again, unsure how much to share. But there was something in his eyes—a genuine interest that made her want to open up.

"I write too," she confessed quietly. "Sometimes."

His eyes widened slightly, and he looked at her with renewed curiosity. "Really? What do you write about?"

She smiled faintly. "Stories. Fiction. The kind that make you wonder."

He nodded slowly, his expression thoughtful. "There's a beauty in that."

They sat there for another moment, the silence between them filled with unspoken understanding.

"Maybe we could share some ideas sometime," he suggested softly. "See what each other thinks?"

She hesitated, then nodded. "Sure. That sounds nice."

He smiled, his eyes twinkling with something she couldn't quite place. "Great. Maybe I'll see you here again soon."

She watched him stand and walk away, his notebook tucked securely in his pocket. The park seemed different now, brighter somehow. She lingered for a few more minutes before heading home.

As she walked down the path, the details of their conversation replayed in her mind. His words about capturing something elusive... it resonated with her. And then it hit her—the connection between them was not just about writing. It was about finding that elusive thing together, in this peaceful sanctuary among the ducks and the trees.

She quickened her pace, her heart lighter than it had been in a long time.
```

</details>

### Run B (bare)

**Tokens:** prompt=83, gen=642, total=725

**DO NOT violations:** 1
- DO NOT use adverbs to carry emotional weight ("she said angrily"). — emotional adverb attached to a dialogue tag

<details><summary>Output B (full)</summary>

```lua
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
| Total DO NOT violations | 2 | 1 |
| Total tokens | 26578 | 1793 |
| Prompt tokens (injected context cost) | 24576 | 253 |
| Generation tokens | 2002 | 1540 |

### Per-prompt comparison

| Prompt | Violations A | Violations B | Tokens A | Tokens B |
|--------|-------------|-------------|----------|----------|
| Simple: a scene with a clear point of view | 0 | 0 | 8622 | 535 |
| Medium: dialogue that carries subtext | 1 | 0 | 8869 | 533 |
| Complex: a scene that turns | 1 | 1 | 9087 | 725 |

### Verdict

**FAIL** — The pattern pack did not reduce violations (A: 2, B: 1). The pack may need refinement or the prompts may not exercise the patterns the pack covers.

### Notes

- Violations are detected by heuristic pattern matching against DO NOT rules extracted from the pack. False positives and false negatives are possible.
- Ground truth (running in the real environment for this domain) was not performed in this A/B run. The lexicon-development SKILL.md §3 requires ground-truth testing for full validation; this A/B is the first step.
- Token counts are measured from Ollama API response metadata (prompt_eval_count, eval_count).
- Pack injection adds 39834 chars (9959 tokens approx) to the prompt context.
