# A/B Validation: creative-prose Pack

**Date:** 2026-08-10
**Model:** qwen2.5-coder:32b (local Ollama, localhost:11434)
**Pack:** creative-prose 1.0.0 (39834 chars, 7 entries)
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

**Tokens:** prompt=8876, gen=319, total=9195

**DO NOT violations:** 0

<details><summary>Output A (full)</summary>

```
She pushed open the door, her heart heavy with anticipation. The scent of baking bread greeted her, a familiar aroma that usually filled her kitchen with warmth and comfort. But as she stepped inside, something was off.

The stove, usually humming softly, stood silent, its burners cold. A single pot sat untouched on one burner, its contents congealing into a gray paste. She paused, the smell of burnt sugar lingering in the air, heavy and acrid.

Her hand moved automatically to switch on the lights, but she stopped short when her eyes landed on the table. Her father was already there, the letter open beside his plate, untouched. The kitchen clock ticked loudly, each second a reminder that time had marched on without her.

She took a deep breath, trying to steady herself. "Dad?" she called out softly, unsure if he heard or cared.

He looked up, his expression unreadable as always, and gestured toward the letter with a flick of his wrist. She approached slowly, each step echoing in the quiet kitchen. Her fingers trembled slightly as she unfolded the crisp paper, the words blurring at first before coming into sharp focus.

Her hand shook as she read aloud, her voice barely above a whisper, "You can't fire me," she said. "I already quit."

The room seemed to close in on her, the walls pressing inward. Her father's eyes held no remorse, only a cold satisfaction. She turned away, her vision blurring, and left the letter on the table, walking out into the rain.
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

**Tokens:** prompt=8876, gen=525, total=9401

**DO NOT violations:** 2
- DO NOT use fancy attributions (chortled, opined, declared) — they distract. — fancy dialogue attribution
- DO NOT use adverbs to carry emotional weight ("she said angrily"). — emotional adverb attached to a dialogue tag

<details><summary>Output A (full)</summary>

```
She slammed her coffee cup down, steam rising in a sharp, angry puff. "This is ridiculous."

"Ridiculous?" he repeated, his voice calm. "What do you mean?"

"This place." She gestured around the cluttered café, her fingers tracing the rim of her mug. "It's like it’s getting worse every day. The new menu is a disaster—half the items are gone, and what’s left tastes like cardboard."

He raised an eyebrow. "And yet, you come here almost every morning."

"I don't have a choice," she snapped. "It's the only place open at this hour that doesn’t require me to dress up or act like I’m someone I'm not."

"Is it just about convenience?" he asked, leaning back in his chair.

"No, it’s more than that." She sighed, her voice softening slightly. "You know what they did with the old barista? They replaced him with some teenager who barely knows how to make coffee properly. He can’t even get a latte right."

He nodded thoughtfully. "I noticed that too. But why does it bother you so much?"

"Because he doesn't care!" she exclaimed. "Not about his job, not about the customers. He’s just going through the motions until he gets his next gig at Starbucks or wherever."

"But what if he's trying?" he countered. "Maybe he’s learning."

"You don’t know him," she said firmly. "You’ve never worked a minimum-wage job. You have no idea what it’s like to struggle, to feel invisible in this city."

He leaned forward, his eyes intense. "That’s not true. I may not have experienced exactly the same things you have, but I understand that everyone has their struggles. And maybe if you showed him some respect—"

"Respect?" She laughed bitterly. "How can I show respect to someone who doesn't even bother to remember my name?"

The tension between them hung heavy in the air, each sip of coffee a silent accusation. The café around them hummed with life, but their conversation felt isolated, charged.

"You’re right," he finally admitted, his voice low. "I don’t know everything."

She looked up at him, her eyes narrowing. "Well, you could start by treating the people here with more kindness. It might make a difference."

He nodded slowly, his gaze steady. "Maybe it will."

The coffee shop buzzed outside, but inside, they were alone in their conversation, each word carrying an unspoken weight.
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

**Tokens:** prompt=8874, gen=700, total=9574

**DO NOT violations:** 0

<details><summary>Output A (full)</summary>

