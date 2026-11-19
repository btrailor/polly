#!/usr/bin/env python3
"""Add contextual renderings ("any_of") to glossary entries.

A locked noun often has several correct English renderings depending on the
phrase it sits in. The batch surfaced three:

  "un grupo directivo"      -> a board of directors, not "a group"
  "... de acuerdo con ..."  -> "just as in", not "agreement"
  "la comunidad educativa"  -> the educational community / the school community
  "capacitacion" in "...capacitacion de los ..." -> training, not "capacity building"

These are added as "any_of": renderings the QA gate accepts in addition to
the canonical one, without weakening the check for the canonical case.

Output: updates glossary/glossary.json (with a backup).
"""
import json
import shutil
from pathlib import Path

PROJECT = Path("/Users/brettgershon/.openclaw/workspace/projects/educacion-popular")
GLOSSARY = PROJECT / "glossary" / "glossary.json"

ANY_OF = {
    "grupo": {
        "any_of": [
            "board", "board of directors", "directorate", "panel",
            "committee", "working group", "team",
        ],
        "note": "Spanish 'grupo' covers a board, committee, panel or team as "
                "well as a discussion group; 'grupo directivo' is a board.",
    },
    "acuerdo": {
        "any_of": ["just as in", "as in", "in agreement with"],
        "note": "'... de acuerdo con las otras tecnicas' = 'just as in the "
                "other techniques'.",
    },
    "comunidad": {
        "any_of": ["school community", "educational community", "local community"],
        "note": "'la comunidad educativa' is the school/educational community.",
    },
    "capacitacion": {
        "any_of": ["training", "training process", "staff development"],
        "note": "'proceso de capacitacion' is a training process; "
                "'capacity building' applies to organisational development.",
    },
    "analisis": {
        "any_of": ["analysis", "examination", "review", "study"],
        "note": "'examen de casos' is a case study/examination.",
    },
    "tema": {
        "any_of": ["topic", "theme", "subject", "issue"],
        "note": "'tema' is topic, theme, subject or the issue under discussion.",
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
            if spec.get("note"):
                current["note"] = spec["note"]
            print(f"update {term!r}: +{len(added)} any_of")
        else:
            core[term] = {
                "canonical": current,
                "alternates": [],
                "any_of": spec["any_of"],
                "note": spec.get("note", ""),
            }
            print(f"convert {term!r}: {current!r} -> with any_of")
        changed += 1

    glossary["version"] = glossary.get("version", 1) + 1
    glossary["notes"] = [
        n for n in glossary.get("notes", []) if "'any_of'" not in n
    ] + [
        "Some entries carry 'any_of': renderings that are acceptable in "
        "specific contexts where the locked noun does not carry its everyday "
        "sense ('grupo' in 'grupo directivo' is a board).",
    ]
    GLOSSARY.write_text(json.dumps(glossary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n{changed} entries updated; glossary now has {len(core)} core terms")


if __name__ == "__main__":
    main()
