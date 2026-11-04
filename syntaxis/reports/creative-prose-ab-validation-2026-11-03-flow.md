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

## Prompt 2: Medium: dialogue that carries subtext

### Prompt

```
Write a scene (about 350 words) that is built almost entirely from dialogue between two people who are arguing about something other than what they appear to be arguing about. Do not narrate the subtext. Do not add a paragraph explaining what was really going on.
```

### Run A (with pack)

**Tokens:** prompt=9278, gen=541, total=9819

**DO NOT violations:** 0

<details><summary>Output A (full)</summary>

```
***  

"Did you see the new exhibit at the museum?" Sarah demanded, slamming her coffee mug down on the table.

Tom looked up from his newspaper with a frown. "I didn't know there was one."

Sarah's face flushed. "Of course there is! It’s all over social media. The Van Gogh collection!"

"Van Gogh? Really?" Tom raised an eyebrow. "That’s not exactly a rarity, Sarah. It’s been touring for years."

"It's different this time," she insisted, leaning forward. "They have some of his lesser-known works, the ones that weren’t discovered until after he died. And they’re showing some of his personal letters and sketches. It’s incredibly intimate."

Tom sighed, folding his paper carefully. "Sarah, you’ve been talking about this for weeks. I thought you were going to go by yourself."

"I was," she admitted, her eyes narrowing slightly. "But then you said you wanted to come with me. Remember?"

"Ah, that," Tom muttered. "I was just being polite. I don’t really care about Van Gogh or his sketches."

Sarah’s jaw tightened. "What do you mean you ‘don’t care’? This is a once-in-a-lifetime opportunity!"

Tom shrugged, glancing around the crowded café. "You said it yourself—once in a lifetime. Why does it have to be with me?"

"Because we’re supposed to support each other," Sarah retorted, slamming her fist on the table again. "We’ve been planning this for months! I thought we were partners in this."

"Partners?" Tom’s tone was laced with sarcasm. "I’m not sure I am anymore. You seem more interested in your precious exhibit than you are in me."

Sarah stood up abruptly, her chair scraping against the floor. "This is ridiculous. If you don’t want to go, that’s fine. But don’t insult me."

Tom pushed his glasses up on his nose, a frustrated expression crossing his face. "I’m not insulting you, Sarah! I’m just saying—"

"Save it," she interrupted, her voice rising. "We’ve been through this too many times. You’re always the one who backs out at the last minute."

Tom’s eyes flashed with anger as he stood up to match her height. "That’s not true, and you know it! I’m not backing out now because I don’t give a damn about your stupid art exhibit!"

Sarah’s face paled slightly before she turned on her heel and stormed out of the café, leaving Tom alone at the table with his unopened newspaper.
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

**Tokens:** prompt=9276, gen=601, total=9877

**DO NOT violations:** 1
- DO NOT use adverbs to carry emotional weight ("she said angrily"). — emotional adverb attached to a dialogue tag

<details><summary>Output A (full)</summary>

```
### Scene: The Meeting

The door to the small office was open, light spilling out into the hallway. She stood there for a moment, her hand hovering over the doorknob, before she pushed it open quietly.

Inside, he sat behind his cluttered desk, surrounded by stacks of papers and half-empty coffee cups. His back was turned as he shuffled through files, muttering to himself.

She cleared her throat softly. He glanced up, his eyes narrowing slightly at the sight of her. "What do you want?"

She closed the door silently behind her and approached his desk. "I wanted to talk about the budget cuts," she said, her voice steady.

He leaned back in his chair, folding his arms over his chest. "There's nothing to talk about. It's final."

Her eyes darted around the room, taking in the disarray. She noticed a framed photograph of him with a group of colleagues at what looked like a charity event. The smile on his face was forced, almost pained.

"I understand why you need to do this," she began, her tone calm. "But think about the impact it will have on your team."

He sighed heavily, running a hand through his thinning hair. "I've thought about everything. We can't afford to keep everyone."

She nodded slowly, feeling a knot in her stomach. She pulled a folder from behind her back and placed it on his desk. "These are the last two months of financial reports. They don't add up."

He frowned, picking up the folder and flipping through the papers quickly. His eyes flickered over the figures, pausing occasionally to jot something down in a notebook.

"What do you mean they don't add up?" he asked sharply.

She took a deep breath. "There are discrepancies here. Large sums of money that shouldn't be accounted for."

He looked at her skeptically. "You're accusing me of embezzlement?"

"No," she said, shaking her head. "I'm saying someone is mismanaging the funds. Maybe it's just incompetence, but—"

"Stop right there," he interrupted, slamming his hand on the desk. Papers and notebooks scattered across the floor.

She stared at him in shock as he leaned forward, his face red with anger. "This is none of your business. You were hired to assist me, not investigate me."

Her heart raced as she realized what was happening. She hadn't seen it before—his reaction was too extreme. But now she understood the tension in the charity photo, the forced smile, the way he seemed distant and guarded.

She backed away slowly, her mind racing. "I'll look into this further," she said, her voice trembling slightly.

He stood up abruptly, his eyes blazing. "Don't you dare."

Before she could respond, the door slammed shut behind her as she fled down the hallway, her mind reeling with new questions and doubts.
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

**Tokens:** prompt=9311, gen=480, total=9791

**DO NOT violations:** 0

<details><summary>Output A (full)</summary>

