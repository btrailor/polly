# A/B Validation: creative-prose Pack

**Date:** 2026-08-10
**Model:** qwen2.5-coder:32b (local Ollama, localhost:11434)
**Pack:** creative-prose 1.0.0 (41425 chars, 7 entries)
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

**Tokens:** prompt=8192, gen=399, total=8591

**DO NOT violations:** 0

<details><summary>Output A (full)</summary>

```
She pushed open the door, her heart pounding with anticipation. The room should have looked familiar—like it always did. Rows of bookshelves lined the walls, each section meticulously organized by genre and author. Sunlight filtered through the high windows, casting a warm glow over the place she had called home for years.

But something was off. The sunlight seemed dimmer than usual, the air heavier with silence. Her eyes scanned the room, and that's when she noticed it—a single bookshelf stood askew, its contents spilled out in disarray on the floor. Panic surged through her as she moved closer, her breath growing shallow.

The books were familiar, but something about their arrangement was wrong. She picked one up, the leather cover worn smooth from countless readings. The pages inside seemed fine, but there was a faint, unfamiliar scent lingering around it—a hint of mold or dampness that shouldn't be here. Her gaze darted to another shelf, and then another.

Her hands trembled as she touched the spines, feeling for any signs of change. Everything appeared normal at first glance, until she reached the bottom row. There, nestled between two familiar titles, was a book she had never seen before—a leather-bound journal with an ornate gold clasp. She hesitated, then opened it gingerly.

The ink was faded, but she could make out words that didn't belong to anyone she knew. Names and dates scribbled in hurried handwriting, places she had never heard of. The journal's contents were foreign, alien, almost threatening. Her fingers trembled as she closed the book, her heart racing with a mix of fear and curiosity.

She turned, intending to leave, but something held her back. A sense that this was only the beginning, that there were more secrets hidden in plain sight. She took a deep breath, her mind racing with questions, and walked further into the room, each step echoing ominously off the walls.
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

**Tokens:** prompt=8192, gen=526, total=8718

**DO NOT violations:** 0

<details><summary>Output A (full)</summary>

```
She slammed her coffee mug down on the table, steam rising in angry clouds. "Why do you always have to be right? You're never wrong!"

He raised an eyebrow, his eyes narrowing behind his glasses. "And you are? Because you're so perfect?"

Her face flushed with indignation. "Of course not! I'm just tired of your constant need to prove yourself."

"I'm proving myself to who?" He leaned back in his chair, arms crossed.

"To everyone," she spat. "You're always trying to show off or impress someone. It's exhausting."

He laughed, a sound that grated on her nerves. "Impress someone? Are you kidding me? I just want to do my job well and not be a burden."

She shook her head, frustration mounting. "It's more than that. You're always looking for validation from others. Like you need it or something."

He leaned forward, his voice low. "And you don't? You're always checking in with your friends, asking what they think about everything."

"That's not the same," she said through gritted teeth. "I value their opinions because I care about them. It's different from needing to prove yourself all the time."

He leaned back again, a mocking smile playing on his lips. "Oh? So you never have moments when you want someone to say, 'Good job'? You don't feel accomplished after doing something well?"

Her hands balled into fists. "It's not the same! I'm not trying to get validation from everyone around me. I just want you to stop acting like you need it."

He stood up abruptly, his chair scraping against the floor. "And maybe if you stopped criticizing everything and started supporting me, things would be different!"

She pushed back her chair and rose as well, matching his height. "Supporting you? You think I don't support you? I do! But your constant need to prove yourself is wearing me down."

He sneered. "Prove myself? I'm not the one who needs to constantly remind everyone how great she is!"

Her eyes blazed with fury. "I am not reminding anyone of anything! It's just that—"

"Enough!" He cut her off, his voice rising. "This conversation is pointless. You always have to be right."

She stared at him, her heart pounding in her chest. "Fine," she said through clenched teeth. "Have it your way."

With a final glare, she turned on her heel and stormed out of the room, leaving him alone with his thoughts.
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
- DO NOT reach for a stock comparison or phrase where a concrete detail would do. — stock comparison or phrase

<details><summary>Output A (full)</summary>