```
### Scene: The Meeting

The door to the small office was open, light spilling out into the hallway. Sarah stood there for a moment, her hand hovering over the doorknob, unsure if she should go in. She had been dreading this meeting with Dr. Thompson for weeks.

Inside, Dr. Thompson sat behind his cluttered desk, papers and files strewn across its surface. His spectacles perched on the tip of his nose, he looked up as Sarah entered, a faint smile playing on his lips. "Sarah," he said, gesturing for her to sit. "Please, have a seat."

She took a chair opposite him, tucking her bag under it and smoothing out the wrinkles in her skirt. The room smelled of old coffee and polished wood, the scent familiar yet unsettling.

Dr. Thompson cleared his throat, leaning back slightly. "I wanted to discuss your progress," he began. His tone was measured, almost clinical. "Your grades have been slipping recently."

Sarah felt a knot forming in her stomach. She had known this was coming. "Yes, Dr. Thompson," she replied, trying to keep her voice steady. "I understand you're concerned."

He nodded, his fingers drumming on the edge of the desk. "It's not just grades, Sarah. You seem... distracted. I've noticed it in class discussions as well."

The way he said "distracted" made her skin crawl. She had been careful to stay focused during lectures, but she could see now how easily it might have seemed otherwise.

Dr. Thompson leaned forward, his glasses glinting in the light. "I need you to take this seriously," he continued. "You're a bright student with so much potential. I don't want you to throw that away."

Sarah nodded, her mind racing. She had always been diligent, never questioning herself before. But lately, something felt off. She couldn’t pinpoint what it was.

Dr. Thompson's expression softened slightly. He reached into his desk drawer and pulled out a folder, placing it on the table between them. "I've spoken with your advisor as well. We think it might be helpful for you to meet with our counselor."

Sarah’s eyes widened in surprise. She had never considered therapy before. The idea felt alien, almost ridiculous.

He opened the folder, pulling out a brochure. "Here's more information about our services. It's completely confidential and—"

The door creaked open, interrupting him. A tall, athletic man walked in, his presence immediately commanding attention. Dr. Thompson’s expression shifted from concern to something else—a mix of surprise and perhaps even relief.

"Dr. Thompson?" the man said, glancing at Sarah before addressing him directly. "I couldn't help but overhear. Is everything alright?"

Sarah's heart began to pound in her chest as she realized who this was—James, the new transfer student from abroad, a star athlete and popular with everyone. The way Dr. Thompson looked at him now... it was different.

Dr. Thompson cleared his throat, glancing between Sarah and James. "Everything is fine, James," he said, his voice strained. "Just discussing some concerns about a student."

James nodded, his eyes lingering on Sarah for a moment before turning to leave. The door closed softly behind him, leaving an awkward silence in the room.

Dr. Thompson leaned forward again, his voice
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

**Tokens:** prompt=8909, gen=480, total=9389

**DO NOT violations:** 1
- DO NOT explain the subtext. If the reader needs it explained, the dialogue is not doing its job. — the meaning of a detail is labelled rather than shown

<details><summary>Output A (full)</summary>

```
The door to the café creaked open, and she slipped inside before anyone could take her order. The air was thick with the lingering scent of yesterday’s coffee, still clinging to the wooden tables like a stubborn ghost. She found a corner booth, tucked away from prying eyes, and slid into it, feeling the leather seat sink under her weight.

She glanced up, half-expecting him to be there already, but the place was quiet, filled only with the hum of distant conversations and the occasional clink of cups. Her hand tightened on the strap of her bag, a nervous tic she couldn’t seem to shake off. She hated this — the waiting, the uncertainty.

A waitress appeared, her movements as efficient as a well-oiled machine. "What can I get you?" The woman’s voice was pleasant but detached, like she had done this a hundred times before today.

"Just a black coffee," she replied, her voice barely more than a whisper. She didn’t want him to hear; didn’t want anyone to know she was here. But why did that matter? He already knew. Why couldn't she just—

He walked in then, as if summoned by the very thought of him. Tall and broad-shouldered, he moved with a grace that seemed out of place in this mundane setting. His black hair fell into his eyes, a small rebellion against the neatness she had always admired. He paused at the door, looking around the room as if searching for something.