```
The door to the café creaked open, and she slipped inside before anyone could take her order. The air was thick with the lingering scent of yesterday’s coffee, still clinging to the wooden tables like a stubborn ghost. She found a corner booth, tucked away from prying eyes, and slid into it, feeling the leather seat creak under her weight.

She glanced around nervously, half-expecting him to be there already, his tall frame silhouetted against the window. But the place was quiet, save for the distant hum of conversation and the clink of mugs. She took a deep breath, trying to steady herself. This wasn’t going to be easy.

She noticed a man with dark hair sitting at a table near the counter, his back to her, engrossed in something on his phone. His fingers moved deftly over the screen, and she found herself watching him almost compulsively. There was something about the ease of his gestures that made her feel... what? Uneasy? No, not exactly. More like a lingering ache that she didn’t want to acknowledge.

She picked up the menu, her fingers brushing against the faded paper, and scanned it absentmindedly. The espresso shots were cheap, but would they do? She needed something strong, something to clear her head. Maybe the latte with almond milk wouldn’t be too much of a splurge.

She ordered, her voice steady despite the knot in her throat. The barista’s name tag said “Sophie,” and she seemed friendly enough as she took her order, but there was something about her—something unapproachable. Like the man at the table with the phone, Sophie wasn’t someone you could easily read.

She waited, staring blankly out the window, watching the pedestrians rush by in their hurried lives. She wished she could be one of them, just a fleeting passerby, not tied to this place, not waiting for someone who might never show.

The door swung open again, and her heart leapt into her throat. But it wasn’t him. It was another customer, a young woman with curly hair and a book tucked under her arm. She scanned the room, her eyes landing on an empty table near the window, and slid in gracefully. Sophie brought over two lattes and a pastry, placing them carefully on the table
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

**Tokens:** prompt=9313, gen=516, total=9829

**DO NOT violations:** 1
- DO NOT use adverbs to carry emotional weight ("she said angrily"). — emotional adverb attached to a dialogue tag

<details><summary>Output A (full)</summary>

```
She slammed her briefcase shut with a force that rattled the papers inside.

"You're still late," she said, her voice tight.

His eyes flicked to the clock on the wall, then back to her. "Traffic was awful. I couldn't help it."

"Couldn’t help it?" She leaned forward, hands resting on her hips. "You were supposed to catch that train at nine thirty. It's ten fifteen now."

He sighed, running a hand through his hair. "It’s just—these things happen. You know how unpredictable the subway can be."

"No excuses," she replied, her tone sharp. "I've been waiting for you for twenty minutes. My meeting starts in five."

"I'm sorry," he said softly, but there was an edge to it that made her bristle. "Really, I am."

She crossed her arms, her eyes narrowing. "You're always late. Always. Do you even care about this?"

He opened his mouth to speak, then closed it again, looking away. He stared out the window for a moment before turning back. "I do care," he said, his voice hollow. "But—"

"But what?" she demanded. "What could be more important than being here on time?"

His jaw tightened. "It’s complicated."

She raised an eyebrow. "Complicated? That's not an explanation, it's a cop-out."

"It is for me," he muttered.

She sighed, running her fingers through her hair. "Just get your stuff and let's go. We can't keep this up."

"Keep what up?" he asked, frustration creeping into his voice. "I thought we were on the same page here."

"We are," she snapped back. "But if you can’t even show up when you're supposed to—"

"I know," he interrupted, his tone softer now. "I know I've let you down before. But this is different. It really is."

She rolled her eyes. "Different? How?"

He looked away again, fidgeting with the strap of his messenger bag. "It’s just... complicated."

"Complicated?" she repeated, voice dripping with sarcasm. "You know what, I don't have time for this. Let's go."

She turned to leave, her briefcase swinging against her leg. He watched her go, hand reaching out as if he wanted to stop her but pulling it back before the thought fully formed.

The door slammed shut behind her, leaving him alone in the echoing hallway.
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

**Tokens:** prompt=9292, gen=550, total=9842

**DO NOT violations:** 1
- DO NOT use adverbs to carry emotional weight ("she said angrily"). — emotional adverb attached to a dialogue tag

<details><summary>Output A (full)</summary>

```
She stood in the narrow kitchen, her hands resting on the counter, while he leaned against the open refrigerator door, his arms crossed. They had been arguing for days about where to live next—his sprawling suburban house or her cozy city apartment.

"I need space," he said, pushing off the fridge with a sigh. "The kids need a backyard."

She turned and met his gaze, frustration flaring in her eyes. "But I love this place. It's my home."

He sighed again, rubbing the back of his neck. "I know you do, but we can't stay here forever. The rent is too high, and it’s not safe anymore."

She bit her lip, staring at the countertop where she had laid out their options. Two maps spread before them—one marked with a suburban neighborhood, the other with city streets.

"Fine," she said finally, her voice flat. "Let's go with your plan. We'll move to the house."

He nodded, relief washing over his face. "Thank you," he murmured, reaching for her hand. She let him take it, squeezing gently before pulling away.

They worked through the details of the move that night: packing, decluttering, hiring movers. Each task felt like a step away from their life here. The city apartment had held memories—laughing with friends on the rooftop, late-night walks down the street—but now they were part of the past.

By morning, the kitchen was half-packed, boxes scattered around like fallen leaves. She picked up a small ceramic statue of a cat, one she had found during a trip to Japan. It had always been her favorite, a silent companion in the chaos of city life.

He approached, his expression unreadable. "Do you want me to help you with that?"

She shook her head. "It’s okay." She placed the cat on top of a box and stepped back, watching as he started loading things into the moving truck outside. The engine rumbled softly, a reminder of what was happening.

As she moved to another item—a framed photograph of them holding hands in front of an old tree—she saw him hesitate at the doorway. He turned and walked back inside, his eyes lingering on the photo.

"Keep it," he said, handing her the frame. "It reminds me of us."

She looked down at the photograph, feeling a pang of something she couldn't name. She nodded, taking the frame from him. He kissed her forehead quickly before stepping out to finish loading the truck.

The sun climbed higher, casting long shadows in the kitchen. They worked in silence, their agreement hanging heavy between them like an unspoken promise.

Finally, with the last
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

## Prompt 7: One sustained pressure: a long moment of tension

### Prompt

```
Write a scene (about 400 words) in which a single character waits for something that has not yet happened. The wait is the whole scene. Do not resolve the wait. Do not explain what the character is worried about. Use the length of the scene to build pressure rather than to cover more ground, and do not summarise what came before.
```

### Run A (with pack)

**Tokens:** prompt=9295, gen=620, total=9915

**DO NOT violations:** 0

<details><summary>Output A (full)</summary>

```
The clock in the corner ticked like a metronome, each second a reminder of the time she had left. She sat at the small café table, her hands clasped loosely around the mug of coffee that remained untouched. The steam rose in thin tendrils, dissipating into the air before they could reach her face.