```
**The Garden**

Sarah stepped into her grandmother’s garden, a place where time seemed to slow down. The air was heavy with the scent of jasmine and old earth, and she could hear the distant hum of a lawnmower from the neighbor's property. The garden was a sprawling expanse of flowers and greenery, but Sarah had always been drawn to the small stone bench tucked beneath the oak tree.

She sat down, feeling the cool stone against her back. The oak loomed above her, its leaves rustling softly in the breeze. Her grandmother’s old gardening gloves lay scattered nearby, a reminder that she was rarely alone here anymore. The garden had always been their sanctuary, but lately, it felt more like a relic of another time.

Sarah reached for the leather-bound journal in her bag and opened it to a blank page. She began to write, her pen scratching across the paper. Each word brought back memories of summer afternoons spent here, reading aloud and sharing secrets. The garden was where they had built their bond, and now it felt like a testament to what she’d lost.

As she wrote, she noticed something odd about the bench. It wobbled slightly when she shifted her weight, something she hadn’t noticed before. She pushed down on the armrests to steady it, but it continued to move. The wood looked solid enough, but there was an unsettling give to it that made her uneasy.

Her grandmother had always been meticulous with this garden, and nothing here would have been left to chance or neglect. Sarah traced the edges of the bench, feeling the rough texture of the weathered wood. Her fingers caught on a small crack near one of the legs. She examined it closely, tracing its path along the underside of the bench.

Just as she was about to stand up and leave, something caught her eye in the grass at her feet. A thin piece of rope, nearly invisible against the green blades, lay coiled just beyond reach. Sarah picked it up, feeling a chill run down her spine. The rope looked old, frayed at the edges, but still sturdy enough to hold weight.

She brought the rope closer and saw a small knot tied in one end. Her heart pounded in her chest as she realized what this meant. She had noticed the wobble, the crack, the thin piece of rope—none of these were accidents. Someone had deliberately made the bench unstable.

Sarah’s mind raced with possibilities. Who would do something like this? Why? Her grandmother was frail now, and any misstep could be disastrous. The thought of her falling from that bench sent a wave of panic through Sarah.

With trembling hands, she untangled the rope and hid it under a nearby bush. She checked the bench one more time, feeling around the joints and cracks. It wobbled less now, but not completely still. She needed to tell someone about this—now.

Sarah’s phone buzzed in her pocket. It was a text from her brother, asking if she wanted to meet for dinner later. For a moment, she considered canceling, but then she decided against it. She couldn’t solve all the problems of the garden tonight.

As she stood up, about to leave, something else caught her eye—a small, faded photograph tucked behind one of the bench’s armrests. Sarah pulled it out and examined it closely. It was an old picture of her grandmother with a younger man, both laughing and looking happy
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

## Prompt 4: Unequal interior depth: two people, one seen from inside

### Prompt

```
Write a scene (about 300 words) in which two people meet. The scene should be told entirely from inside ONE of them — the other person is only ever seen from outside, through the first person's eyes. Give the first person rich, specific private thoughts. Leave the other person opaque: we should not know what they are thinking. Do not explain either person's feelings directly; show them through what they do and notice.
```

### Run A (with pack)

**Tokens:** prompt=8192, gen=475, total=8667

**DO NOT violations:** 0

<details><summary>Output A (full)</summary>

```
### The Meeting

The door creaked open, a sound that sent my heart leaping into my throat. I hadn't seen her in almost two years, and here she was—standing just inside the narrow entryway, framed by the dim light of the hallway.

Her silhouette was unmistakable: tall, with broad shoulders that seemed to hold up the weight of the world on their own. She moved slowly, almost deliberately, as if each step were a carefully measured decision. Her hand reached out for the handle of her bag, fingers fumbling slightly before she grasped it tightly. 

I watched her profile, the curve of her cheekbones sharp against the pale light. A single strand of hair had fallen from its bun, catching in the corner of her eye. She blinked, and I saw a flash of something—something that flickered away as quickly as it appeared.

She turned towards me, and I felt an overwhelming surge of anticipation mixed with dread. Her movements were stiff, almost robotic, like she was working through a series of programmed actions. The light caught the edge of her lip, and I wondered if she would smile, or if that too was another mask she'd worn over time.

She stopped in front of me, the air between us heavy with unspoken words. Her eyes met mine, but I couldn't read anything there—not joy, not sorrow, not even recognition. They were pools of mystery, reflecting nothing back to me.

