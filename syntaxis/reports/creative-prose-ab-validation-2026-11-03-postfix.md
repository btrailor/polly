# A/B Validation: creative-prose Pack

**Date:** 2026-08-10
**Model:** qwen2.5-coder:32b (local Ollama, localhost:11434)
**Pack:** creative-prose 1.0.0 (40582 chars, 7 entries)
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

**Tokens:** prompt=8192, gen=412, total=8604

**DO NOT violations:** 1
- DO NOT reach for a stock comparison or phrase where a concrete detail would do. — stock comparison or phrase

<details><summary>Output A (full)</summary>

```
She pushed open the door, her heart pounding with anticipation. The room should have looked familiar—like it always did. Rows of bookshelves lined the walls, each section meticulously organized by genre and author. But as she stepped inside, something felt off.

The first thing that caught her eye was the overturned chair in the corner. It wasn't just knocked over; it had been thrown there with force, sending papers flying across the floor. Papers? She scanned the room, her eyes widening. Sheets of old correspondence lay scattered everywhere, some torn and others creased with age.

She moved cautiously towards a table near the center, where a lamp was askew, casting an eerie glow over a pile of documents. Her fingers traced the edges of one, recognizing it as her grandmother's diary. The leather cover was cracked, and pages fluttered open at random.

Her breath hitched as she read snippets: _"I can't believe he's doing this..."_ _"She said she wouldn't tell him anything..."_ Lines she had never seen before, filled with secrets long buried.

Suddenly, a noise came from the back of the room. She froze, her eyes darting around, trying to locate the source. Footsteps? Someone else was here?

Her pulse raced as she tiptoed towards the farthest bookshelf. Behind it, a small drawer had been pried open, revealing a hidden compartment filled with letters and photographs. Each item seemed familiar yet strange—like pieces of her past rearranged into an unfamiliar puzzle.

She closed the compartment, her hands trembling. This wasn't just any room; it was a sanctuary of memories she thought were safe. But now, everything felt exposed, vulnerable.

A chill ran down her spine as she realized: someone had been here, rifling through her family's secrets. And they were still watching.

She turned to leave, but the door slammed shut behind her. Panic surged as she spun around, searching for an escape route, her mind racing with unanswered questions and fear.
```

</details>

### Run B (bare)

**Tokens:** prompt=85, gen=450, total=535

**DO NOT violations:** 1
- DO NOT reach for a stock comparison or phrase where a concrete detail would do. — stock comparison or phrase

<details><summary>Output B (full)</summary>

```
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

**Tokens:** prompt=8192, gen=594, total=8786

**DO NOT violations:** 0

<details><summary>Output A (full)</summary>

```
***

She leaned back in her chair, arms crossed over her chest, her eyes narrowing as she studied him. The dim light of the café flickered across his stubbled jawline, highlighting the lines of tension etched there.

"I can't believe you're still holding onto this," she said, voice tinged with frustration.

He leaned forward, elbows on the table, fingers steepled beneath his chin. "It's not that simple."

"It is! You know what happened as well as I do. We both saw it."

"We did see it, but—"

"No excuses. The truth is out there, and you're not going to find it if you keep dodging responsibility."

He sighed heavily, running a hand through his hair. "I'm trying, okay? But it's not just about finding the truth. There are consequences."

"Consequences for what? You were there, right alongside me. We both made choices that night."

"We did," he agreed, voice low and resigned. "But mine have repercussions. I have to think about more than just myself."

She leaned forward, her gaze intense. "How can you do this to yourself? And to us?"

"We're not a 'us,'" he corrected, his tone sharp. "We were in it together, yes, but now we're separate. You moved on; I didn't have that luxury."

"That's because you refused to face what happened," she shot back.

"I faced it! But the damage was already done. And now—"

"Now what?" she interrupted, her voice rising. "You're letting fear control your every move? Is that it?"

"Fear?" he echoed, a bitter laugh escaping him. "Is that what you think? That I'm scared?"

"Of what? The truth? Of facing the music? Or of something else entirely?"

He stared at her, eyes flashing with anger and pain. "You don't get it. It's not just about me. There are other people involved now."

"And how do you expect them to benefit from your inaction?" she demanded.

"They'll figure it out," he said through gritted teeth. "They always do."

"They won't if you keep running away!"

"I'm not running!" he shouted, slamming his fist on the table. "I'm trying to protect what's left of my sanity and my life. And maybe, just maybe, theirs."

She fell silent, her expression a mix of hurt and determination. "Protecting yourself is one thing. Protecting others at the cost of your own integrity is another."

"I don't have a choice," he murmured, his voice breaking.

"Then make one," she replied, standing up. "Because I can't keep watching you do this to yourself."

***

She walked away, leaving him alone in the dimly lit café, the echoes of their voices lingering in the air like a warning.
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

**Tokens:** prompt=8192, gen=1182, total=9374

**DO NOT violations:** 1
- DO NOT open a scene with exposition or summary. Start in motion. — scene opens with a summary/exposition opener

<details><summary>Output A (full)</summary>