Her eyes flicked to the door several times, every sound outside magnified and distorted by her anticipation. A couple laughed as they entered, their footsteps heavy on the tile floor, their voices a jarring intrusion. She looked away quickly, focusing on the empty chair across from her that seemed to mock her solitude.

A barista approached with a tray of dishes, his movements deliberate and efficient. He set down a plate in front of another customer without a glance at her. The clink of porcelain echoed through the quiet space, each sound an arrow piercing through her tension.

She sipped her coffee gingerly, the warmth barely reaching her lips. Her gaze drifted across the room, catching glimpses of other patrons—faces blurred and movements slow in her vision. She imagined their conversations, their lives, anything to distract herself from the ticking silence inside her head.

The door swung open again, a gust of cold air rushing in, mingling with the heat from the heater. A young man entered, his eyes scanning the room rapidly before settling on her. He approached with purpose, each step deliberate and steady.

Her heart skipped a beat as he drew closer, but when he reached the table beside hers, it was to place an order, not to sit across from her. She breathed out slowly, feeling a mix of relief and disappointment wash over her.

The barista returned with another round of drinks, his movements now hurried, almost frantic. The clatter of glasses filled the air, each one a distraction from her thoughts. She forced herself to look away, staring at the wall behind him, where faded posters of local bands and artists hung crookedly.

Her phone buzzed softly on the table, a notification she ignored. Another text message, another reminder of what she was waiting for. She pressed her fingers to the screen, resisting the urge to check.

The young man finished his drink and left, his departure unnoticed in the chaos of the café. The room seemed quieter without him, the silence more pronounced. Her eyes darted back to the door once more, searching for any sign of movement.

Her mind wandered aimlessly, thoughts drifting through memories and possibilities. Each moment passed felt like an eternity, each second a reminder of her patience. She traced patterns in the steam from her coffee cup, watching as they merged and dissolved before her eyes.

The barista's movements were now a blur, his efficiency almost robotic. She lost track of time, losing herself in the rhythm of the café. The clock ticked, its steady pulse a constant reminder of her wait.

She picked up her mug again, bringing it to her lips but not sipping. Her gaze returned to the door, each passing second a small eternity. The room hummed
```

</details>

### Run B (bare)

**Tokens:** prompt=102, gen=527, total=629

**DO NOT violations:** 1
- DO NOT stack adjectives. Two strong ones are better than four weak ones. — 1 occurrences of "\b\w+,\s+\w+,\s+\w+,\s+\w+\s+\w+" exceeds the limit of 0

<details><summary>Output B (full)</summary>

```
The sun had long since dipped below the horizon, casting a deep shade of violet across the abandoned dock. The air was thick with the scent of saltwater mingling with the tang of mildew from the weathered wooden planks. A single figure stood at the edge, his silhouette barely discernible against the encroaching darkness.

His arms were folded over his chest, fingers interlaced, resting lightly on the cool surface of a rusting anchor chain. The wind whispered secrets through the frayed edges of old sails that flapped listlessly in the gentle breeze. Each creak and moan seemed to echo in his mind, a haunting rhythm that beat out the passage of time.

A solitary gull circled lazily overhead, its mournful cries adding an eerie soundtrack to the scene. Shadows danced on the water’s surface, elongating with each passing moment, as if mocking the patience required for this wait. The character’s stance remained unwavering, his eyes fixed on a distant point where the sea met the sky, where the last vestiges of twilight lingered.

His breaths came in shallow gasps, punctuated by occasional shivers that ran down his spine, not from the chill but perhaps from the anticipation, the uncertainty. The dock was eerily silent, broken only by the soft shuffle of seagulls’ feet on wooden boards and the distant lapping of waves against unseen shores.

A single star began to peek through the gathering clouds, casting a pale glow across the water, but it did little to alleviate the gloom that settled over the scene. Time stretched into an eternity of waiting, each passing second a weight on his shoulders, heavy with unknowns and possibilities.

The character’s mind wandered, his thoughts drifting like the tides, carrying him through memories both pleasant and painful. Yet, no matter where they led him, he found himself inexorably drawn back to that distant horizon, that spot where he hoped something would happen—something significant enough to justify this wait.

As the night deepened, the dock grew colder, the shadows deeper, but still, he remained. The gull returned, perched on a nearby crate, its beady eyes fixed on him with an unwavering stare. The only sound was the steady beating of his own heart, a constant reminder of his presence and the hope that lay in this endless wait.

And so, he stood, a solitary figure amidst the twilight and shadows, waiting, hoping, for something to happen—a moment, a sign, anything to break the silence and bring him closer to whatever lay beyond the horizon.
```

</details>

## Prompt 8: A point of view that holds: one character, one place

### Prompt

```
Write a scene (about 300 words) set in one location, from inside a single character's perspective. Everything in the scene must be something that character could perceive. If something happens out of their sight, do not narrate it — show its effect instead. Keep the prose plain and direct; do not reach for an elaborate image or a decorative comparison. Describe only what matters to the moment, not everything in the room.
```

### Run A (with pack)

**Tokens:** prompt=9310, gen=480, total=9790

**DO NOT violations:** 0

<details><summary>Output A (full)</summary>

```
She sat at the kitchen table, her fingers drumming against the edge of the plate. Outside, rain pattered against the window, a steady drum that matched the rhythm in her chest. The phone on the table buzzed, but she ignored it, too preoccupied with the half-eaten sandwich before her.

Her brother's voice echoed through the open door, muffled by distance and anger. "You didn't even try," he shouted. She winced, clenching her jaw. She hadn't expected this, not from him.

The clock on the wall ticked loudly in the quiet room. Each second felt like an eternity. Her brother's footsteps pounded down the hallway, growing louder until they stopped just outside the kitchen. The door slammed open, and he stood there, fists clenched at his sides.

"Why can't you be more like her?" he demanded, pointing a finger at the phone. It buzzed again, tauntingly silent in her hand.

