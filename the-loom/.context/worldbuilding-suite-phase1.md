# Worldbuilding Suite — Phase 1 Report

> Generated: 2026-09-11
> Status: COMPLETE

## 1. Epub Extraction

### Source
- **Directory:** `/Users/brettgershon/Desktop/World Building Corpus/`
- **Files found:** 8 epub files (all by A. Trevena)
- **Duplicates:** 0 (only one version of "30 Days of Worldbuilding" was present)
- **Cleanup:** Removed `.DS_Store`. No `.epub.download` partial directories found.

### Extraction Method
- **Script:** `scripts/extract_worldbuilding.py` (new, adapted from `extract.py` patterns for local files)
- **Method:** Python `zipfile` + `BeautifulSoup` with `lxml` parser for HTML content within epubs
- **OPF parsing:** Reads spine order from OPF to preserve chapter sequence
- **Output:** `index/extracted/worldbuilding/{book_slug}/` with `meta.json` + `full.txt`
- **Failures:** 0

### Extracted Books

| # | Title | Words | Chapters | Chunks |
|---|-------|-------|----------|--------|
| 1 | 30 Days of Worldbuilding | 20,449 | 43 | 34 |
| 2 | Crafting Magic | 12,160 | 19 | 20 |
| 3 | Forging Worlds | 12,798 | 18 | 21 |
| 4 | From Sanctity to Sorcery | 22,675 | 46 | 38 |
| 5 | How to Build a Culture | 32,721 | 44 | 54 |
| 6 | How to Create History | 23,178 | 43 | 39 |
| 7 | How to Destroy the World | 27,979 | 39 | 46 |
| 8 | How to Make Myths and Mountains | 30,716 | 43 | 52 |
| **Total** | | **182,676** | **295** | **304** |

### Extraction Manifest
- `index/extracted/worldbuilding/extraction-manifest.json`

---

## 2. RAG Collection: `worldbuilding`

### Configuration
- **Collection name:** `worldbuilding`
- **Embedding model:** BAAI/bge-large-en (via sentence-transformers, 1024-dim, cosine-normalized)
- **Index type:** FAISS HNSW (inner product metric)
- **Chunking:** 750-word target, 150-word overlap (same as `chunk.py`)

### Why bge-large-en instead of nomic-embed-text
The Loom's `embed.py` uses `nomic-embed-text` (768-dim) via Ollama for its own `loom-rag.db`. However, the Knowledge Skill's query engine, FAISS index, and all existing collections (vault, library_technical, etc.) use `bge-large-en` (1024-dim). To make the `worldbuilding` collection queryable through the Knowledge Skill API at `localhost:4201`, it must use the same embedding model.

### Files Created
- `~/.openclaw/skills/knowledge/worldbuilding.db` — SQLite (GraphStore schema)
- `~/.openclaw/skills/knowledge/worldbuilding.faiss` — FAISS HNSW index

### Collections Registry
- `~/.openclaw/skills/knowledge/collections.json` updated with `worldbuilding` collection and stats.
- Valid JSON confirmed. Existing collections (vault, library_technical, syntaxis_packs, wiki) untouched.

### Verification
- API health check: `worldbuilding` collection shows `ready: true`
- Test query: `"worldbuilding magic systems"` → 3 DIRECT results (scores 0.902, 0.884, 0.881)
- Test query: `"creating cultures and societies for fiction"` → 3 DIRECT results (scores 0.898, 0.897, 0.892)
- All queries via: `curl -s -X POST http://127.0.0.1:4201/search -H "Content-Type: application/json" -d '{"query": "...", "collection": "worldbuilding", "top_k": 5}'`

### Stats
- **Notes (books):** 8
- **Chunks:** 304
- **Vectors:** 304
- **Dimensions:** 1024
- **Build time:** 11.4 seconds

### Bridge Script
- `scripts/build_worldbuilding_collection.py` (new, modeled on `loom_bridge.py`)

---

## 3. Content Assessment

### 3.1 30 Days of Worldbuilding (20,449 words, 43 chapters, 34 chunks)

**Structure:** Day-by-day workbook format. 30 sequential "days" each covering one worldbuilding topic, plus introduction, "Worldbuilding Basics" boilerplate, info-dumping advice, and ideas dump.

