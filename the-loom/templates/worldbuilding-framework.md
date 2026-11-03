# Worldbuilding Framework

> A structured template for building fictional worlds, derived from the
> Worldbuilding Corpus (8 books by A. Trevena) indexed in the `worldbuilding`
> RAG collection. This is a **skeleton** — section headings, brief descriptions,
> and placeholder prompts. The full framework synthesis comes in Phase 2.

## How to Use This Framework

1. Work through domains in any order — they interconnect.
2. Use the prompts as starting points, not checklists.
3. Query the `worldbuilding` RAG collection for deeper guidance on any domain:
   ```
   curl -s -X POST http://127.0.0.1:4201/search \
     -H "Content-Type: application/json" \
     -d '{"query": "<your topic>", "collection": "worldbuilding", "top_k": 5}'
   ```
4. Not every domain applies to every world. Skip what doesn't serve the story.
5. The "Info Dumping" warning applies to all domains — reveal through story, not exposition.

---

## 1. Genre and Setting

Establish the genre, tone, and narrative register of your world.

- What genre(s) are you working in? (fantasy, sci-fi, dystopia, post-apocalypse, hybrid)
- What is the overall tone? (grimdark, hopeful, mythic, grounded, satirical)
- What is the narrative register? (epic, intimate, literary, pulpy)
- What existing genre tropes will you use, subvert, or avoid?
- *See: 30 Days of Worldbuilding (Day 1); How to Make Myths and Mountains (Genre Tropes); How to Destroy the World (The Genre Problem)*

---

## 2. Geography and Landscape

The physical world: terrain, climate, resources, and natural features.

### 2.1 Cartography
- Draw your map. Where are the major landmasses, water bodies, and borders?
- What geographic features shape the story? (mountains, rivers, deserts, forests, coastlines)
- How does the landscape constrain travel, communication, and conflict?

### 2.2 Climate and Seasons
- What is the climate in each region? How do seasons vary?
- How does climate shape agriculture, architecture, and daily life?
- Are there extreme weather events or climate anomalies?

### 2.3 Natural Resources
- What resources are abundant, scarce, or contested?
- Where are water sources? How are they used and controlled?
- What natural predators or hazards exist?
- Are there magical materials or resources unique to this world?

### 2.4 Flora and Fauna
- What farmed animals exist? What do people eat?
- What wild species matter to the story?
- Are there fantastical creatures? How do they fit the ecosystem?