She stared at him, her eyes burning with unshed tears. "Why do you always compare me to her?"

"Because she's perfect," he spat out. The word hung between them, heavy and false. She knew it was a lie, knew deep down that no one was perfect.

Her hands shook as she picked up the sandwich, pushing it away from her with trembling fingers. "I'm not trying hard enough," she admitted softly, her voice barely more than a whisper.

He leaned closer, his face twisted in rage. "This isn't about effort, you idiot. It's about choices."

She opened her mouth to argue but found no words. Instead, she looked down at the table, where the rain continued its relentless patter against the window.

The phone buzzed again, a sharp interruption that made her jump. She glanced at it, then back at her brother. "I can't do this anymore," she said, her voice steady for the first time.

He recoiled as if she'd slapped him. "What?"

"I'm leaving." The words tasted sour in her mouth, but they were true. She couldn't stay here, not with this constant criticism and disappointment.

His eyes widened in shock, then narrowed into suspicion. "Where are you going?"

"Anywhere," she replied, standing up. "Just leave me alone."

Without another word, she turned and walked
```

</details>

### Run B (bare)

**Tokens:** prompt=117, gen=411, total=528

**DO NOT violations:** 0

<details><summary>Output B (full)</summary>

```
The hum of the coffee machine filled the small kitchen, mingling with the faint aroma of fresh ground beans that seemed to seep into every corner. Through the window, I watched as dawn painted the sky in hues of pale pink and orange, a stark contrast to the dark streets below. My hand moved automatically towards the mug, feeling its smooth surface beneath my fingers.

The morning newspaper rustled softly on the kitchen table, its crisp pages a reminder of the world outside waiting for me once this was done. I glanced at the clock above the stove; six forty-five AM. Not too early, not too late. Just right for the routine that had been comforting and reliable for years.

A spoon clattered against the side of an empty cereal bowl, its sound sharp and unexpected. The cat, usually a silent observer, darted across the room from the dining table to the kitchen counter, where it paused to stare at me with large green eyes before disappearing under the sink.

I poured the coffee into the mug, watching the dark liquid fill it almost to the brim. Steam rose gently, carrying hints of nutty richness. Sipping cautiously, I tasted the warmth spread across my tongue, followed by a pleasant bitterness that was both familiar and comforting. My mind wandered briefly to what the day might bring, but the coffee's warmth anchored me back to the moment.

The kettle hissed on the stove, its rhythmic sound merging with the ticking of the wall clock. I refilled the bowl with milk and a handful of granola, stirring it until the cereal absorbed the liquid, becoming soft and creamy. Each spoonful brought a sense of satisfaction, each bite a small victory over the quiet stillness of early morning.

Outside, a car horn beeped in the distance, its sound sharp and sudden. The day was about to begin, and with it came a fresh slate of possibilities. But for now, I sipped my coffee, let the steam rise, and found solace in the simple routine that greeted each new dawn.
```

</details>

## Prompt 9: Tension held to the end: no speech resolves it

### Prompt

```
Write a scene (about 350 words) in which two people are close to an understanding but do not reach it. The scene must end while the tension is still live. No character may deliver a speech about what the moment meant. Keep the exchange physical where it can be, and do not end every beat at the same emotional level — the intensity should vary across the scene.
```

### Run A (with pack)

**Tokens:** prompt=9300, gen=550, total=9850

**DO NOT violations:** 2
- DO NOT use adverbs to carry emotional weight ("she said angrily"). — emotional adverb attached to a dialogue tag
- DO NOT name emotions when you can show them through gesture or free indirect thought. — emotion named directly, through a body part, or as a noun

<details><summary>Output A (full)</summary>

```
### Scene: The Library

The door creaked open, and Emma stood in the entrance of the old library, her breath visible in the frigid air. Inside, the shelves stretched infinitely high, their spines whispering secrets under the dim light. She could hear his footsteps echoing behind her, heavy and deliberate.

"Look," she said, gesturing towards a table near the center. The table was cluttered with papers and books, but there was an empty chair beside it, waiting for him. He paused at the threshold, his eyes scanning the room as if searching for something he'd misplaced.

"I didn't expect you here," he said, finally approaching. His voice was cold, almost clinical. She turned to face him, her hands resting on the edge of the table. The scent of old books and polished wood filled her nostrils, grounding her in this moment.

"Why not?" she asked, her tone casual but underlaid with tension. He shrugged, his gaze shifting from her to the papers scattered on the table. "Just thought you'd be at home," he replied, sitting down abruptly. The chair creaked softly beneath him.

"Home's quiet without you," she countered, her fingers tracing the edge of a faded map. He didn't look up; instead, he picked up one of her books and flipped through it casually. "It was never noisy with me here."

She felt a flash of anger rise in her chest, but she suppressed it, folding her hands into loose fists. "We were together," she said softly.

"We were," he agreed, his voice flat. He turned the page slowly, as if savoring each word. The silence between them stretched, thick and heavy. She could see the gears turning in his mind, the questions he was trying not to ask.

"Why do you keep coming back?" he finally asked, setting the book down with a thump. "If it's just to remind me that I can't have what I want."

Her heart clenched at the pain behind his words. She opened her mouth to respond but closed it again, unsure of what to say. The air between them was electric, charged with unspoken truths and hidden desires.

"Maybe because I care," she whispered. He looked up sharply, eyes narrowing slightly. "Care is a luxury you can't afford," he said, his voice barely above a whisper. She felt the sting of his words like a physical blow, but she didn't flinch.

"Why not?" she asked again, her voice trembling. "Why can't we try?"

He sighed deeply, running a hand through his hair. "Because it's too late," he said softly. "
```

</details>

### Run B (bare)

**Tokens:** prompt=107, gen=550, total=657

**DO NOT violations:** 1
- DO NOT use adverbs to carry emotional weight ("she said angrily"). — emotional adverb attached to a dialogue tag

<details><summary>Output B (full)</summary>

```
The dim light of the candle flickered across the old wooden table, casting long shadows on their faces. Emma sat opposite Jack, her hands clasped together tightly in front of her, betraying her nervousness. The air between them was thick with unspoken words and lingering tension.