Her hand clenched into a fist, the knuckles white beneath the tablecloth. She wanted to hide, to melt away into the shadows, but there was nowhere to go. The booth provided no escape, and he was closing in, his footsteps echoing softly on the tiled floor.

He spotted her then, his eyes locking onto hers from across the room. She couldn’t look away; her gaze was trapped like a fly’s in a spider’s web. He approached, each step deliberate, as if choreographed to perfection. When he reached the table, he leaned down slightly, a shadow falling over her.

"Mind if I join you?" His voice was low, almost a purr. She could hear it clearly, but his face remained an enigma — a mask of unreadable emotions that seemed to shift with every breath.

She nodded silently, unable to find the words
```

</details>

### Run B (bare)

**Tokens:** prompt=118, gen=480, total=598

**DO NOT violations:** 1
- DO NOT confuse ornate prose with good prose. Clarity is the foundation; music is built on clarity, not instead of it. — 2 occurrences of "\b(?:ephemeral|disjointed|haunting|mournful|ethereal|luminous|diaphanous|gossamer|cerulean|azure|ebony|silken|velvety)\b" exceeds the limit of 1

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

**Tokens:** prompt=8911, gen=492, total=9403

**DO NOT violations:** 0

<details><summary>Output A (full)</summary>

```
Her finger traced the edge of the empty coffee mug, the ceramic cool under her touch.

"I told you to put it back in its place," she said, her voice as crisp as the morning air outside.

He leaned against the kitchen counter, one hand gripping the edge, his knuckles white. "I did."

She raised an eyebrow, skeptical. "Really? Because I sure don't see it here."

The silence stretched between them, thick and unyielding. She could almost taste it, like a bitter pill stuck in her throat.

"You were in such a hurry," she continued, her tone laced with something he couldn't quite place—maybe frustration, maybe disappointment. "I thought you cared enough to make sure everything was tidy."

He sighed, the sound heavy and resigned. "I had things on my mind. Important things."

She nodded, but it didn't reach her eyes. "Important things," she echoed, the words dripping with sarcasm. "Like your job, maybe?"

His jaw tightened. "Don't start with that again. We talked about this last week."

"Last week?" Her voice rose, each syllable sharper. "Last week? How many times do I have to remind you? Your work is not our life."

"You’re being ridiculous," he snapped, his eyes flashing. "We both have responsibilities."

She laughed—a bitter, hollow sound. "Responsibilities. That's what you call it when you can't be bothered to pick up your own damn mug?"

He straightened, the tension in his shoulders palpable. "Look, I'm not going to argue with you about this anymore. It’s just a stupid mug."

She stood up abruptly, her chair scraping against the floor. "Stupid mug? That's all it is to you? Just another thing on your list of priorities?"

He stared at her, his expression unreadable. "It’s just something, okay? I have a lot going on."

"You always do," she muttered, turning away. "I don't know what you're dealing with, but maybe if you spent a little less time worrying about it and more time here—"

Before she could finish, he was out the door, slamming it behind him.

The kitchen seemed eerily quiet without him, the empty mug mocking her from the counter. She leaned against the wall, feeling a hollow ache in her chest that refused to be named.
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

**Tokens:** prompt=8890, gen=550, total=9440

**DO NOT violations:** 1
- DO NOT use adverbs to carry emotional weight ("she said angrily"). — emotional adverb attached to a dialogue tag

<details><summary>Output A (full)</summary>

