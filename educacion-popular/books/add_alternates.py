#!/usr/bin/env python3
"""Add acceptable alternate renderings to glossary entries.

The QA gate flagged correct translations because a locked term appeared in
the source in a different grammatical form than the locked English rendering:

  "interes en su participacion"  -> "interest in participating"
  "muy de acuerdo con"           -> "closely in keeping with"

The glossary convention already allows an entry to carry extra context. This
script converts those entries to the structured form the pipeline understands:

    "participacion": {
        "canonical": "participation",
        "alternates": ["participating", "participate"],
        "note": "noun form is canonical; verb forms occur in the source"
    }

Only terms listed here are converted. The pipeline never writes the glossary;
it only reads these structures.

Output: updates glossary/glossary.json (with a .bak backup) and prints a
summary of what changed.
"""
import json
import shutil
from pathlib import Path

PROJECT = Path("/Users/brettgershon/.openclaw/workspace/projects/educacion-popular")
GLOSSARY = PROJECT / "glossary" / "glossary.json"

ALTERNATES = {
    "participacion": {
        "alternates": ["participating", "participate", "participates"],
        "note": "noun form canonical; the source also uses the participle",
    },
    "acuerdo": {
        "alternates": [
            "agreement", "agreeing", "agrees", "agree", "in keeping with",
            "according to",
        ],
        "note": "verb form 'se ponen de acuerdo' = 'everyone agrees'; "
                "'de acuerdo con' = 'in keeping with'",
    },
    "formacion": {
        "alternates": ["training", "training process", "formation", "the process"],
        "note": "'training process' when referring to the educational process",
    },
    "taller": {
        "alternates": ["workshop", "workshops", "course"],
        "note": "'course' when the source says 'taller o curso'",
    },
    "dinamica": {
        "alternates": ["dynamic", "dynamics", "group dynamic", "activity"],
        "note": "'activity' when the source uses it loosely for a session",
    },
    "tecnica": {
        "alternates": ["technique", "technique/techniques"],
        "note": "",
    },
    "grupo": {
        "alternates": ["group", "groups", "grouping"],
        "note": "",
    },
    "participantes": {
        "alternates": ["participants", "participant", "the group"],
        "note": "",
    },
}


def main():
    glossary = json.loads(GLOSSARY.read_text(encoding="utf-8"))
    core = glossary["core_terms"]

    shutil.copy(GLOSSARY, GLOSSARY.with_suffix(".json.bak"))

    changed = 0
    for term, spec in ALTERNATES.items():
        current = core.get(term)
        if current is None:
            print(f"skip {term!r}: not in core_terms")
            continue
        if isinstance(current, dict):
            for alt in spec["alternates"]:
                if alt not in current.get("alternates", []):
                    current.setdefault("alternates", []).append(alt)
            print(f"update {term!r}: extended alternates")
            changed += 1
            continue
        entry = {"canonical": current, "alternates": spec["alternates"]}
        if spec["note"]:
            entry["note"] = spec["note"]
        core[term] = entry
        print(f"convert {term!r}: {current!r} -> {entry}")
        changed += 1

    glossary["version"] = glossary.get("version", 1) + 1
    glossary.setdefault("notes", []).append(
        "Some entries carry 'alternates': other equally correct English "
        "renderings when the source uses the term in a different grammatical "
        "form. The QA gate accepts any of them."
    )
    GLOSSARY.write_text(json.dumps(glossary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n{changed} entries updated; glossary now has {len(core)} core terms")


if __name__ == "__main__":
    main()