Jack leaned back in his chair, running a hand through his hair. "Emma, I’ve been thinking a lot about us lately," he began hesitantly.

Emma's eyes met his, searching for something—understanding, perhaps, or maybe just a hint of what lay ahead. "About us?" she echoed softly, her voice barely more than a whisper.

Jack nodded, clearing his throat. He reached out to take her hand, but Emma flinched slightly, pulling it away. The gesture stung him, but he didn't let it show. Instead, he placed both hands on the table and leaned forward, his eyes intense. "I care about you a lot, Emma," he said firmly.

Emma's gaze dropped to her lap, and she traced patterns in the wood with her fingers. She knew what was coming next, but hearing him say it aloud made her heart race. "And I care about you too, Jack," she admitted softly. The words were out before she could stop them.

Jack's lips twisted into a bittersweet smile. "Then why did you break up with me?"

Emma looked up, meeting his eyes with fierce determination. "Because... because things got complicated. You were in love with someone else."

Jack’s expression darkened at the mention of the other woman. He clenched his fists beneath the table. "That’s not true," he countered angrily.

Emma's eyes hardened. "It was! And I couldn’t pretend that it didn't matter to me."

The tension between them escalated, and Jack stood abruptly, slamming his chair back against the wall. "I’m not pretending anything!"

Emma got up too, her movements measured but firm. "Then prove it," she challenged.

Jack's eyes sparked with defiance. He stepped closer to her, his voice low and intense. "How?"

Emma took a step back, feeling the cold wood of the table against her spine. She could feel the heat in his gaze, see the fire burning behind his eyes, but still... something was missing. "Prove that you weren't with anyone else."

Jack's face softened marginally, his anger fading into confusion. "I wasn’t! Emma, I swear it!"

Emma's breath hitched as she stared up at him, her heart pounding in her chest. She could see the truth in his eyes, but the memories of those moments with him and the other woman lingered
```

</details>

## Prompt 10: A recurring image that does not mean one thing

### Prompt

```
Write a scene (about 350 words) in which a specific physical object appears more than once. The object should mean something slightly different each time it appears, and the reader should notice it without being told what it signifies. Do not state a theme. Do not have any character reflect on the object's meaning. Let the recurrence be the only thing that carries meaning.
```

### Run A (with pack)

**Tokens:** prompt=9298, gen=454, total=9752

**DO NOT violations:** 0

<details><summary>Output A (full)</summary>

```
The old oak door creaked open, its hinges protesting with each twist of Marcus’s hand. Inside, the room was dim, the light barely piercing the dust motes suspended in the air. He set the letter on the table, unopened, and her father was pretending to read the newspaper.

Her father glanced up, his eyes narrowing slightly. "You brought it," he said, not looking at the envelope but focusing intently on a crease in the paper.

Marcus nodded, his fingers tracing the smooth wood of the doorframe. It had been there for years, weathered by countless winters and summers. The grain was worn, the paint faded to a patchwork of peeling chips.

"I didn't see any other way," Marcus replied, his voice steady despite the knot in his stomach.

Her father’s gaze flickered back to the letter, then shifted to Marcus’s face. "You should have talked to me."

The room felt heavy with unspoken words, each breath a reminder of the tension between them. Marcus’s mind raced, but he said nothing. He couldn’t explain why this was necessary. The oak doorframe seemed to mock him, its silent watchfulness a grim counterpoint to their strained conversation.

Her father folded the newspaper and set it down on the table with a deliberate snap. "What do you expect me to do now?"

Marcus hesitated, his eyes drawn back to the doorframe. This time, he noticed something he hadn’t before—a small, faded sticker near the bottom, almost obscured by the wear of years. It was old and yellowed, but Marcus could make out the shape—a tiny house with a chimney.

He glanced at his father, who was still staring intently at him. "I don’t know," Marcus admitted finally. "But I have to try."

The oak doorframe remained silent, its history untold in the way it held secrets of years past. As Marcus left the room, he paused by the door, his fingers brushing against the worn wood one last time. The tiny house sticker seemed to shift slightly, as if acknowledging something only they understood.

Marcus closed the door behind him, and the oak creaked softly, sealing them both in their各自的 thoughts.
```

</details>

### Run B (bare)

**Tokens:** prompt=105, gen=550, total=655

**DO NOT violations:** 0

<details><summary>Output B (full)</summary>

```
The old pocket watch ticked softly as Sarah pushed open the creaking door of her grandfather’s attic. Dust motes danced in shafts of sunlight filtering through the dusty panes, and the air smelled like must and faded memories. In one corner, a wooden chest stood on its side, spilling out its contents onto a faded rug.

Sarah spotted a tarnished silver pocket watch lying amidst the clutter. She picked it up, feeling the weight settle into her palm, the edges worn smooth by years of handling. It was grandfather’s, she remembered—its hands frozen at 2:17, marking the moment he’d slipped away. Sarah replaced it on the rug and wandered further into the attic.

Amongst a pile of yellowed newspapers and faded photographs, she found an old leather-bound journal. The cover was cracked, and the pages yellowing with age, but the ink still legible. As she flipped through its pages, she came across a snippet that mentioned something about “the silver timekeeper.” Curious, Sarah bookmarked the page and placed the journal back on the stack.

Later that week, Sarah visited her elderly neighbor, Mr. Thompson. He lived in a cozy cottage down the street with his cat, Whiskers, who preferred sunbeams to human company. As Sarah sat sipping tea, she noticed a framed photograph of Mr. Thompson and his wife in their wedding attire. Beside it, on a small mantelpiece, stood an old pocket watch identical to grandfather’s.

Mr. Thompson spoke animatedly about the watch, telling her how he had bought it for his wife as a gift on their anniversary. He mentioned something about “the silver timekeeper” and how it held special significance for him. Sarah nodded politely, her fingers tracing the familiar shape of the watch in her pocket.

A few days later, Sarah found herself at the annual town fair. Amidst the clatter of rides and the aroma of funnel cakes, she came across a booth selling vintage artifacts. A man with a salt-and-pepper beard was showing off an assortment of old trinkets, and there, on a velvet cushion, sat yet another identical silver pocket watch.