```
The door to the old library creaked open, the scent of mildew and worn leather filling the air. Inside, the two figures met under the dim glow of a single bulb hanging from the ceiling.

"I think we should do this," she said, her voice barely audible over the rustling of papers. "We both know it’s necessary."

He looked up from sorting through the ancient tomes. His eyes were red-rimmed, and his hands shook slightly as he placed a stack on the dusty table. "I agree. But—"

"But what?" she pressed, her patience wearing thin.

"I can't just leave them here," he replied, gesturing at the rows of books stretching out before him. "These are more than just artifacts."

She sighed heavily, running a hand through her hair. "They're not safe here. The building is condemned. We need to find a new home for them."

Her words hit him like a punch in the gut. He knew she was right, but the thought of parting with these books—some of which he had catalogued and studied for years—was almost unbearable.

"Perhaps we could keep one or two," he suggested weakly, his fingers trailing over the spine of an old diary.

She shook her head. "It's too risky. The fire department will clear everything if we don't act soon."

Her determination was unwavering, and he found himself nodding in reluctant agreement. They had always been united by their passion for preserving knowledge, but this decision felt like the severing of a limb.

The librarian sighed again, her shoulders sagging with the weight of responsibility. "Let's start with the most important ones. The rare editions."

He nodded, his gaze lingering on a leather-bound volume that had been passed down through generations. He knew it was invaluable but couldn't shake the feeling of loss.

Together, they began sorting the books into piles: keep, donate, and discard. Hours passed in silence, each lost in their own thoughts. The rhythm of their work was soothing yet tinged with sorrow.

As the last box was sealed, she looked at him, her expression a mix of relief and regret. "This is it," she said softly. "We did our best."

He nodded, his eyes fixed on the stack they had decided to keep—a few precious volumes that held centuries of wisdom. The weight of their decision hung heavy in the air.

She turned to leave, her footsteps echoing through the empty aisles. He watched her go, the door swinging shut behind her with a finality he couldn't ignore.

He reached for one of the books, his fingers brushing against the faded leather. It was then that he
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

**Tokens:** prompt=8893, gen=620, total=9513

**DO NOT violations:** 0

<details><summary>Output A (full)</summary>

```
The door clicked shut behind her, sealing the room into a silent capsule. Clara stood at the window, her eyes fixed on the empty parking lot across the street. The sky was heavy with clouds, threatening rain but holding back so far. She pressed her palms against the cold glass, fingers tracing the condensation that formed and then vanished like breaths on a mirror.

The clock in the corner ticked loudly, each second an arrow piercing through the stillness. Her watch hummed softly beneath her jacket sleeve, time marching without pause. Clara's hand wandered to her pocket, fingertips brushing against the smooth edge of her phone, untouched since she'd left it there this morning. She didn't dare check again; every glance felt like a betrayal.

She turned away from the window, pacing across the small room. Each step echoed in the silence, each breath heavy and deliberate. The air smelled stale, thick with the scent of old coffee and dusty books. Her gaze wandered to the bookshelf, where rows of spines lined up neatly—each one a story she could escape into if only for a moment.

She stopped abruptly at the kitchenette counter, hands hovering over the empty mug. Coffee was her morning anchor, but today it felt like a luxury she couldn't afford. Her fingers flexed and unflexed, muscles taut with anticipation. She traced a finger along the rim of the mug, feeling the rough texture beneath her skin.

A movement outside caught her eye—a car pulling up to the curb, headlights reflecting off wet asphalt. Heart racing, she pressed herself against the glass, straining to see through the rain that began to fall. It was just a delivery van, its driver disappearing into the building across the street. Disappointment washed over her like cold water.

She returned to the window, watching the rain pour down in sheets. Each drop seemed magnified, falling with an eerie precision. The parking lot remained empty, untouched by the storm. Clara's shoulders sagged slightly, a silent acknowledgment of the time slipping away.

The phone vibrated softly on the table, but she ignored it. She couldn't answer now; not yet. Her mind raced with a thousand unspoken thoughts—promises made, promises broken, hopes held tightly in her chest. Each one twisted and turned, refusing to settle into anything concrete.

She sat down heavily at the small desk, hands clasped between her knees. The chair creaked under her weight, adding another layer of discomfort to the room's oppressive silence. Her eyes wandered over the papers scattered across the desktop—notes, drafts, reminders of unfinished work. Each one a task left undone, a dream deferred.

The rain continued outside, relentless and unyielding. Inside, the tension coiled like a spring, ready to snap at any moment. She took a deep breath, lungs expanding against her ribcage. The air tasted of dust and sweat, thick and heavy with the weight of waiting.

