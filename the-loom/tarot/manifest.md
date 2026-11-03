# Tarot Deck Manifest — The Loom

> The Loom's tarot encoding. All 78 cards, explicitly encoded for LLM-synthesized relational readings.

## Purpose

This directory contains the per-card knowledge base for the Loom's Daily Draw mechanism. Each card is encoded with enough texture, relational structure, and semantic depth that an LLM reading the encoding can produce genuinely relational interpretations — not just "this card means X," but "this card in this position in relation to that card means something specific."

The encoding is the foundation. Everything else — the draw mechanism, the synthesis layer, the cron, the delivery — is plumbing around it. A shallow encoding produces shallow readings. A rich encoding gives the LLM the material it needs to produce something that feels like a real reading, not a keyword lookup.

## Directory Structure

```
tarot/
├── manifest.md              ← this file
├── schema.json              ← the per-card JSON schema (documentation)
├── major-arcana-1.json      ← cards 0–11 (Fool through Justice)
├── major-arcana-2.json      ← cards 12–21 (Hanged Man through World)
├── minor-wands.json         ← full Wands suit (14 cards: Ace through King)
├── minor-cups.json          ← full Cups suit (14 cards: Ace through King)
├── minor-swords.json       ← full Swords suit (14 cards: Ace through King)
├── minor-pentacles.json    ← full Pentacles suit (14 cards: Ace through King)
└── spreads.md               ← spread definitions (initial: The Daily Loom)
```

## Encoding Schema

Each card is a JSON object with these fields:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | string | yes | Unique identifier: `major-XX` or `minor-<suit>-<number>` |
| `name` | string | yes | Full card name |
| `arcana` | string | yes | `"major"` or `"minor"` |
| `number` | integer | yes | 0–21 for major arcana; 1–14 for minor (Ace=1, Page=11, Knight=12, Queen=13, King=14) |
| `suit` | string | null | `"Wands"`, `"Cups"`, `"Swords"`, `"Pentacles"` for minor; `null` for major |
| `element` | string | null | Elemental association. Wands=fire, Cups=water, Swords=air, Pentacles=earth. Major arcana have per-card elements or "all". |
| `numerological_correspondence` | string | null | For minor arcana: the major arcana card this number corresponds to, with a note on how the correspondence manifests in this suit. `null` for major arcana. |
| `court_personality_mode` | string | null | For court cards (Page/Knight/Queen/King): the personality mode of engaging with the suit's element. `null` for non-court cards. |
| `keywords` | array | yes | 5–7 keywords that capture the card's semantic range |
| `thematic_domains` | array | yes | 4–7 thematic domains the card operates within |
| `meaning_upright` | string | yes | Rich, textured description of the upright meaning. Not a keyword — the texture of the card. |
| `meaning_inverted` | string | yes | The inverted meaning — not opposite, but blocked/internalized/shadow. What happens when the card's energy cannot flow freely. |
| `prose_description` | string | yes | A prose paragraph capturing the card's quality. This is the field the LLM reads for texture. It should evoke the card, not just describe it. |

## Spreads

Three spreads, nested by cadence:

| Cadence | Spread | Cards | Purpose |
|---------|--------|-------|----------|
| Daily | The Daily Loom | 3 | Generative prompt for the writing day |
| Weekly | The Crossing | 5 | Deeper reading surfacing unconscious and contextual forces |
| Monthly | The Story Mirror | 7 | Structural diagnostic of the story's architecture |

See `spreads.md` for full position definitions, relational structures, and design rationale.

### The Daily Loom (3-card)
1. **The Thread** — the active energy already in motion
2. **The Friction** — the complicating force that creates productive tension
3. **The Loom** — what the meeting of Thread and Friction can produce

### The Crossing (5-card, weekly)
1. **The Thread** — same as daily
2. **The Friction** — same as daily
3. **What Is Beneath** — unconscious material driving the work
4. **What Is Above** — the story's relationship to its larger context
5. **The Loom** — synthesis of all four

### The Story Mirror (7-card, monthly)
1. **The Protagonist** — the character's current state on the page
2. **The Antagonist** — the opposing force (not necessarily a villain)
3. **The Ground** — the setting/world as a living force
4. **The Wound** — the central conflict's deepest layer
5. **The Turn** — the turning point the story is approaching
6. **The Price** — what the resolution costs
7. **The Echo** — what the story leaves behind in the reader

The three spreads form a nested hierarchy: the Daily Loom's Thread and Friction also appear in The Crossing, and The Crossing's Loom is the seed of The Story Mirror's Protagonist. Each cadence zooms out further — from the scene (daily) to the week's forces (weekly) to the story's structure (monthly).

## Deck Statistics

- **Total cards:** 78 (22 major + 56 minor)
- **Total encoding size:** ~205 KB
- **Average per card:** ~2,690 bytes
- **All cards validated:** correct IDs, required fields present, text richness thresholds met, keyword/domain counts in range

## Status

### Complete
- ✅ All 22 major arcana encoded (Fool through World)
- ✅ Full Wands suit (14 cards: Ace through King) — fire
- ✅ Full Cups suit (14 cards: Ace through King) — water
- ✅ Full Swords suit (14 cards: Ace through King) — air
- ✅ Full Pentacles suit (14 cards: Ace through King) — earth
- ✅ Daily Loom spread defined (Thread / Friction / Loom)
- ✅ JSON schema documented
- ✅ All 78 cards validated

### Remaining (Build Phase)
- Draw mechanism (card selection + orientation)
- Synthesis layer (LLM reading via Polly-Router + story-tracker integration + Incisive corpus query)
- Cron automation and delivery
- Draws archive (`projects/the-loom/draws/YYYY-MM-DD.md`)

## Design Principles (from STATE.md Scoping Decision #7)

1. **Tarot is explicitly encoded** — not hidden or abstracted. The system holds the full structure.
2. **LLM synthesis via Polly-Router** — local model, not cloud API.
3. **The system reads the spread relationally** — not 78 independent one-liners. Numerological resonance, elemental domain, and inversion semantics all feed the reading.
4. **Human is the recipient, not the reader** — Brett receives a formatted reading.
5. **Story-state informed** — the synthesis bridges the pure draw to current story state via story-tracker.
6. **No injection into generation pipeline** — the draw is a prompt, not a directive.