**Key Topics:** A compressed tour through the full worldbuilding process — genre/setting, geography (map, water, landscape, resources, climate), biology (species, food, animals, predators), society (capital, trade, government, education, law, economics, family, gender, employment, class), belief (religion, magic, festivals), technology (medicine, weaponry), and history (wars, social change, historic events).

**Notable Features:** Structured as a 30-day program. Each "day" is a short focused section with questions to prompt brainstorming. Contains the shared "Worldbuilding Basics" boilerplate and "A Word on Info Dumping" section. Has an "Ideas Dump" section for notes.

### 3.2 Crafting Magic (12,160 words, 19 chapters, 20 chunks)

**Structure:** Categorical survey of magic types. No exercises, no "Worldbuilding Basics" boilerplate (shorter format book).

**Key Topics:** Foundations of magic systems, then chapters on specific magic types: elemental, nature, celestial, life/death, divination/prophecy, ritual/symbolic, mythic, arcane/forbidden, time/space, chaos, and cultural variants.

**Notable Features:** Most focused of the corpus — a single-domain reference. No front-matter boilerplate. Pure content. Good for quick reference on magic system design. Covers how different cultures might practice the same magical tradition differently.

### 3.3 Forging Worlds (12,798 words, 18 chapters, 21 chunks)

**Structure:** Society-type catalogue. Each chapter profiles one type of fantasy civilisation.

**Key Topics:** Foundations of fantasy civilisations, then profiles: nomadic tribes, city-states, theocratic kingdoms, merchant republics, warrior cultures, matriarchal societies, magocratic empires, agrarian communities, seafaring cultures, shamanistic tribes. Ends with "Tying Everything Together."

**Notable Features:** Like Crafting Magic, this is a focused single-domain reference without the guidebook boilerplate. Each society type is a template to adapt. Good for quick reference on societal design. No exercises or ideas dump.

### 3.4 From Sanctity to Sorcery (22,675 words, 46 chapters, 38 chunks)

**Structure:** Full guidebook format. Explores the intersection of religion and magic — how they coexist, influence society, and are weaponised.

**Key Topics:** Religion and magic alongside each other, how society influences both, how both influence society, weaponisation, persecution, growth/decline, environmental interaction, diversity, monopolies, exclusivity, names/titles, symbols, founders, foremost principles, consequences/limitations, divine presence, creation stories, myths/superstitions, sacred buildings, artefacts, texts, rites/rituals, festivals, hierarchy, uniforms, behaviour codes, gender roles, prejudice, education, initiation, coming of age, punishment, afterlife.

**Notable Features:** The deepest treatment of the religion-magic intersection. Contains the shared "Worldbuilding Basics" boilerplate, info-dumping advice, and ideas dump. Heavy on prompting questions throughout. This is the most comprehensive single-volume treatment of belief structures in the corpus.

### 3.5 How to Build a Culture (32,721 words, 44 chapters, 54 chunks)

**Structure:** Full guidebook format. The largest book in the corpus. Comprehensive culture-building reference.

**Key Topics:** Arts, popular/high culture, communication, food, leisure, holidays, money/wealth, charity/welfare, patriotism, diversity, integration/exclusion, news/media, secrets/conspiracies, big values, expectations/norms, morality, aspirations, superstitions, insults, heroes/villains, subcultures, family structures, pregnancy/birth/motherhood, coming of age, rites of passage, love/romance, sexuality, gender, health/beauty standards, universal fears.

**Notable Features:** Largest book (32K words, 54 chunks). Most question-rich — 479 question marks. Covers the broadest range of cultural topics. Contains the shared boilerplate and ideas dump. The primary reference for culture-building.

### 3.6 How to Create History (23,178 words, 43 chapters, 39 chunks)

**Structure:** Full guidebook format. Covers history creation plus myth-making and monster creation.

**Key Topics:** Timeline creation, making history "work hard" (societal, institutional, physical, personal impact), historical memorials, buildings, artefacts, erased history, two sides to every story, truth/lies/propaganda, how myths are made, historical connection, myths and messages, exploiting fear, winners/losers, how myths affect world and characters, keeping myths alive, how monsters are made, humanoid/non-humanoid monsters, appearance/gender/sexuality, monsters as mirrors, monsters and messages, the food chain, killing monsters.