Clara's gaze drifted back to the window, watching the rain pour down, each drop a reminder of
```

</details>

### Run B (bare)

**Tokens:** prompt=102, gen=527, total=629

**DO NOT violations:** 2
- DO NOT stack adjectives. Two strong ones are better than four weak ones. — 1 occurrences of "\b\w+,\s+\w+,\s+\w+,\s+\w+\s+\w+" exceeds the limit of 0
- DO NOT confuse ornate prose with good prose. Clarity is the foundation; music is built on clarity, not instead of it. — 2 occurrences of "\b(?:ephemeral|disjointed|haunting|mournful|ethereal|luminous|diaphanous|gossamer|cerulean|azure|ebony|silken|velvety)\b" exceeds the limit of 1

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

**Tokens:** prompt=8908, gen=480, total=9388

**DO NOT violations:** 1
- DO NOT use adverbs to carry emotional weight ("she said angrily"). — emotional adverb attached to a dialogue tag

<details><summary>Output A (full)</summary>

```
She sat at the kitchen table, her phone clutched tightly in one hand while she stared into her untouched coffee. The morning light streamed through the window, casting long shadows that danced on the floorboards. She traced a finger along the rim of her mug, feeling the rough texture under her nail.

The doorbell rang, sharp and insistent, breaking the silence. Her stomach churned with anxiety. It could be him—her ex-husband, back to try and change his mind about custody again. She took a deep breath, forcing herself to calm down. The phone was still in her hand, but she knew she couldn't avoid it any longer.

She stood up, the chair scraping against the linoleum floor, and walked to the door. Through the peephole, she saw him standing there—tall, broad-shouldered, his hair slightly disheveled as usual. Her heart raced, a mix of fear and old feelings stirring within her chest.

She took a step back, her hand hovering over the lock. He knocked again, impatient now. She hesitated for another moment, then finally unlatched the door, pulling it open just enough to see his face.

"What do you want?" she asked, her voice harder than she intended.

"I need to talk," he said, his eyes searching hers. The way he spoke was familiar yet unsettling, a reminder of what they once shared but no longer did.

She moved to close the door, but he reached out and stopped her with a hand on her arm. She flinched at his touch, pulling away sharply. "You can't come in."

"I know," he said softly, his tone pleading. "But please, let me explain."

She stared back at him, seeing the desperation in his eyes. Something in her softened, just for a moment. Then she remembered why she had to be strong.

"Go home," she said firmly, pushing the door shut before he could respond. He hesitated for a second longer, then turned and walked away, leaving her standing alone in the doorway with the lingering smell of his cologne.

She leaned against the closed door, feeling the cold wood press into her back. The coffee on the table was still untouched, steaming faintly. She picked it up, bringing it to her lips, but the taste was bitter as she took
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

**Tokens:** prompt=8898, gen=550, total=9448

**DO NOT violations:** 1
- DO NOT use adverbs to carry emotional weight ("she said angrily"). — emotional adverb attached to a dialogue tag

<details><summary>Output A (full)</summary>

```
### Scene: The Kitchen

The kitchen smelled of burned sugar as Sarah stirred the pot impatiently. She glanced at her watch again. Five minutes late. Max had always been punctual, even in the worst of times.

He burst through the door, his coat flapping behind him. "Sorry," he panted, dropping his keys on the counter with a clatter. The clank echoed through the silence.

Sarah's hands tightened around the wooden spoon. "You're late."

Max sighed, reaching for a glass. His fingers brushed against hers. She flinched away. "I know. Traffic was a nightmare."

She turned back to the stove, her movements precise and mechanical. The sugar had caramelized too far, thick and dark. Sarah stirred vigorously, trying to salvage it.

"Look," Max said softly, his voice barely above a whisper. He reached for the pot, but she pulled it away, shaking her head.

"Why are you always late?" she asked, her voice tight with anger. "You never make me feel important."

Max's shoulders slumped. "I'm not trying to ignore you," he said quietly. "It’s just that—"

"Just what?" Sarah demanded, her temper flaring. She grabbed a dishtowel and tossed it onto the counter.

Max’s eyes flickered with something unreadable — frustration, maybe guilt. He pinched the bridge of his nose, clearly struggling to find words.

"You always have an excuse," she said, voice rising. "It's never my fault."

Max lowered his hand, looking at her with a mix of hurt and determination. "No, it’s not your fault," he replied, softer now. "But I can't help how things are."

Sarah’s eyes narrowed. She couldn’t shake the feeling that he was avoiding the truth.

"Then fix it!" she shouted, slamming her hand on the counter. The dishtowel fluttered and fell to the floor. Max winced at the noise.

He stepped closer, his voice gentle but firm. "I’m trying. I really am."

Sarah’s heart pounded in her chest. She wanted to believe him, needed it more than she’d ever admit. But the years of broken promises echoed through her mind, a constant refrain.

"You have until midnight," she said, her voice barely audible. She turned away, reaching for another pot to start dinner anew.

Max's hand touched her shoulder, and she stiffened. "What are you doing?"

Sarah spun around, eyes flashing with unshed tears. "I’m cooking dinner. What does it look like?"

He stepped back, hands held up in surrender. The silence stretched between them, thick and heavy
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

**Tokens:** prompt=8896, gen=550, total=9446

**DO NOT violations:** 0

<details><summary>Output A (full)</summary>

```
The old oak door creaked open, its hinges protesting with each twist of the weather-beaten knob. Inside, the air was thick with dust and the faint scent of aged wood. The room was small, barely more than a closet, but it held secrets in every shadow.

