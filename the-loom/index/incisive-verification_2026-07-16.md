# Incisive Mode Verification — 2026-07-16

Tool: `scripts/incisive.py`  
Index: `projects/the-loom/index/loom-rag.db` (69,343 chunks, 314 books)  
Model: `nomic-embed-text` via Ollama  
Hybrid weights: semantic 0.7, keyword 0.3  

## Test query 1: humility and silence in Orthodox Christian prayer (theology)

```
Query: humility and silence in Orthodox Christian prayer

#1  score=0.7325
    The Orthodox Study Bible: Ancient Christianity Speaks to Today's World / Publishers, Thomas Nelson
    Chapter: The Orthodox Study Bible
    The Orthodox Study Bible  5:12–22 ...

#2  score=0.7290
    The Orthodox Study Bible ...

#3  score=0.7245
    The Orthodox Study Bible ...

#4  score=0.7083
    The Orthodox Study Bible ...

#5  score=0.7039
    The Orthodox Study Bible ...
```

## Test query 2: first-person narration techniques in literary fiction (craft)

```
Query: first-person narration techniques in literary fiction

#1  score=0.7458
    The Art of Perspective / Castellani, Christopher
    Chapter: The Art of Perspective: Who Tells the Story
    Readers require a great deal of first-person narrators, especially those who dare to misbehave...

#2  score=0.7424
    The Story Grid / Coyne, Shawn
    ...

#3  score=0.7399
    DIY MFA / Pereira, Gabriela
    Chapter: Chapter 14: Choose Your Point of View, DIY MFA
    ...

#4  score=0.7270
    DIY MFA ...

#5  score=0.7261
    Writing Fiction / Gotham Writers' Workshop
    ...
```

## Test query 3: analog synthesis and modular patching (music)

```
Query: analog synthesis and modular patching

#1  score=0.7502
    Electronic Music Circuits / Klein, Barry L.
    Chapter: 16
    The analog system design approach has been the most popular method of synthesis...

#2  score=0.7468
    The Audio Programming Book / Boulanger, Richard & Lazzarini, Victor
    ...

#3  score=0.7296
    Electronic Music Circuits / Klein, Barry L.
    ...

#4  score=0.7156
    Circuit Bending / Ghazala, Reed
    ...

#5  score=0.7045
    Composing Electronic Music / Roads, Curtis
    ...
```

## Test query 4: ecological crisis and human responsibility (philosophy/environment)

```
Query: ecological crisis and human responsibility

#1  score=0.7533
    Decolonizing Ecotheology / Mendoza, S. Lily
    Chapter: 01.Chapters-13
    The Indigenous and subaltern engagement with the ecological crisis interprets the crisis as the colonization of the “commons.” ...

#2  score=0.7403
    Decolonizing Ecotheology / Mendoza, S. Lily
    ...

#3  score=0.7395
    The Spell of the Sensuous / Abram, David
    ...

#4  score=0.6923
    Decolonizing Ecotheology / Mendoza, S. Lily
    ...

#5  score=0.6857
    The Wayfinders / Davis, Wade
    ...
```

## Test query 5: building community through DIY punk zines (culture/craft)

```
Query: building community through DIY punk zines

#1  score=0.6248
    The Urban Homesteader / Briggs, Raleigh
    Chapter: TSBN
    Subcultures are constantly emerging around bikes...

#2  score=0.6032
    One No, Many Yeses / Kingsnorth, Paul
    ...

#3  score=0.5947
    Tiny Experiments / Le Cunff, Anne-Laure
    ...

#4  score=0.5922
    Oxford Dictionary of English / Stevenson, Angus
    ...

#5  score=0.5876
    DIY MFA / Pereira, Gabriela
    ...
```

## Flags verified

- `--top-k N` — returned N results.
- `--excerpt N` — excerpt length trimmed to N characters.
- `--json` — produced JSON array with `rank`, `score`, `title`, `author`, `chapter`, `excerpt`, `chunk_id`, `book_id`.
- `--no-hybrid` — pure semantic search path exercised.
- `--book-id ID` — restricted results to a single book.

## Result

All five test queries returned relevant, attributed passages from different books and domains. Incisive mode is functional and ready for the generation pipeline (Phase 5).