**Notable Features:** Actually covers three domains: history, myth-making, and monster creation. The myth and monster sections are substantial and unique (not duplicated elsewhere). Contains the shared boilerplate and ideas dump.

### 3.7 How to Destroy the World (27,979 words, 39 chapters, 46 chunks)

**Structure:** Full guidebook format. Focused on dystopia and post-apocalypse worldbuilding.

**Key Topics:** Tropes vs cliches, dystopian/post-apocalyptic tropes, genre problems, fear trends, making monsters, zombie genre, creating histories, mapping futures, backwards engineering, natural/man-made disasters, metaphor/social commentary, hope and heroes, survivor creation, character arcs and world arcs, revealing worldbuilding through character/story, world as conflict source, future societies (society, inequality, oppressive governments, generational conflict, technology), climate change (solarpunk/cli-fi), redemption, revolution/retribution/resolution.

**Notable Features:** The only book covering dystopia and post-apocalypse. Strong on narrative integration — how to reveal worldbuilding through character and story rather than exposition. Contains the shared boilerplate and ideas dump. Most relevant to the Underlight series (post-collapse setting).

### 3.8 How to Make Myths and Mountains (30,716 words, 43 chapters, 52 chunks)

**Structure:** Full guidebook format. The most general/overview book — covers the widest range of worldbuilding domains.

**Key Topics:** Tropes vs cliches, genre tropes, world landscape, races/species, building cultures, social structures, languages/dialects/symbols, natural resources/magical materials, economy/trade, architecture/urban design, technology/innovation, religions/belief systems, myths/legends, rituals/festivals/traditions, magic systems, travel/exploration/cartography, then a long section on narrative tropes (chosen one, prophecies, magical artefact, elderly mentor, lost civilisations, guilds/factions/secret societies, the underworld, ancient evils, epic monsters, blood ties/family feuds, armies/warfare, the rebellion, fall of emires, the last stand, journey/trials/transformation).

**Notable Features:** Second-largest book (30K words, 52 chunks). Functions as a general-purpose worldbuilding overview — touches most domains. The second half is a trope catalogue, which overlaps with How to Destroy the World's trope sections. Contains the shared boilerplate and ideas dump.

### Overlap and Duplication Assessment

**Shared Boilerplate (6 of 8 books):**
The following books all contain the identical "Worldbuilding Basics" introduction section: 30 Days, From Sanctity to Sorcery, How to Build a Culture, How to Create History, How to Destroy the World, How to Make Myths and Mountains. This ~2,000-word section explains that worldbuilding exists in all genres, not just SF/F. It is duplicated content.

**Shared "Info Dumping" Section (6 of 8 books):**
Same 6 books share an "A Word on Info Dumping and Learning Curves" section. This appears to be very short (just a heading transition to the Ideas Dump).

**Shared "Ideas Dump" Section (6 of 8 books):**
Same 6 books end with an "Ideas Dump" section — a space for the reader to write notes.

**Content Overlap:**
- **Geography:** Covered in 30 Days (Days 2-11) and How to Make Myths (landscape, resources). Minimal overlap — 30 Days is more granular, Myths & Mountains is more overview.
- **Culture:** Covered in How to Build a Culture (comprehensive) and How to Make Myths (overview chapter). Minimal overlap — the dedicated book is much deeper.
- **History:** Covered in How to Create History (comprehensive) and 30 Days (Days 28-30, brief). Minimal overlap.
- **Myth:** Covered in How to Create History (myth-making chapters) and How to Make Myths (myths and legends chapter). Some overlap — both discuss how myths are made and their function.
- **Religion:** Covered in From Sanctity to Sorcery (comprehensive) and How to Make Myths (religions chapter). Minimal overlap — the dedicated book is much deeper.
- **Magic:** Covered in Crafting Magic (dedicated), From Sanctity to Sorcery (intersection with religion), 30 Days (Day 23, brief), and How to Make Myths (magic systems chapter). Some overlap between Crafting Magic and From Sanctity to Sorcery, but different angles.
- **Tropes:** Covered in How to Destroy the World (dystopian/post-apoc tropes) and How to Make Myths (fantasy tropes). Different domains, minimal overlap.
- **Societies:** Covered in Forging Worlds (society types) and 30 Days (government, economy, etc.). Different approaches — Forging Worlds profiles types, 30 Days covers components.

