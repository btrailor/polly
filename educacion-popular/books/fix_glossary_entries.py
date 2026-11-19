#!/usr/bin/env python3
"""Correct glossary entries seeded from technique titles.

Seeding translated each technique title in isolation, without the body text.
That produces a wrong rendering whenever the title is a pun or the technique's
meaning only shows in its procedure.

Known case: "el asesino" was seeded as "Wink murder" - the model reached for
the technique's game mechanic. The technique is a murder mystery where
conspirators wink at victims; "el asesino" is simply "the murderer". In the
body it appears as "los asesinos", "denunciar a quien crea que es un asesino",
so the locked rendering must be "the murderer".

This script prints every seeded entry alongside its title context so the
suspect ones can be reviewed, and applies the corrections below.

Output: updates glossary/glossary.json (with a backup) and prints a review
table.
"""
import json
import shutil
from pathlib import Path

PROJECT = Path("/Users/brettgershon/.openclaw/workspace/projects/educacion-popular")
GLOSSARY = PROJECT / "glossary" / "glossary.json"
INDEX = PROJECT / "notes" / "TOMO1-INDEX.json"

# Corrections: spanish key -> (english, reason)
CORRECTIONS = {
    "el asesino": (
        "the murderer",
        "The seed reached for the game's mechanic (winking). The body uses "
        "'los asesinos', 'denunciar a ... es un asesino' - it means the "
        "murderer, plain and simple.",
    ),
    "canasta revuelta": (
        "the jumbled basket",
        "The technique is a fruit-basket game: participants name a pineapple "
        "or an orange, the basket is shuffled, and a name is called out. "
        "'Mixed basket' loses the fruit-basket mechanic.",
    ),
    "pozo de la realidad": (
        "the well of reality",
        "The technique has the group drop cards or objects into a well-like "
        "container to synthesise an analysis and judge what relates to the "
        "topic. 'Reality well' reads as a typo.",
    ),
    "la doble rueda": (
        "the double wheel",
        "A literal 'la doble rueda' - two concentric wheels of people. "
        "'Concentric circles' drops the wheel and loses the mechanism.",
    ),
    "el alambre pelado": (
        "the bare wire",
        "Kept as a literal phrase; the technique has participants pass a bare "
        "wire or thread to connect a group.",
    ),
}


def main():
    glossary = json.loads(GLOSSARY.read_text(encoding="utf-8"))
    core = glossary["core_terms"]

    print("=== seeded entries worth reviewing (technique titles) ===")
    index = json.loads(INDEX.read_text(encoding="utf-8"))
    titles = [t["title_es"].strip().lower() for t in index["techniques"]]
    seeded = [k for k in core if k in titles]
    print(f"{len(seeded)} of {len(core)} core terms are technique titles\n")

    for k in sorted(seeded):
        v = core[k]
        shown = v["canonical"] if isinstance(v, dict) else v
        alts = v.get("alternates", []) if isinstance(v, dict) else []
        flag = "  <-- CORRECTED" if k in CORRECTIONS else ""
        print(f"  {k:42} -> {shown}{'  alts=' + str(alts) if alts else ''}{flag}")

    print("\n=== applying corrections ===")
    shutil.copy(GLOSSARY, GLOSSARY.with_suffix(".json.bak"))
    changed = 0
    for term, (english, reason) in CORRECTIONS.items():
        current = core.get(term)
        if current is None:
            print(f"  {term!r}: not present, skipping")
            continue
        if isinstance(current, dict):
            current["canonical"] = english
        else:
            core[term] = english
        core.setdefault("_corrections", {})[term] = reason
        print(f"  {term!r} -> {english!r}")
        print(f"      {reason}")
        changed += 1

    glossary["version"] = glossary.get("version", 1) + 1
    glossary["notes"] = [
        n for n in glossary.get("notes", []) if "seeded from the book itself" not in n
    ] + [
        "Technique titles seeded from the book itself (2026-11-19); entries "
        "corrected after review against the body text. Corrections are "
        "recorded under _corrections.",
    ]
    GLOSSARY.write_text(json.dumps(glossary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n{changed} entries corrected")


if __name__ == "__main__":
    main()