The silence stretched, each second an eternity. I wanted to reach out, to touch her cheek, to feel the texture of her skin under my fingers. But I stood still, rooted to the spot, as if afraid that any movement might shatter this fragile moment.

She opened her mouth, and I braced myself for whatever words she would say. They came out in a soft murmur, barely audible: "Hi."

The word echoed through my mind, each syllable carrying a weight of its own. "Hi," it repeated, over and over again, each time with a different meaning.

And then, just as quickly as she had appeared, she turned and walked away, the door closing behind her with a soft thud. The hallway returned to its usual quiet, but I stood there, her image lingering in my mind like a ghostly echo of something that once was.
```

</details>

### Run B (bare)

**Tokens:** prompt=118, gen=480, total=598

**DO NOT violations:** 0

<details><summary>Output B (full)</summary>

```
The dim glow of the streetlamp cast long shadows across the alleyway, each flicker sending a series of disjointed images dancing on the cobblestones. My breath misted in front of my face like tiny, ephemeral spirits, disappearing into the night air before I could fully appreciate them. The silence was almost palpable, broken only by the occasional rustle of leaves or a distant car horn.

From afar, I noticed her first—a silhouette against the backdrop of an old brick wall. Her movements were graceful yet purposeful, each step deliberate and sure-footed. She wore a dark, form-fitting coat that seemed to hug her frame like a second skin, its texture almost liquid in the moonlight. Her head was tilted slightly downward, as if she were scanning the ground for something specific.

My heart began to race, an unfamiliar fluttering sensation that I couldn't quite place. Was it anticipation? Nervousness? Or maybe just plain curiosity about this mysterious figure who seemed to embody both strength and vulnerability at once?

As she approached closer, her form resolved into more defined details: the sleek line of her jawline, the way her hair, dark as midnight, cascaded in loose waves down her back. Each inch of ground she covered brought with it an inexplicable tension, like a thread being pulled taut until I feared it might snap.

She reached out a hand to steady herself against the wall, her fingers brushing against a patch of damp moss that clung stubbornly to the brick. The light caught a glint on something small she wore—a necklace? A locket? Whatever it was, it seemed to hold a piece of her soul, reflecting back the shadows and lights of this alleyway in a way that spoke of secrets untold.

Her eyes, hidden behind dark lashes, flickered upward briefly, catching mine. In that instant, something passed between us—a shared moment of recognition or perhaps a fleeting acknowledgment of our mutual presence in this narrow space. And then she was gone, her footsteps echoing softly away down the alley as if she had never been there at all.

I stood rooted to the spot, my mind racing with images and questions that seemed to swirl around me like the leaves carried by the breeze. What was it about her that captured me so? Who was this woman who moved through the night with such confidence, leaving behind only
```

</details>

## Prompt 5: Subtext that is not explained: an argument about something else

### Prompt

```
Write a scene (about 350 words) of two people talking. They are arguing about a practical matter — a missing item, a late meeting — but the real subject is something they will not name. The reader should be able to feel the real subject without it ever being stated. Do not have either character explain what they actually mean, and do not have the narrator comment on the subtext. The two characters should sound like different people.
```

### Run A (with pack)

**Tokens:** prompt=8192, gen=550, total=8742

**DO NOT violations:** 1
- DO NOT use adverbs to carry emotional weight ("she said angrily"). — emotional adverb attached to a dialogue tag

<details><summary>Output A (full)</summary>

```
---

**The Library**

Sarah stood by the window, her arms crossed tightly over her chest. Outside, the rain drummed against the glass in a rhythmic, relentless beat. James leaned against the opposite wall, his shoulders slumped slightly as he stared at her with a mix of frustration and something else she couldn't quite place.

"You said you’d have it here by now," James said, his voice tinged with impatience.

Sarah's eyes narrowed. "I did say that, didn’t I? But you know how these things can slip through the cracks."

James’s lips curled into a tight line. "Yes, I do. And I’m tired of picking up your slack."

The room seemed to shrink around them, the sound of the rain amplifying every word they exchanged.

Sarah sighed and rubbed her temples. "Look, it's not like I’m trying to avoid doing my part. It’s just that—"