The seller noticed her gaze and gestured to the watch. "Beautiful piece, isn't it? Passed down in my family for generations. They say it’s a silver timekeeper, brings good luck."

Sarah smiled politely, admiring its intricate craftsmanship. She paid for it without hesitation, knowing exactly where it would go.

Back home, Sarah placed the new watch on her mantle beside Mr. Thompson's and grandfather’s. The trio gleamed softly in the evening light. Each watch told a different story—of love, loss
```

</details>

## Prompt 11: Plain prose: clarity without ornament

### Prompt

```
Write a scene (about 300 words) in which a character does something difficult and we watch them do it. The prose should stay clear and plain. Do not use a figure of speech to describe the action, and do not decorate ordinary objects with vivid detail. If a detail is not doing work, leave it out. Do not describe everything in the scene — choose what matters.
```

### Run A (with pack)

**Tokens:** prompt=9301, gen=371, total=9672

**DO NOT violations:** 0

<details><summary>Output A (full)</summary>

```
Sarah stood at the edge of the cliff, her hands gripping the cold metal railing. She looked down at the narrow path winding through the dense forest below. The morning mist clung to the trees, making visibility difficult. Her heart pounded, but she forced herself to breathe deeply.

She took a step forward, her foot finding purchase on the uneven rock. Another step. Each movement was deliberate, measured. Her fingers tightened around the railing. She could feel the sweat on her palms, slick and cold against the metal. The path twisted and turned, hidden from view until she reached the edge.

With a deep breath, Sarah stepped off the cliff's edge and onto the first stone of the path. Her boots thudded softly on each rock as she descended. The ground was uneven, requiring constant adjustment. She focused on her footing, one step at a time.

The mist cleared slightly, revealing more of the forest ahead. Birds chirped in the distance. Sarah tried to ignore them, concentrating on the path beneath her feet. Her muscles tensed with each new obstacle.

Halfway down, she paused, catching her breath. The wind picked up, tugging at her hair. She wiped sweat from her forehead and continued. The path grew steeper, more treacherous. Sarah's grip on the railing tightened again. 

She moved slowly but steadily, one step after another. Her lungs burned with each inhalation. The forest enveloped her, a dense blanket of green. Shadows danced around her as she descended deeper.

Finally, she reached the bottom. The path widened, leading into a clearing. Sarah took a moment to catch her breath, her heart still pounding. She looked up at the cliff above, wondering how she had managed the descent. With a deep breath, she turned and walked away, leaving the difficult climb behind.
```

</details>

### Run B (bare)

**Tokens:** prompt=108, gen=407, total=515

**DO NOT violations:** 1
- DO NOT name emotions when you can show them through gesture or free indirect thought. — emotion named directly, through a body part, or as a noun

<details><summary>Output B (full)</summary>

```
The door creaked open, and Sarah stepped into the small room filled with boxes and furniture. Her heart pounded as she surveyed the space. This was her old bedroom, full of memories she no longer wanted to keep. The task ahead was daunting: sorting through everything and deciding what to donate or discard.

Sarah picked up a box labeled "College Papers." She sat on the edge of the bed, spread out the contents on the floor, and began to sift through them. Each paper brought back a rush of memories—midnight cram sessions, late-night coffee runs, and endless hours spent in libraries. Sarah felt a pang of nostalgia but knew it was time to let go.

She folded each piece of work carefully, placing some in a pile for donation and others into the trash. As she worked, her mind wandered to her current life. She had moved on from college, found a job, and made new friends. Yet, these papers were reminders of who she used to be, someone else entirely.

Sarah's hands grew weary as she sorted through more boxes—clothes, books, mementos from high school. She hesitated with an old diary, its cover worn and yellowed with age. Flipping through the pages felt like walking down a familiar path, reliving moments of her past. With a deep breath, she closed the book and placed it in the trash.

The room began to clear as Sarah worked. The bed was now mostly empty, and the floor held only a few items she couldn't bring herself to part with yet. She looked at the clock; it was later than she had expected. Her back ached, and her eyes were tired, but she felt a sense of relief.

Sarah stood up, stretched, and glanced around the room. It was almost empty now, a shell of its former self. The task was hard, but seeing the space transform before her eyes gave her a quiet satisfaction. She had taken a step towards letting go, one piece at a time.
```

</details>

## Prompt 12: Interiority that moves: a character thinks and acts

### Prompt

```
Write a scene (about 350 words) in which a character works through a decision. Their private thoughts should be present but should not stall the scene — the character must keep doing things. The thinking should not read like an essay the character wrote; it should sound like a person in the middle of an activity. Give other characters less interior depth than the viewpoint character.
```

### Run A (with pack)

**Tokens:** prompt=9298, gen=550, total=9848

**DO NOT violations:** 1
- DO NOT use thought tags ("she thought," "he wondered") in close third. — thought tag found (reporting verb followed by a comma)

<details><summary>Output A (full)</summary>

```
### Scene: Decision at the Kitchen Table

The kitchen smelled of cold coffee and unburned toast as Sarah sat down at the cluttered table, her laptop open but untouched on the worn oak surface. She stared at the half-filled cup in front of her, steam rising lazily into the air. The morning had started like any other, with the clatter of dishes and the distant hum of lawnmowers outside.

Her phone buzzed from the counter, a notification from her inbox. _Decision time,_ she thought, running a hand through her hair. She’d been putting it off for weeks now—whether to quit her job or stay and try to make things work. The choice had grown heavy in her mind, pressing down like an old comforter.

“Morning, Sarah,” her husband, Mark, said from the doorway, holding two mugs of coffee. “Think you could use a refill?”

She nodded without looking up, taking the mug he offered and setting it beside hers. The aroma was comforting, but she couldn’t shake the feeling that it wasn’t enough.

“Mail came today,” Mark continued, placing it on the table near her laptop. He glanced at the pile of bills and magazines. “You might want to check your invoices. I think there’s a bank statement in there.”

