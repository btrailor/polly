# Project: The Loom

> A long-term creative project: digest a targeted corpus of media, weave stories, and teach better ways of living through fiction.
> Founded 2026-07-15 by Brett Gershon.

## Mission

To produce a continuous, self-honing body of creative work — novels, short stories, fables, fairy tales, poems, songs, and mixed media — that:

1. **Digests** a targeted corpus of ebooks, media, and daily interactions
2. **Reconfigures** what is digested into new, unfurling imaginative articulations
3. **Teaches** lessons for better ways of living, rooted in:
   - Spiritual practices and Orthodox Christianity
   - DIY Punk Ethics
   - Autonomist ways of thinking (à la *Inhabit: Instructions for Autonomy*)
4. **Gleans** storytelling principles and craft lessons from the ebook corpus through targeted reading
5. **Riffs** in a daily rhythm, using the corpus as a perpetual well of inspiration
6. **Weaves** philosophical snippets from Brett's life and daily interactions into a cohesive tapestry

## Aesthetic & Philosophical Alignment

The body of work should be:
- Aesthetically aligned to how Brett thinks and approaches life
- Diverse, playful, and rich in insight
- Philosophically cohesive across diverse forms
- Both beautiful and functional — stories that teach without preaching

## Architecture (To Be Scoped)

### Ebook Library RAG
- Functioning ebook library as RAG-incorporated corpus
- Targeted reading ability (search for specific themes, craft techniques, philosophical concepts)
- Free exploration ability (serendipitous discovery within the corpus) — well-controlled but free
- **Status: SCOPING — spec to be developed through dialogue with Brett before implementation**

### Continuous Production Pipeline
- Crons and hooks for daily rhythm
- Self-honing design that develops over time
- Regular prompts to Brett for reflection and refinement
- Architecture that teaches Brett to weave stories by his own tongue

### Technical Stack (To Be Designed)
- Local-first (per Cloud Dependency Trap principle)
- RAG over ebook corpus (format TBD — epub/mobi/pdf extraction → embeddings → retrieval)
- Integration with existing Polly/OpeClaw infrastructure
- Output management and versioning for creative works

## Deliverables

1. **Ebook library RAG** — functioning, targeted, and explorable. Developed through scoped dialogue before implementation.
2. **Continuous production pipeline** — running in well-controlled, regularly maintained, autonomous fashion. Always developing, self-honing design.

## Definition of Done

The project is "done" when it is running in a well-controlled, regularly maintained, autonomous, and continuous fashion. It should be geared for always developing, self-honing design. (This is a perpetually evolving project — "done" means the loop is running, not that it produces a final artifact.)

## Related

- `principles/cloud-dependency-trap.md` — informs technical architecture (local-first)
- `principles/creative-mission.md` — the creative mandate
- Knowledge skill — existing retrieval layer for vault
- Ollama local models — Tier 0 for all generation and embedding work where possible