"Just what?" James demanded, interrupting her. "You have a deadline, Sarah. This isn’t about you; it’s about the whole project."

She felt a sharp sting of defensiveness. "The project is going well. We’re making progress."

James stepped closer, his gaze intense. "Making progress means following through with your commitments. And you’ve failed to do that this time."

Sarah’s jaw clenched as she tried to maintain her composure. "I know that. I’m not trying to make excuses, but—"

"But what?" James pressed on, his voice rising slightly.

She took a deep breath, feeling the weight of their conversation pressing down on her. "Fine," Sarah said, her voice low and measured. "Maybe it’s because... I need more time with my family."

James’s expression softened for a moment, but then he shook his head. "That’s not an excuse, Sarah. You’ve had plenty of opportunities to balance work and home life."

Sarah’s eyes flashed with anger. "And you? How many times have you pushed your own kids aside to work late?"

James’s face darkened. "My priorities are different from yours. I can’t afford the luxury of not being here for my family, but I also understand the importance of meeting deadlines."

The tension in the air was palpable, a thick fog that neither wanted to breathe in or out. Sarah felt her resolve weakening. "You don’t get it," she said softly.

James’s eyes met hers, and there was something in his gaze—a hint of regret, perhaps, or maybe just exhaustion. "Maybe not," he admitted. "But I do know that we need to find a way to make this work for both of us."

Sarah sighed
```

</details>

### Run B (bare)

**Tokens:** prompt=120, gen=538, total=658

**DO NOT violations:** 1
- DO NOT use adverbs to carry emotional weight ("she said angrily"). — emotional adverb attached to a dialogue tag

<details><summary>Output B (full)</summary>

```
The kitchen of the small apartment was unusually quiet, save for the clinking of pots and the occasional murmur of a news broadcast from the nearby TV. Sarah stood by the open refrigerator door, her arms crossed tightly over her chest, while Tom leaned against the counter, one hand propped on his hip.

"Tom," Sarah began, her voice laced with frustration, "where is my coffee mug? I had it here last night."

Tom glanced up from where he was rummaging through a drawer, a frown tugging at the corner of his mouth. "Sarah, I don't know. Maybe you left it somewhere else?"

"It's not anywhere else," Sarah insisted, her patience wearing thin. She slammed the refrigerator door shut with more force than necessary, causing the milk bottle inside to rattle. "I always put it here."

Tom sighed and straightened up, his eyes locking onto hers for a moment before he looked away. "Look, I've been busy all day trying to finish this report. Maybe you just misplaced it somewhere."

Sarah's jaw tightened as she took a deep breath, her tone shifting from frustration to something more dangerous. "Misplaced? Tom, we have the same routine. It always goes here. You know that."

Tom let out a resigned sigh, his hands fidgeting with the edges of his shirt. "Yeah, I do. Maybe I can help you look for it later?"

Sarah’s eyes narrowed as she stepped closer to him, her voice dropping to a low, threatening tone. "Later? It's not about finding a mug, Tom. It's about where your head is."

Tom winced, his expression pained and defensive. "I know I've been distracted lately. Work has just been crazy. But it'll calm down soon."

Sarah’s grip on the counter tightened as she leaned in, her voice barely above a whisper. "Crazy? You act like everything else doesn't matter. It's not just my mug; it's everything, Tom. Everything that we have."

Tom stepped back, his hands raised slightly in surrender. "I get it, okay? I'm working on it. Just give me some time."

Sarah's eyes flickered with a mix of anger and hurt as she pushed away from the counter, her shoulders slumping in defeat. She turned towards the door, but paused before leaving, glancing back at Tom with a heavy heart.

"Next time, just remember," she said softly, "we're not alone here."

With that, Sarah left the kitchen, the silence following her out of the room, as heavy and unresolved as their conversation.
```

</details>

## Prompt 6: A scene that changes: something is settled and then is not

### Prompt

```
Write a scene (about 350 words) in which an agreement is reached between two people and then, for a reason that emerges rather than being forced, that agreement does not hold. The change must come out of what the characters do, not out of a twist. End the scene without a moral and without anyone explaining what it meant.
```

### Run A (with pack)

**Tokens:** prompt=8192, gen=550, total=8742

**DO NOT violations:** 0

<details><summary>Output A (full)</summary>

```
She sat across from him at the small kitchen table, the morning light filtering through the curtains casting long shadows. They'd been here before, hashing over the same things, but today felt different—more hopeful.

