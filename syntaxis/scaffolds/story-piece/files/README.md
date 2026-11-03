# {{PROJECT_NAME}}

A creative writing piece generated from the Syntaxis `story-piece` scaffold.

## Structure

- `{{PROJECT_NAME}}.md` — the main piece file with frontmatter and body
- `.story-state.md` — draft progression tracker (scenes, craft patterns, revisions)
- `README.md` — this file

## Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `PROJECT_NAME` | `untitled` | Piece title (filename + frontmatter) |
| `FORM` | `short-story` | Creative form: short-story, novel-chapter, fable, poem, microfiction, concept-collage, song-lyric |
| `THEME` | (empty) | Thematic seed — a phrase, question, or emotional current |
| `CORPUS_SEED` | (empty) | Loom corpus passage or Pensive bridge note to ground the piece |

## Syntaxis Integrations

- **Pack:** `creative-prose` (all 7 pattern entries)
  - narrative-voice, scene-construction, prose-style, dialogue-craft, pacing-tension, thematic-resonance, character-interiority
  - injectMode: all
- **Hooks:** `prose-word-count` (non-blocking), `frontmatter-check` (blocking)
- **Codemap:** disabled (single-file creative piece)
- **Context budget:** sized for Muse Glimmer 262K window
  - packs: 12,000 tokens (all 7 patterns injected)
  - system: 2,000 tokens
  - conversation: 100,000 tokens
  - task: 8,000 tokens (corpus seed + prompt)
  - output: 78,000 tokens (generation reserve)

## Forms and Expected Structure

| Form | Word count | Structure |
|------|-----------|-----------|
| short-story | 1500–7500 | 1–3 scenes, self-contained arc |
| novel-chapter | 2000–5000 | scene-sequel rhythm, open or closed ending |
| fable | 500–2000 | parable structure, allegorical resonance |
| poem | open | image-driven, line-level music |
| microfiction | 100–1000 | single moment, compressed turn |
| concept-collage | open | fragmentary, associative logic |
| song-lyric | open | verses + chorus, rhythmic repetition |

## Workflow

1. Instantiate scaffold with PROJECT_NAME, FORM, THEME, and CORPUS_SEED.
2. The `creative-prose` pack patterns are pre-wired — load them for craft constraints.
3. Write the first draft in `{{PROJECT_NAME}}.md`.
4. Track scene progression and craft pattern application in `.story-state.md`.
5. The `frontmatter-check` hook validates frontmatter on save.
6. The `prose-word-count` hook reports word count (non-blocking).
7. Revise. Log revision passes in `.story-state.md`.

## Muse Glimmer Context Budget

Muse Glimmer 30B has a 262K token context window. This scaffold's budget allocation:

```
packs:       12,000 tokens  (7 creative-prose patterns, ~38K chars)
codemap:          0 tokens  (disabled)
system:        2,000 tokens  (framework instructions)
conversation: 100,000 tokens  (prior turns, corpus context)
task:          8,000 tokens  (corpus seed, prompt, instructions)
output:       78,000 tokens  (generation reserve — ~50K words)
─────────────────────────────
total:       200,000 tokens  (of 262K window, 62K headroom)
```

The 62K headroom accommodates Muse Glimmer's reasoning chain overhead (the model emits `reasoning_content` before `content`, consuming additional tokens). Generation `max_tokens` should be set to 4096+ for reasoning models.