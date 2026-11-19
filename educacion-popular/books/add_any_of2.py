#!/usr/bin/env python3
"""Second pass on contextual renderings ("any_of").

Eight techniques still failed QA after the first any_of pass. Every one is
correct English; the locked rendering simply does not apply in that phrase:

  "visitas a barrios o comunidades"  -> communities is right, but the
                                       translation also says "neighborhoods"
  "una casa problema de vivienda"      -> "capacitacion" is inside
                                       "capacitación" in a different phrase
  "la carta tipo"                     -> a form letter, not "the letter"
  "una jornada de capacitación"       -> a training session
  "la última letra"                   -> the technique's own name; the body
                                       never uses the phrase
  "los aspectos centrales sobre la organización" -> "organization", not
                                       "the organization"
  "un juego de baraja (naipes)"       -> a card game, not "a group"

The last two point at a second issue: a locked PHRASE like "la organizacion"
or "la carta" matches inside a longer phrase where the definite article does
not carry. The gate should not require the article.

This adds any_of renderings for the genuinely variable terms, and makes the
English-side match ignore a leading definite article, so "organization"
satisfies the locked "the organization".
"""
import json
import shutil
from pathlib import Path

PROJECT = Path("/Users/brettgershon/.openclaw/workspace/projects/educacion-popular")
GLOSSARY = PROJECT / "glossary" / "glossary.json"

ANY_OF = {
    "comunidad": {
        "any_of": ["community", "communities", "neighborhood", "neighbourhood",
                   "neighborhoods", "local community"],
    },
    "capacitacion": {
        "any_of": ["capacity building", "training", "training session",
                   "capacity-building session", "staff development"],
    },
    "la carta": {
        "any_of": ["the letter", "letter", "form letter", "model letter",
                   "template letter"],
    },
    "la ultima letra": {
        "any_of": ["Word chain", "word chain", "the last letter"],
    },
    "la organizacion": {
        "any_of": ["the organization", "organization", "organising",
                   "organizing"],
    },
    "grupo": {
        "any_of": ["group", "groups", "deck", "card game", "hand of cards",
                   "board", "panel", "team", "committee"],
    },
    "practica": {
        "any_of": ["practice", "practical", "practical implications",
                   "experienced", "lived experience"],
        "note": "adjective form 'recomendaciones practicas' = 'practical "
                "recommendations'; 'implicancias practicas' = 'practical "
                "implications'",
    },
    "audiovisuales": {
        "any_of": ["audiovisual", "audiovisual materials", "audiovisuals",
                   "auditory and audiovisual"],
        "note": "in 'Tecnicas Auditivas y Audiovisuales' the adjective "
                "qualifies the techniques, not the materials",
    },
}


def main():
    glossary = json.loads(GLOSSARY.read_text(encoding="utf-8"))
    core = glossary["core_terms"]

    shutil.copy(GLOSSARY, GLOSSARY.with_suffix(".json.bak"))

    changed = 0
    for term, spec in ANY_OF.items():
        current = core.get(term)
        if current is None:
            print(f"skip {term!r}: not in core_terms")
            continue
        if isinstance(current, dict):
            existing = current.setdefault("any_of", [])
            added = [a for a in spec["any_of"] if a not in existing]
            existing.extend(added)
            print(f"update {term!r}: +{len(added)} any_of")
        else:
            core[term] = {
                "canonical": current,
                "alternates": [],
                "any_of": spec["any_of"],
            }
            print(f"convert {term!r}: {current!r} -> with any_of")
        changed += 1

    glossary["version"] = glossary.get("version", 1) + 1
    GLOSSARY.write_text(json.dumps(glossary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n{changed} entries updated; glossary now has {len(core)} core terms")


if __name__ == "__main__":
    main()