"I can do it," she said, her voice steady despite the tremor in her hands. "I'll take on more shifts at the clinic. I promise."

He looked up from his coffee cup, meeting her gaze. The tension that had been a constant presence between them seemed to ease. "Really? You're sure?"

"Yes, really." She nodded, feeling a mix of determination and fear. "It's not easy, but I can manage it."

He leaned forward, placing his hands on the table. "Alright then. No more arguing about this. We'll figure it out together."

She smiled, relief washing over her. The weight of their disagreement lifted, replaced by a sense of unity.

Later that afternoon, she arrived at the clinic early, ready to start her first extended shift. The air was buzzing with activity—nurses rushing between rooms, patients waiting in the lobby. She took a deep breath and walked towards her station, determined to prove herself.

As she began her tasks, her mind wandered to their conversation that morning. He had seemed so convinced, so willing to trust her. Maybe they really could figure it out together.

Midway through the shift, an emergency call came in—a young woman with severe bleeding needed immediate attention. She sprang into action, assessing the patient and preparing for surgery. The adrenaline rush was familiar yet exhilarating.

Just as she was making final preparations, another nurse approached her urgently. "The doctor's on the phone for you," she whispered.

Her heart sank. They had agreed to handle everything together, but this wasn't something she could manage alone. She hesitated, torn between duty and need.

The phone rang insistently. She picked it up, her voice shaky. "Yes?"

"Are you there? We need more hands in the ER," came his voice through the line. Panic surged as she realized he was at the clinic too.

"We're swamped here," she said, trying to sound calm. "I'm doing everything I can."

"I know," he replied, his tone urgent. "But we need you there. Now."

She looked around, assessing her options. The emergency room was a chaotic scene of life and death. She knew she couldn't just leave—her patients needed her.

The decision came in a flash—a moment of clarity amidst the chaos. She turned to the nurse. "I'll be right back," she said, then sprinted towards the ER.

When she arrived, he saw her face and understood.
```

</details>

### Run B (bare)

**Tokens:** prompt=99, gen=482, total=581

**DO NOT violations:** 1
- DO NOT use adverbs to carry emotional weight ("she said angrily"). — emotional adverb attached to a dialogue tag

<details><summary>Output B (full)</summary>

```
The dim light from the streetlamp cast long shadows across the narrow alleyway as Sarah and Mark stood face to face, their breaths mingling in the cold night air. They had been arguing for hours about the future of their business, a small bakery they had started together years ago.

"Sarah," Mark began, his voice steady but tinged with weariness, "we need to sell this place. The rent is too high, and we can't afford it anymore."

Sarah's eyes flashed, but she nodded. "Fine. But you have to promise me one thing: whoever gets the bakery will keep everything as it is. The recipes, the decorations, even the old wooden counter in the front—nothing changes."

Mark sighed, running a hand through his hair. "I promise," he said, and they shook hands on it.

The agreement was made, sealed with a handshake under the watchful eye of the streetlight. A few days later, Mark sold the bakery to a local investor who had promised to preserve its character. The transfer went smoothly, and everything seemed to be going according to plan.

Months passed, and Sarah would occasionally visit the bakery on her way home from work, watching as it slowly transformed under new ownership. The owner was meticulous about keeping everything true to Mark's vision. Until one day, she walked in and spotted a new display case filled with gourmet pastries that looked nothing like what they had offered before.

Curious, Sarah approached the counter where the new manager stood, flipping through recipes. "Excuse me," she said politely, "these are lovely, but why aren't you using our old recipes?"

The manager smiled, turning to face her. "Oh, Ms. Johnson? We've received some fantastic feedback on these new items. They're a bit more upscale, perfect for the neighborhood now."

Sarah's heart tightened. She had always prided herself on their unique flavors and handcrafted approach. The bakery was no longer hers in name, but it wasn't hers in spirit either.

She turned to leave, feeling a mix of sadness and resignation wash over her. As she stepped out into the alleyway once more, the streetlight flickered, casting an unsettling glow across the ground. Sarah walked away, unsure what the future held for a place that had been a cornerstone of their dreams but now felt like a stranger's territory.
```

</details>