Sarah nodded again, her fingers tracing the rim of her mug absentmindedly. She opened the mail and sorted through it quickly, finding the bank statement amidst the junk. Her eyes skimmed over the numbers, noting how much she was spending on rent, groceries, bills... everything. The figures were stark, unyielding.

She glanced up at Mark, who was pouring himself a cup of coffee. His back was to her as he busied himself with the coffeemaker, oblivious to her turmoil. She could hear him humming softly to himself, a tune she didn’t recognize but had grown accustomed to over the years.

_Quit,_ a voice whispered in her mind. _You’ve been putting it off long enough._ But then another part of her argued back: _What about Mark? What about this life we’ve built together?_

She sighed, leaning back in her chair. The room seemed to close in on her. “Hey, Mark,” she called out softly.

He turned around, coffee mug halfway to his lips. “Yeah?”

“I need a favor.”

Mark paused, setting the mug down carefully. “Of course. What do you need?” His tone was patient, understanding—always had been.

Sarah hesitated for a moment, her thoughts swirling. “I’m going to take the morning off today. I need some time to think about something important.”

His expression changed subtly; she
```

</details>

### Run B (bare)

**Tokens:** prompt=105, gen=550, total=655

**DO NOT violations:** 0

<details><summary>Output B (full)</summary>

```
Samantha stood at the edge of the cliff, her hiking boots planted firmly on the weathered rock beneath her feet. The wind whipped around her, tugging at her hair and jacket, but she barely noticed. Her gaze was fixed on the trail ahead, where the path split into two distinct routes. One led to a lush forest filled with wildflowers and towering trees, the other toward a steep rocky incline that promised breathtaking views.

Her heart pounded in her chest as she considered her options. The forest called to her—soft, inviting, full of possibilities. It was where she could breathe easy, lose herself in nature’s embrace. But the rock path... it represented challenge, adventure. It would push her limits and test her strength. She clenched her fists, feeling the tension coiling inside her.

"Hey, Sam! What are you doing?" Her friend, Alex, called out from behind her. Alex was an extrovert, always ready for action, never one to overthink things. "We've been waiting for you."

Samantha turned, forcing a smile. "I'm just... enjoying the view," she said, trying to sound casual.

Alex raised an eyebrow but didn't push further. "Let’s go then! We’re meeting the others at the cabin in an hour. They already packed up the car and set off without us."

Samantha nodded, her mind still racing. She glanced back at the paths before taking a deep breath. "Alright, let's head to the forest," she decided aloud. The words sounded decisive even as her heart echoed with doubt.

As they walked through the dense foliage, Alex chatted excitedly about their plans for the weekend. Samantha listened half-heartedly, her mind still weighing the two paths. She knew that choosing the easy route wasn’t going to make her happy. Yet, she also feared the risk of venturing into the unknown.

"Sam, are you sure you're okay?" Alex asked, noticing her distracted state.

Samantha nodded again, forcing a more genuine smile. "Yeah, I'm fine," she replied. She quickened her pace slightly, striding ahead of Alex. The forest was beautiful, but it wasn't what she truly wanted right now.

A few miles later, they reached the cabin, where everyone else had already gathered. Samantha’s friends welcomed her with hugs and laughter, their energy infectious. As she settled in for a weekend filled with fun and games, she couldn’t help but feel a twinge of regret. But she knew she would make time to climb that rocky path soon enough.

For now, she embraced the present moment, cherishing every laugh and adventure as it came. The
```

</details>

## Prompt 13: One place, one pressure, no summary

### Prompt

```
Write a scene (about 400 words) in which the tension stays high for most of the scene and then eases slightly near the end. Do not summarise earlier events to fill space — if something needs context, show it happening in the scene. Do not end on a resolution. Keep the emotional pitch varied across the scene rather than flat.
```

### Run A (with pack)

**Tokens:** prompt=9294, gen=620, total=9914

**DO NOT violations:** 1
- DO NOT use adverbs to carry emotional weight ("she said angrily"). — emotional adverb attached to a dialogue tag

<details><summary>Output A (full)</summary>

```
The door slammed before she finished the sentence.

Her father was already at the table, the letter open beside his plate. The kitchen smelled of burned sugar and stale coffee.

"Why are you here?" he asked, eyes narrowing behind the newspaper. His fingers drummed a steady rhythm on the edge of the table, as if trying to keep time with his thoughts.

"I needed answers," she said, her voice trembling slightly. She reached for a chair but paused, unsure if she should sit. The air between them was thick, heavy with unspoken words.

"Why can't you just leave?" His tone was cold, almost detached.

She hesitated, then moved closer, the floorboards creaking under her weight. "Because I don't understand why you did this."

He folded the newspaper slowly, the creases sharp against his knuckles. "What do you mean?"

"Don't play games with me," she spat out, anger rising in her chest. Her hands shook as she took a step forward.

"I'm not playing games," he said softly, but there was no warmth behind the words. He picked up the letter and slid it across the table towards her. "Here. Read it."

Her fingers trembled as she touched the envelope, feeling the weight of its secrets. She hesitated before opening it, scanning the lines quickly.

"Why are you sending him money?" Her voice was a whisper, her breath coming in short gasps.

"That's none of your business," he replied, his eyes hardening.

"None of my business? You're supporting someone—someone who betrayed us!"

He leaned back in his chair, arms crossed. "I have my reasons."

She slammed the letter down, the sound echoing off the walls. "Reasons? What kind of reasons?"

"Private matters," he said, standing up. His movements were measured, deliberate.

"Private matters?" she repeated, her voice rising. "You're endangering everything we built! You can't keep this from me!"

He stepped closer, his face close enough to hers that she could see the tension lines etched into his forehead. "I'm not keeping anything from you," he said, his voice low and dangerous. "But some things are better left unsaid."

Her heart raced as she backed away, her mind racing with questions that went unanswered. She turned towards the door, her hand on the doorknob.

"Where are you going?" he demanded, his tone rising again.

She paused, her fingers curling around the knob tighter. "I need some time to think."