*See: 30 Days of Worldbuilding (Days 2-11); How to Make Myths and Mountains (Your World's Landscape, Natural Resources)*

---

## 3. Societies and Civilisations

The social architecture: types of societies, governance, and social structures.

### 3.1 Society Types
- What type(s) of society exist? (nomadic tribes, city-states, theocratic kingdoms, merchant republics, warrior cultures, matriarchal societies, magocratic empires, agrarian communities, seafaring cultures, shamanistic tribes)
- How do neighbouring societies interact? (trade, war, diplomacy, cultural exchange)
- What historical forces shaped these society types?

### 3.2 Government and Law
- What is the government structure? (monarchy, republic, theocracy, council, etc.)
- How are leaders chosen? (election, inheritance, divine right, magical power)
- What are the laws? Who enforces them? How are disputes resolved?
- What is the justice system? (courts, trials, punishments, sanctuary)

### 3.3 Social Structures
- What are the class divisions? How does social mobility work?
- What are the family structures? (nuclear, extended, clan, matriarchal, patriarchal)
- What are the gender roles? How rigid or fluid are they?
- What are the expectations and norms around age, status, and identity?

### 3.4 Economy and Trade
- What currency or exchange systems exist?
- What are the major trade routes? What goods flow along them?
- How is wealth distributed? What does poverty look like?
- What is the relationship between economics and power?

*See: Forging Worlds (all chapters); 30 Days of Worldbuilding (Days 6, 12-14, 17-21); How to Make Myths and Mountains (Economy and Trade, Social Structures)*

---

## 4. Culture

The lived experience of people in your world: arts, food, daily life, values.

### 4.1 Arts and Popular Culture
- What art forms exist? (music, visual art, literature, performance)
- What is "popular culture" vs "high culture"? Who consumes each?
- What stories, songs, or legends do ordinary people share?

### 4.2 Food and Leisure
- What do people eat? How is food prepared, shared, and valued?
- What do people do for fun? (sports, games, festivals, social gatherings)
- What holidays and festivals exist? What do they celebrate or commemorate?

### 4.3 Values and Norms
- What are the "big values" of this culture? (honour, freedom, piety, knowledge)
- What is considered moral vs immoral? Who defines this?
- What are common superstitions?
- What constitutes bad manners or insults?
- Who are the cultural heroes and villains?

### 4.4 Identity and Diversity
- How diverse is the society? (ethnic, religious, cultural, linguistic)
- How are different groups integrated or excluded?
- What prejudices exist? What inequalities?
- What subcultures or alternative lifestyles exist?

### 4.5 Life Milestones
- How is pregnancy, birth, and motherhood treated?
- What coming-of-age rituals exist?
- What are the rites of passage?
- How are love, romance, and sexuality expressed?
- What are the beauty, health, and fitness standards?

*See: How to Build a Culture (all chapters); How to Make Myths and Mountains (Building Cultures)*

---

## 5. History

The past that shaped the present: timelines, events, and how they're remembered.

### 5.1 Timeline Construction
- Create a timeline of major historical events.
- How far back does recorded history go?
- What are the turning points? (wars, discoveries, catastrophes, revolutions)

### 5.2 Impact of History
- How has history shaped society? (institutions, laws, customs)
- How has history shaped the physical world? (ruins, monuments, borders)
- How has history shaped individuals? (family legacies, personal trauma, inherited duties)

### 5.3 Historical Memory
- How is history preserved? (oral tradition, written records, monuments, artefacts)
- What history has been erased or forgotten? By whom? Why?
- How do different sides tell the same story? (truth, lies, propaganda)
- What historical memorials, buildings, or artefacts exist?

*See: How to Create History (all chapters); 30 Days of Worldbuilding (Days 28-30)*

---

## 6. Myth and Legend

The stories cultures tell about themselves: myths, monsters, and meaning.

### 6.1 Mythmaking
- What creation stories exist? Who tells them?
- What myths explain natural phenomena, cultural origins, or moral principles?
- How do myths serve as vehicles for messages and cultural values?
- How are myths kept alive? (oral tradition, sacred texts, festivals, art)

### 6.2 Monsters
- What monsters exist in your world? (humanoid, non-humanoid, metaphorical)
- What do monsters represent? (fear, otherness, nature, punishment)
- How do monsters affect the world and its characters?
- How are monsters created, encountered, and killed?

### 6.3 Prophecy and Omens
- Do prophecies exist? How are they received and interpreted?
- What omens does the culture recognise?
- How do prophecies drive character arcs and plot?

*See: How to Create History (Myths and Monsters sections); How to Make Myths and Mountains (Myths and Legends)*

---

## 7. Religion and Belief

How people understand the supernatural and structure their spiritual lives.

### 7.1 Belief Structures
- What religions exist? What are their core principles?
- How present is god/gods in daily life?
- What are the creation stories? How do they conflict or complement?
- What happens after death? (afterlife beliefs, rewards, punishments)

### 7.2 Religious Institutions
- How is religious hierarchy structured? How are leaders chosen?
- What sacred buildings exist? (temples, shrines, cathedrals)
- What sacred artefacts or texts exist?
- What rites and rituals are performed? When?
- What festivals are religious in origin?

### 7.3 Religion and Society
- How does religion influence government, law, and daily life?
- How are religion and magic related? (allied, opposed, indistinguishable)
- How is religion weaponised? (persecution, eradication, political tool)
- What prejudices exist based on belief? What exclusions?

### 7.4 Religious Experience
- What are the behaviour expectations and codes of conduct?
- What clothing, uniforms, or symbols mark believers?
- What is the role of education and instruction in religion?
- What are the initiation and coming-of-age ceremonies?

*See: From Sanctity to Sorcery (all chapters); 30 Days of Worldbuilding (Day 22); How to Make Myths and Mountains (Religions and Belief Systems)*

---

## 8. Magic Systems

The rules, costs, and cultural embedding of magic.

### 8.1 Foundations
- What is the source of magic? (innate, learned, divine, natural, forbidden)
- Who can use magic? How is magical ability detected and developed?
- What are the costs and limitations of magic? (physical, mental, social, spiritual)

### 8.2 Magic Types
- What types of magic exist? (elemental, nature, celestial, life/death, divination, ritual, mythic, arcane, time/space, chaos)
- How do different types interact or conflict?
- Are there cultural variants of the same magical tradition?

### 8.3 Magic and Society
- How does magic influence politics, economics, and warfare?
- Is magic public or hidden? Regulated or free?
- What prejudices exist against magic users?
- How do different cultures practice magic differently?

### 8.4 Magic and Religion
- Are magic and religion allied or opposed?
- Can magic be religious? Can religion be magical?
- How do belief structures and magic systems co-evolve?

*See: Crafting Magic (all chapters); From Sanctity to Sorcery (Religion and Magic sections); 30 Days of Worldbuilding (Day 23); How to Make Myths and Mountains (Magic Systems)*

---

## 9. Technology and Infrastructure

The built world: architecture, technology, and innovation.

### 9.1 Technology Level
- What is the general technology level? (stone age, medieval, industrial, digital, post-collapse)
- What technologies are unique to this world?
- How does technology interact with magic? (complementary, competing, indistinguishable)
- What is the pace of innovation? Who drives it?

### 9.2 Architecture and Urban Design
- What do buildings look like? (materials, styles, scale)
- How are cities, towns, and villages laid out?
- What infrastructure exists? (roads, bridges, aqueducts, sewers, walls)

### 9.3 Travel and Communication
- How do people travel? How long does it take?
- How is information shared? (couriers, signals, magical means)
- What are the trade routes and travel networks?
- How does cartography work in this world?

### 9.4 Medicine and Weaponry
- What medical knowledge exists? Who provides healing?
- What weapons exist? How is warfare conducted?
- How do medicine and weaponry reflect the technology level?

*See: 30 Days of Worldbuilding (Days 25-27); How to Make Myths and Mountains (Technology and Innovation, Architecture and Urban Design, Travel and Cartography)*

---

## 10. Collapse and Dystopia

For worlds that have fallen: endings, aftermath, and rebuilding.

### 10.1 The Catastrophe
- What caused the collapse? (natural disaster, war, plague, magical catastrophe, social decay, alien invasion, climate change)
- Was it sudden or gradual? How much warning was there?
- What survived? What was lost?

### 10.2 Post-Collapse World
- What does the landscape look like after? (ruins, regrowth, contamination)
- What social structures emerged from the wreckage?
- How is the pre-collapse world remembered? (mythologised, forgotten, revered)

### 10.3 Dystopian Structures
- What oppressive systems exist? (surveillance, caste systems, forced labour, thought control)
- How is inequality structured and maintained?
- What role does technology play in oppression or resistance?

### 10.4 Hope and Resistance
- Where is the hope? Who are the heroes?
- What character arcs drive the story toward change?
- How does the world redeem itself — or fail to?
- What does revolution look like? What follows it?

*See: How to Destroy the World (all chapters)*

---

## 11. Tropes and Narrative Integration

How worldbuilding serves story.

### 11.1 Tropes vs Cliches
- What genre tropes will you use deliberately?
- Which tropes have become cliches? How will you subvert or avoid them?
- What fresh angles can you bring to familiar territory?

### 11.2 Character as Worldbuilding
- How do characters embody the world's values, conflicts, and history?
- How is worldbuilding revealed through character arcs?
- What character types serve as worldbuilding vehicles? (the outsider, the mentor, the displaced person)

### 11.3 Story as Worldbuilding
- How is worldbuilding revealed through plot events rather than exposition?
- What conflicts emerge naturally from the world's structures?
- How does the world serve as a source of conflict?

### 11.4 Narrative Devices
- How will you avoid info-dumping?
- What is the learning curve for the reader?
- Which worldbuilding details does the reader actually need?

*See: All books (shared "Info Dumping" section); How to Destroy the World (Revealing Worldbuilding Through Character/Story); How to Make Myths and Mountains (Chosen One, Prophecies, The Rebellion, etc.)*

---

## Domain Coverage Cross-Reference

| Domain | 30 Days | Forging Worlds | Crafting Magic | Sanctity→Sorcery | Build a Culture | Create History | Destroy the World | Myths & Mountains |
|--------|---------|----------------|----------------|------------------|-----------------|----------------|-------------------|-------------------|
| Geography | ●●● | | | ● | | | ●● | ●●● |
| Societies | ●● | ●●● | | ●● | ● | | ●● | ●● |
| Culture | ●● | | | ●● | ●●● | | ● | ●● |
| History | ● | | | ● | | ●●● | ●● | ● |
| Myth | | | ● | ●● | | ●●● | | ●●● |
| Religion | ● | | | ●●● | | | | ●● |
| Magic | ● | | ●●● | ●●● | | | | ● |
| Technology | ● | | | | | | ● | ● |
| Collapse | | | | | | | ●●● | |
| Tropes | | | | | | ● | ●● | ●●● |

● = mentioned · ●● = significant coverage · ●●● = primary focus

---

## Pending — Phase 2 Synthesis

The following will be developed in Phase 2:
- Full prose guidance for each domain
- Cross-domain interaction patterns (e.g., how religion shapes culture, how magic shapes technology)
- Worked examples from the Underlight series
- Integration with the Loom's Incisive and Pensive retrieval modes
- World bible population workflow

---

*Framework derived from the Worldbuilding Corpus: 8 books by A. Trevena (182,676 words, 304 RAG chunks).
Generated 2026-09-11 as part of the Worldbuilding Suite Phase 1.*