**Conclusion:** The Trevena books share boilerplate (Worldbuilding Basics, Info Dumping, Ideas Dump) but have minimal content overlap in their substantive chapters. Each book covers a distinct domain with some expected cross-references. The corpus is well-structured as a series of complementary references.

### Domain Coverage Map

| Domain | Primary Reference(s) | Secondary Reference(s) |
|--------|---------------------|----------------------|
| Geography | 30 Days (Days 2-11), How to Make Myths | How to Destroy the World |
| Societies | Forging Worlds, 30 Days | How to Make Myths |
| Culture | How to Build a Culture | 30 Days, How to Make Myths |
| History | How to Create History | 30 Days, How to Destroy the World |
| Myth | How to Create History (myth chapters) | How to Make Myths |
| Religion | From Sanctity to Sorcery | How to Make Myths, 30 Days |
| Magic | Crafting Magic, From Sanctity to Sorcery | 30 Days, How to Make Myths |
| Technology | 30 Days, How to Make Myths | How to Destroy the World |
| Collapse/Dystopia | How to Destroy the World | — |
| Tropes | How to Make Myths, How to Destroy the World | How to Create History |

---

## 4. Framework Skeleton

- **Location:** `~/.openclaw/workspace/projects/the-loom/worldbuilding-framework.md`
- **Size:** ~15,000 bytes
- **Structure:** 11 domains, each with sub-sections, brief descriptions, and placeholder prompts
- **Domains:** Genre/Setting, Geography, Societies, Culture, History, Myth, Religion, Magic, Technology, Collapse/Dystopia, Tropes/Narrative Integration
- **Includes:** Domain coverage cross-reference table mapping domains to source books
- **RAG integration:** Each domain section references the source books and suggests querying the `worldbuilding` collection

---

## 5. Underlight World Bible Skeleton

- **Location:** `/Volumes/polly-workspace/vault/Projects/The Loom/Stories/Underlight/`
- **Files:** 12 (README.md, world-bible.md, 10 domain templates)
- **Structure:**
  ```
  Underlight/
  ├── README.md              — what it is, how it connects, RAG query reference
  ├── world-bible.md         — entry point / index with wikilinks to all domains
  ├── geography/             — maps, terrain, climate, resources, the data center
  ├── societies/             — the tribe, governance, economy, social structure
  ├── culture/               — arts, food, values, language, oral tradition
  ├── history/               — timeline, the collapse, pre-collapse world, memory
  ├── myth/                  — creation stories, monsters, prophecies, liturgy stories
  ├── religion/              — the liturgy, belief structures, rituals, taboos, the schism
  ├── magic/                 — the Touch, archive walks, costs, stored minds
  ├── technology/            — the data center, artifacts, infrastructure
  ├── characters/            — Sestet, Cael, Vera, Marcus Venn, the tribe
  └── collapse/              — the catastrophe, what was lost, what survived, hope
  ```
- **Templates:** Each domain template contains Underlight-specific prompts derived from the series arc (e.g., "What is the Touch?", "What caused the collapse?", "What is the schism about?"). Templates include checkbox items for key decisions that need to be made.
- **Obsidian integration:** World bible index uses wikilinks for navigation. Templates are designed to be split into individual notes as they're populated.

---

## 6. Issues and Blockers

### No Issues
- All 8 epubs extracted successfully
- RAG collection built and verified
- No extraction failures or garbled text
- Knowledge Skill API discovered the new collection automatically (no restart needed)
- collections.json is valid JSON with both vault and worldbuilding collections

### Minor Notes
- The "Worldbuilding Basics" boilerplate is duplicated across 6 books (counted in word counts but not problematic for RAG — it provides consistent context)
- The "Ideas Dump" sections at the end of 6 books contain large amounts of trailing content (possibly back-matter). This was included in the extraction but doesn't affect RAG quality significantly.
- Wonderbook (Jeff Vandermeer) is not yet on disk. The collection is designed so it can be added later by running the extraction + bridge scripts on the new epub.
- The embedding model mismatch between the Loom's `loom-rag.db` (nomic-embed-text, 768-dim) and the Knowledge Skill's `worldbuilding.db` (bge-large-en, 1024-dim) is by design — the worldbuilding collection needs to be compatible with the Knowledge Skill API, not the Loom's internal index.