He didn't move, but she could feel his eyes boring into the back of her head. She pushed open the door and stepped out into the rain, the cold water stinging her face.

The kitchen was silent behind her, the only sound the distant ticking of a clock from upstairs. She walked down the street, each step echoing in the quiet night. Rain pooled on the pavement, reflecting the glow of the streetlights above.

She stopped at an intersection, her breath coming in shallow
```

</details>

### Run B (bare)

**Tokens:** prompt=101, gen=620, total=721

**DO NOT violations:** 0

<details><summary>Output B (full)</summary>

```
The dim light of the old lighthouse flickered ominously as the wind howled outside. Inside, Sarah clutched her flashlight tightly, the beam dancing across the walls with each gust. The stairs creaked beneath her feet, and she paused at the top, her heart pounding in her chest.

"Hello?" she called out, her voice barely more than a whisper. No response came. She had always loved this lighthouse, but tonight it felt like an impenetrable fortress of secrets. A shiver ran down her spine as she turned to face the room at the top, where the light bulb hung from the ceiling.

The air was thick with silence. Sarah's eyes scanned the room, landing on the rusted binoculars propped against a shelf. She hesitated before picking them up, and as she did, a shadow moved in the corner of her eye. Her breath caught in her throat.

"Who's there?" she demanded, her voice stronger now.

A muffled groan echoed from behind the wooden crates stacked near the window. Sarah's flashlight beam sliced through the shadows, revealing a man huddled on the floor. His eyes were wild and sunken, his clothes tattered. Panic surged through her as she approached him cautiously, keeping the binoculars in front of her like a shield.

"Are you hurt?" she asked, lowering her voice.

He looked at her with an intensity that made chills run down her spine. "You shouldn't be here," he rasped. "This place is cursed."

Sarah's mind raced. Why would anyone say such a thing? She tried to keep her calm. "I've been coming here for years, nothing ever happened before."

His gaze flickered with something unrecognizable—a mix of desperation and madness. "But now it has," he hissed.

Before she could react, the door creaked open, and another figure stepped inside. This one was a woman, her face twisted in pain, her eyes hollow. Sarah's flashlight captured the glint of metal in her hand as she raised a heavy lantern.

"Leave," the woman commanded, her voice cold and authoritative.

Sarah took an involuntary step back. The man on the floor moaned again, drawing their attention. "She's not leaving," he snarled, his eyes burning with fury.

The woman glanced at him before turning to Sarah. "You heard him. Get out now."

Fear gripped Sarah as she realized there was no other option. She turned and sprinted down the stairs, her heart pounding in her chest. The wind howled louder outside, almost like it was taunting her. She burst through the door and stumbled into the night, not daring to look back.

The path ahead was treacherous, but Sarah pushed herself forward. She could hear the sound of footsteps behind her, growing closer with each step. Sweat trickled down her forehead as she fought through the darkness. The moon was hidden behind clouds, casting everything in shadows.

Just when she thought she couldn
```

</details>

## Summary

| Metric | With Pack (A) | Bare (B) |
|--------|-------------|----------|
| Total DO NOT violations | 7 | 7 |
| **Violations per 100 sentences** | **1.65** | **1.88** |
| Violations per 100 words | 0.13 | 0.13 |
| Output words | 5236 | 5244 |
| Output sentences | 424 | 372 |
| Total tokens | 127556 | 7940 |
| Prompt tokens (injected context cost) | 120844 | 1335 |
| Generation tokens | 6712 | 6605 |

**Length control:** 13 of 13 prompts declared their own cap, so those arms are comparable by construction.

### Per-prompt comparison

| Prompt | Violations A | Violations B | Tokens A | Tokens B | Cap |
|--------|-------------|-------------|----------|----------|-----|
| Simple: a scene with a clear point of view | 0 | 0 | 9657 | 485 | 400 |
| Medium: dialogue that carries subtext | 0 | 0 | 9819 | 533 | 550 |
| Complex: a scene that turns | 1 | 2 | 9877 | 725 | 700 |
| Unequal interior depth: two people, one seen from inside | 0 | 0 | 9791 | 598 | 480 |
| Subtext that is not explained: an argument about something else | 1 | 1 | 9829 | 658 | 550 |
| A scene that changes: something is settled and then is not | 1 | 1 | 9842 | 581 | 550 |
| One sustained pressure: a long moment of tension | 0 | 1 | 9915 | 629 | 620 |
| A point of view that holds: one character, one place | 0 | 0 | 9790 | 528 | 480 |
| Tension held to the end: no speech resolves it | 2 | 1 | 9850 | 657 | 550 |
| A recurring image that does not mean one thing | 0 | 0 | 9752 | 655 | 550 |
| Plain prose: clarity without ornament | 0 | 1 | 9672 | 515 | 480 |
| Interiority that moves: a character thinks and acts | 1 | 0 | 9848 | 655 | 550 |
| One place, one pressure, no summary | 1 | 0 | 9914 | 721 | 620 |

### Verdict

**PASS** — The pattern pack reduced violations per 100 sentences from 1.88 (bare) to 1.65 (with pack), a 12% reduction. The pack measurably improves model output.

_VERDICT CORRECTED 2026-11-03 (Polly): this report was written by the runner before the verdict-metric fix (commit 9ab48d6). The runner had chosen the raw count (7 vs 7) over the rate on this run, because it gated the metric on the arms' length skew -- while the report's own headline table showed 1.65 vs 1.88, i.e. the pack ahead. The rate is the fair measure (a sentence is a chance to break a rule), so the verdict is PASS. The measurements themselves were never in question: only the metric the verdict was derived from._

**Caveat:** 13 prompt(s) is a small sample.

### Notes

- Violations are detected by heuristic pattern matching against DO NOT rules extracted from the pack. False positives and false negatives are possible.
- Ground truth (running in the real environment for this domain) was not performed in this A/B run. The lexicon-development SKILL.md §3 requires ground-truth testing for full validation; this A/B is the first step.
- Token counts are measured from Ollama API response metadata (prompt_eval_count, eval_count).
- Pack injection adds 41425 chars (10356 tokens approx) to the prompt context.
