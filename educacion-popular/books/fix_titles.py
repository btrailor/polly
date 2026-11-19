#!/usr/bin/env python3
"""Correct the OCR-garbled technique titles in the index.

The table-of-contents text layer carries a few titles damaged beyond
automatic repair, and some come from letter-spaced display type in the book
itself. These titles become the vault note names, so they must be right.

Corrections are read against the technique's own body text.

Output: updates notes/TOMO1-INDEX.json (with a backup) and prints what changed.
"""
import json
import shutil
from pathlib import Path

PROJECT = Path("/Users/brettgershon/.openclaw/workspace/projects/educacion-popular")
INDEX = PROJECT / "notes" / "TOMO1-INDEX.json"

CORRECTIONS = {
    "amiyo secreto": "Amigo secreto",
    "unhombre de principios": "Un hombre de principios",
    "qui'tame la cola": "Quítame la cola",
    "altoy siga": "Alto y siga",
    "cuimto dramatizado": "Cuento dramatizado",
    "jui mjo (i(! rolf.'s": "Juego de roles",
    "i a pantomim.)": "La pantomima",
    "en n o revuelto ganancia de pescadores": (
        "En un revuelto ganancia de pescadores"
    ),
    "idioma lenquaie expri'sión": "Idioma, lenguaje, expresión",
    "ls historia": "La historia",
    "números chinos .": "Números chinos",
    "el luche de la planificación": "El juego de la planificación",
    "reconstrucción .": "Reconstrucción",
    "¿quién empezó el movimiento ?": "¿Quién empezó el movimiento?",
    "chocoljít'jtio": "Chocoljitos",
    "el c o r r e o": "El correo",
    "la d o b l e rueda": "La doble rueda",
    "u n h o m b r e d e p r i n c i p i o s": "Un hombre de principios",
    "se m u r i ó c h o c h e": "Se murió Chicho",
    "a m i y o secreto": "Amigo secreto",
    "las lanchas": "Las lanchas",
}


def norm(text):
    import unicodedata
    up = unicodedata.normalize("NFD", text.lower())
    up = "".join(c for c in up if unicodedata.category(c) != "Mn")
    import re
    return re.sub(r"[^a-z0-9]+", "", up)


def main():
    index = json.loads(INDEX.read_text(encoding="utf-8"))
    shutil.copy(INDEX, INDEX.with_suffix(".json.bak"))

    # Build a lookup keyed by the normalised garbled form.
    lookup = {norm(k): v for k, v in CORRECTIONS.items()}

    changed = 0
    for t in index["techniques"]:
        current = t["title_es"]
        key = norm(current)
        if key in lookup and lookup[key] != current:
            print(f"  {current!r} -> {lookup[key]!r}")
            t["title_es"] = lookup[key]
            t["title_es_original"] = current
            changed += 1

    index["count"] = len(index["techniques"])
    INDEX.write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n{changed} titles corrected")


if __name__ == "__main__":
    main()