---

## 7. Files Created/Modified

### Scripts Created
1. `~/.openclaw/workspace/projects/the-loom/scripts/extract_worldbuilding.py` — local epub extraction
2. `~/.openclaw/workspace/projects/the-loom/scripts/build_worldbuilding_collection.py` — bridge to Knowledge Skill

### Extraction Output
3. `~/.openclaw/workspace/projects/the-loom/index/extracted/worldbuilding/extraction-manifest.json`
4-11. `~/.openclaw/workspace/projects/the-loom/index/extracted/worldbuilding/{8 book dirs}/meta.json + full.txt`

### RAG Collection
12. `~/.openclaw/skills/knowledge/worldbuilding.db` — SQLite (GraphStore)
13. `~/.openclaw/skills/knowledge/worldbuilding.faiss` — FAISS HNSW index

### Config Modified
14. `~/.openclaw/skills/knowledge/collections.json` — added worldbuilding collection + stats

### Framework
15. `~/.openclaw/workspace/projects/the-loom/worldbuilding-framework.md` — framework skeleton

### Underlight World Bible
16. `/Volumes/polly-workspace/vault/Projects/The Loom/Stories/Underlight/README.md`
17. `/Volumes/polly-workspace/vault/Projects/The Loom/Stories/Underlight/world-bible.md`
18-27. `/Volumes/polly-workspace/vault/Projects/The Loom/Stories/Underlight/{10 domains}/'-template.md`

### Reports
28. `~/.openclaw/workspace/projects/the-loom/.context/worldbuilding-suite-phase1.md` (this file)

### Files NOT Modified
- `extract.py`, `chunk.py`, `embed.py` — untouched (new scripts written instead)
- `loom-rag.db` — untouched (separate index)
- `library_technical.db/.faiss` — untouched
- `vault.db/.faiss` — untouched
- `wiki.db/.faiss` — untouched
- `syntaxis_packs.db/.faiss` — untouched

---

## 8. Recommendations for Phase 2

### Full Framework Synthesis
1. **Populate each domain** with full prose guidance, drawing on the RAG collection for depth. Query the `worldbuilding` collection for each domain to extract the best guidance.
2. **Add cross-domain interaction patterns** — how religion shapes culture, how magic shapes technology, how history shapes myth. These connections are implicit in the corpus but not made explicit.
3. **Add worked examples** from the Underlight series to make the framework concrete.
4. **Integrate with Incisive and Pensive modes** — add framework-specific query templates that a writer can use during worldbuilding sessions.

### World Bible Population
5. **Start with the magic system** — the Touch, Archive Walks, and costs are the most story-critical elements. The framework skeleton's magic template has the most specific prompts.
6. **Then geography + technology** — the data center as physical space grounds everything else.
7. **Then religion + myth** — the Liturgy is the cultural expression of the technology, and it drives the schism (Book 2).
8. **Then history + collapse** — the cause of the collapse and what survived shapes the entire world.
9. **Then culture + societies** — these emerge from the above.
10. **Characters can be populated in parallel** — the Quarry project already has character files.

### RAG Enhancements
11. **Add Wonderbook when available** — run `extract_worldbuilding.py` then `build_worldbuilding_collection.py` on the new epub. The scripts are idempotent and will add the new book to the collection.
12. **Consider deduplication of the "Worldbuilding Basics" boilerplate** — 6 copies of the same ~2,000-word section are in the RAG. This is not harmful (provides consistent context) but could be deduplicated if precision matters more than recall.
13. **Integrate with the Loom's Incisive mode** — add a `--collection worldbuilding` option to `incisive.py` so it can query the Knowledge Skill API alongside its own `loom-rag.db` queries.

### Workflow Integration
14. **Create a worldbuilding session script** — similar to `scene-dispatcher.py` but for worldbuilding work. It would load the framework, the world bible state, and query the RAG collection for relevant guidance before generating world bible entries.
15. **Add world bible to story-tracker context** — `story-tracker.py` should read the Underlight world bible alongside the story-specific files when assembling context for a writing session.