She set down her bag on a wooden stool by the window. Sunlight slanted through the frosted glass, casting a pattern of light and dark across the floor. She walked to the desk, fingers trailing over its rough surface. A single photograph lay face-up on the blotter, its edges yellowed with age. She picked it up, her heart skipping a beat. The faces in the photo were unfamiliar, but something about their smiles felt like home.

She placed the photo back and turned to leave, her hand brushing against the oak door as she pushed it shut. Outside, the courtyard was empty, silent except for the occasional rustle of leaves. She walked through the garden, each step heavy with the weight of the unknown. In a corner, a small bench sat under an old apple tree. The bench was cracked, its wood weathered to a deep brown.

Later that afternoon, she found herself back in the room. Her bag was still by the window, untouched. She went straight to the desk and picked up the photograph again. The sun had moved, casting different shadows, but the faces remained unchanged. She sat down at the desk, her fingers tracing the inked initials on the edge of the blotter. J.S.

The oak door swung open once more, its creak a familiar sound. She turned, expecting to see someone, but the room was empty. Her hand brushed against the door again as she closed it behind her. In the courtyard, she paused by the bench under the apple tree. The bench was still there, cracked and weathered.

Days passed, each one blending into the next. Each evening, she returned to the room. The oak door creaked with a knowing sound. She sat at the desk, fingers dancing over the initials J.S., and then left, her hand brushing against the door as if saying goodbye. In the courtyard, she lingered by the bench under the apple tree, its cracked wood a constant reminder.

One evening, she found another photograph on the blotter, this one newer, still framed in glass but less yellowed. It was a single person, smiling widely, arms around someone out of frame. She traced the edges with her fingers, feeling the texture of the glass. The oak door opened again, its sound now almost comforting. She closed it behind her, her hand lingering on the cool wood.

In the courtyard, she sat on the bench under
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

**Tokens:** prompt=8899, gen=413, total=9312

**DO NOT violations:** 0

<details><summary>Output A (full)</summary>

```
Ella stood at the edge of the cliff, her hands gripping the cold metal railing. Below was the deep blue water, choppy and turbulent. The wind whipped around her, carrying salt spray that stung her eyes.

She took a breath, feeling the air rush in and out of her lungs. She had come here many times, but today was different. Today, she needed to jump. The thought made her stomach twist, but she couldn't stay anymore.

She glanced over her shoulder at the path leading back up. It seemed too easy, too safe. Here, on the edge, there was no turning back. She had to do this now, before fear paralyzed her completely.

Her fingers tightened on the railing. The metal dug into her palms, but she didn't release it. She needed the anchor. She looked down again, focusing on a single wave cresting and then breaking against the rocks below.

Ella counted silently, one, two, three. Her heart pounded in her chest, loud and steady. She pushed off the railing with both hands, releasing herself into the air. For a moment, she felt weightless, suspended between sky and sea. Then, gravity took hold, pulling her down, down.

The wind rushed past her face as she fell. She closed her eyes, preparing for impact. The water met her with force, knocking the breath from her lungs. She sank quickly, fighting to stay above the waves. Her arms thrashed, searching for purchase in the churning water.

She broke surface again, gasping for air. Salt stung her nostrils, and she coughed up seawater. Panting, she floated, her head spinning. The fear that had gripped her moments ago was replaced by a strange sense of liberation. She had done it.

Ella turned to swim back toward the shore, her body moving through the water with newfound confidence. The cliff loomed above, a silent witness to her act of courage. She pushed on, determined to reach land and start anew.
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

**Tokens:** prompt=8896, gen=550, total=9446

**DO NOT violations:** 1
- DO NOT use adverbs to carry emotional weight ("she said angrily"). — emotional adverb attached to a dialogue tag

<details><summary>Output A (full)</summary>

```
### Scene: Decision at the Kitchen Table

