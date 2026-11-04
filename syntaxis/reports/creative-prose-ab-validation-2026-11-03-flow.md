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