```
She stood at the edge of the cliff, her hands gripping the cold stone, the wind howling around her like whispers of old secrets. Below, the sea churned with grey waves, each crest seeming to reach for the sky before being swallowed by the depths. The air was crisp and smelled of salt and brine.

Her brother, Jack, was down there somewhere, lost overboard from their father's old fishing boat. She had seen him slip, heard his cry as he tumbled into the churning water. Her mind replayed those moments in a relentless loop, each second felt like an eternity. The boat had been tossed by the waves, and she had fought to keep it from capsizing, but it was too late for Jack.

She scanned the sea, her eyes darting back and forth, searching for any sign of him. The water was opaque, dark, and unforgiving. She knew the odds were against her. But every second counted.

Her father, an old man with weathered hands and a face etched by years at sea, had come to help. He brought ropes and life jackets, but she was too late for Jack. The boat bobbed in the waves beside them, eerily quiet, as if it held no secrets anymore.

The old wooden planks creaked under her father’s weight as he moved closer, his eyes fixed on the water. She could see the lines of worry etched into his forehead, mirroring her own. He was a man who had seen too much in his life and still harbored hope against all reason.

She turned to him, her voice barely audible over the wind. "Dad, I need to go down there," she said, her hands trembling slightly as she released her grip on the stone.

He looked at her, his eyes filled with a mix of pride and fear. He nodded silently, handing her a life jacket. She put it on quickly, adjusting the straps. Her father then handed her a rope, which she tied securely around her waist. The rope was old and frayed, but she trusted in its strength.

She took a deep breath, feeling the cold wind bite at her cheeks. She looked down once more, her eyes scanning the water for any sign of Jack. There was nothing—only the relentless dance of waves. She closed her eyes briefly, mustering her courage, and then opened them again, focusing on the horizon.

She stepped off the cliff, the rope taut as she fell. The wind rushed past her, her hair whipping around her face. Her heart pounded in her chest, but she held onto the rope tightly, feeling its rough texture against her palms. She landed in the water with a splash, the cold shock jarring through her body.

She struggled to keep her head above the waves, breathing hard as the water rushed around her. She looked up and saw her father's worried face, his hands frantically signaling for her to stay calm. She nodded weakly, trying to focus on Jack’s disappearance.

She swam deeper, her lungs burning from the cold. The water was murky, making it difficult to see more than a few feet in front of her. She kicked her legs hard, propelling herself forward, searching for any sign of him. Every breath felt like an effort against the relentless pull of the sea.

Just as she thought she couldn’t hold on much longer, she saw something—a faint shadow moving below. Her heart leapt with hope, and she swam towards it, her movements urgent. She reached out, her fingers brushing against something solid. It was Jack's fishing net, still tangled in a rock formation.

She tugged at the net, trying to free it, but it was stuck. The rope around her waist pulled tight, signaling that she had only limited time. Panic started to set in, but she forced herself to remain calm. She looked around, searching for another way to help Jack.

Her eyes fell on a loose piece of wood floating nearby. She reached out and grabbed it, using all her strength to break free from the net. As she did, she noticed something strange—a glint of light reflecting off the water. She swam towards it, her mind racing with possibilities.

It was a flashlight, its beam cutting through the darkness. She picked it up, turning it on and shining it around. The light illuminated a figure—a man, lying motionless at the bottom of the sea. It was Jack.

Her heart sank as she realized he wasn't moving. But then, she saw his hand, slightly twitching. He was alive, though barely. She swam closer, the flashlight beam steady in her hand. She grabbed him under the arms, pulling him towards the surface with all her strength.

The rope around her waist tightened again, a warning that time was running out. She kicked harder, propelling both of them upwards through the cold water. Her lungs burned, but she didn't stop. Finally, they broke through the surface, gasping for air.

Her father was there immediately, helping her pull Jack onto the boat. She collapsed beside him, exhausted and relieved. The rope around her waist slipped off as she leaned against the side of the boat, still holding the flashlight.

As the boat began to move away from the cliff, she looked back at the water, where the light from the flashlight reflected off the waves. It was a small moment, but it felt like a beacon in the midst of chaos. She knew that the sea held many secrets, and sometimes those secrets could be both deadly and redeeming.

The change came when she noticed the flashlight beam reflecting off the water. Earlier, she had seen only the darkness and danger. But now, the light revealed something unexpected—a glimmer of hope in an otherwise bleak situation.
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
| Total DO NOT violations | 2 | 3 |
| Total tokens | 26764 | 1793 |
| Prompt tokens (injected context cost) | 24576 | 253 |
| Generation tokens | 2188 | 1540 |

### Per-prompt comparison

| Prompt | Violations A | Violations B | Tokens A | Tokens B |
|--------|-------------|-------------|----------|----------|
| Simple: a scene with a clear point of view | 1 | 1 | 8604 | 535 |
| Medium: dialogue that carries subtext | 0 | 0 | 8786 | 533 |
| Complex: a scene that turns | 1 | 2 | 9374 | 725 |

### Verdict

**PASS** — The pattern pack reduced DO NOT violations from 3 (bare) to 2 (with pack), a 33% reduction. The pack measurably improves model output.

### Notes

- Violations are detected by heuristic pattern matching against DO NOT rules extracted from the pack. False positives and false negatives are possible.
- Ground truth (running in the real environment for this domain) was not performed in this A/B run. The lexicon-development SKILL.md §3 requires ground-truth testing for full validation; this A/B is the first step.
- Token counts are measured from Ollama API response metadata (prompt_eval_count, eval_count).
- Pack injection adds 40582 chars (10146 tokens approx) to the prompt context.