The kitchen smelled of simmering soup, a comfort that did little to ease her anxiety. Nora sat at the table, pushing aside another crumpled piece of paper and staring into her coffee cup. She couldn't stop thinking about the letter she'd received earlier that morning—a job offer from a prestigious university on the East Coast.

Her sister, Emily, hovered nearby, hands clasped behind her back, watching with a mixture of curiosity and concern. Nora could see the worry etched in Emily's face, the same lines that mirrored her own. "Nora," Emily said softly, "are you sure this is what you want?"

The question hung between them like an unspoken weight. Nora sipped her coffee, feeling the warmth seep into her hands but not her soul. She needed to decide soon—accept the offer or stay in Texas with the community college she'd been teaching at for five years.

She traced the rim of her cup with a finger, her mind racing through pros and cons. Accepting the job meant new opportunities, a chance to make a name for herself. But it also meant leaving behind everything she knew—her friends, Emily, even the dog Max who slept on the couch in front of the TV.

Emily sighed, breaking Nora's concentration. "We love you here," she said, her voice tinged with hope. "You don't have to go if you don't want to."

Nora looked up, meeting her sister's gaze. Emily’s eyes were filled with something more than just concern—they held unspoken fears and desires for their future together. It was a reminder that leaving wouldn’t just be about Nora; it would affect everyone around her.

She glanced out the window, watching the rain pitter-patter against the glass. The steady rhythm of the drops seemed to mock her indecision. "I know," she finally said, her voice barely above a whisper. "But I have to do what's best for me."

Emily nodded slowly, understanding dawning on her face. "Just be sure you’re making the right choice," she added softly.

Nora stood up, feeling Emily’s eyes follow her as she moved towards the kitchen counter. She picked up the letter, folding it neatly and tucking it into her pocket. The decision wasn't final—she still had a week to think about it—but each day was a step closer to either leaving or staying.

She reached for Max's leash, feeling the familiar weight of the metal ring in her hand. "Ready for our walk?" she asked, trying to mask the uncertainty in her voice.

Max wagged his tail enthusiastically, sensing his owner’s mood lift slightly.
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

**Tokens:** prompt=8892, gen=620, total=9512

**DO NOT violations:** 0

<details><summary>Output A (full)</summary>

```
**The Narrow Staircase**

She heard his footsteps before she saw him—a heavy thud on each step, slow and deliberate as though he were carrying a weight no one else could feel. The air in the narrow staircase smelled of old linoleum and stale tobacco, thick and oppressive. She pressed herself into the wall, her breath quickening, her fingers curling into fists.

The door at the top creaked open, and light spilled down like an intruder's beam. He appeared, a shadow cast by his form blocking the hallway beyond. His eyes were dark pools, unreadable behind the thick lenses of his glasses. She forced herself to look him in the eye, her heart pounding in her chest.

"Why?" he asked, his voice low and menacing. The word hung between them like a noose.

She swallowed hard, trying to find words. "I had to," she whispered, her voice barely audible over the echo of his footsteps.

He descended slowly, each step measured and deliberate. When he reached her, he stopped, towering above. His hand moved towards her face, fingers curling into a tight fist. She flinched instinctively, a small, involuntary movement that he saw.

"Don't touch me," she warned, her voice steadier now, though she trembled inside.

He paused for a moment, his eyes narrowing. "You don't have the right to say that to me."

Her breath caught in her throat. She was alone with him, in this cramped space with no escape route. Her mind raced, searching for anything—anything—that could turn the tide. She reached into her pocket, fingers brushing against the cold metal of her phone.

He noticed, his hand snatching it away before she could press a single button. "No more," he growled, crushing it in his palm until it shattered into pieces on the floor.

Her heart sank as the fragments scattered. There was no hope now. She was trapped, with him and the silence of the staircase for company. The only sound was the heavy breathing between them, a rhythm of fear and control.

He leaned closer, his breath hot against her ear. "You took what wasn't yours," he murmured, his voice barely above a whisper.

She stiffened, fighting back tears. "I had to protect us."

His grip tightened around her arm, pulling her closer until she could feel the heat of his body through his jacket. She resisted, her muscles taut with effort, but there was no strength in her arms against his.

He released her abruptly, stepping away. The sound of his footsteps echoed as he ascended the stairs, leaving her alone once more in the shadowed space. She stood frozen, heart racing, trying to catch her breath.

The silence that followed was deafening. Her mind reeled with what had just happened—the fear, the anger, the helplessness. She stumbled towards the door at the top, her hand shaking as she turned the handle and pushed it open.

The hallway beyond was quiet, empty, a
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
| Total DO NOT violations | 7 | 9 |
| **Violations per 100 sentences** | **1.59** | **2.42** |
| Violations per 100 words | 0.13 | 0.17 |
| Output words | 5357 | 5244 |
| Output sentences | 439 | 372 |
| Total tokens | 122467 | 7940 |
| Prompt tokens (injected context cost) | 115618 | 1335 |
| Generation tokens | 6849 | 6605 |

**Length control:** 13 of 13 prompts declared their own cap, so those arms are comparable by construction.

### Per-prompt comparison

| Prompt | Violations A | Violations B | Tokens A | Tokens B | Cap |
|--------|-------------|-------------|----------|----------|-----|
| Simple: a scene with a clear point of view | 0 | 0 | 9195 | 485 | 400 |
| Medium: dialogue that carries subtext | 2 | 0 | 9401 | 533 | 550 |
| Complex: a scene that turns | 0 | 2 | 9574 | 725 | 700 |
| Unequal interior depth: two people, one seen from inside | 1 | 1 | 9389 | 598 | 480 |
| Subtext that is not explained: an argument about something else | 0 | 1 | 9403 | 658 | 550 |
| A scene that changes: something is settled and then is not | 1 | 1 | 9440 | 581 | 550 |
| One sustained pressure: a long moment of tension | 0 | 2 | 9513 | 629 | 620 |
| A point of view that holds: one character, one place | 1 | 0 | 9388 | 528 | 480 |
| Tension held to the end: no speech resolves it | 1 | 1 | 9448 | 657 | 550 |
| A recurring image that does not mean one thing | 0 | 0 | 9446 | 655 | 550 |
| Plain prose: clarity without ornament | 0 | 1 | 9312 | 515 | 480 |
| Interiority that moves: a character thinks and acts | 1 | 0 | 9446 | 655 | 550 |
| One place, one pressure, no summary | 0 | 0 | 9512 | 721 | 620 |

### Verdict

**PASS** — The pattern pack reduced violations per 100 sentences from 2.42 (bare) to 1.59 (with pack), a 34% reduction. The pack measurably improves model output.

_The raw count was 7 vs 9; the with-pack arm wrote 1.02x the prose, and the per-100-sentences measure is the fair comparison because a sentence is a chance to break a rule._

**Caveat:** 13 prompt(s) is a small sample. A one-violation margin will not survive a re-run. Confirm with more prompts, and with a length cap (`--num-predict`) so the arms are comparable by construction.

### Notes

- Violations are detected by heuristic pattern matching against DO NOT rules extracted from the pack. False positives and false negatives are possible.
- Ground truth (running in the real environment for this domain) was not performed in this A/B run. The lexicon-development SKILL.md §3 requires ground-truth testing for full validation; this A/B is the first step.
- Token counts are measured from Ollama API response metadata (prompt_eval_count, eval_count).
- Pack injection adds 39834 chars (9959 tokens approx) to the prompt context.
