#!/usr/bin/env python3
"""Seed the glossary lock from the book's own technique titles.

Terminology consistency across 95 techniques only works if the lock is
populated BEFORE the bulk translation runs. The technique titles are the
book's most visible vocabulary, so they are the right starting point.

Each title is translated on its own, at low temperature, and added to
`core_terms` if it is not already locked. The script reports exactly what it
changed and writes a backup of the glossary first.

This is a one-time seeding step by the curator - the translation pipeline
itself never writes the glossary.

Output: updates glossary/glossary.json and writes notes/GLOSSARY-SEED.md
"""
import json
import os
import re
import shutil
import time
import urllib.request
from pathlib import Path

PROJECT = Path("/Users/brettgershon/.openclaw/workspace/projects/educacion-popular")
GLOSSARY = PROJECT / "glossary" / "glossary.json"
INDEX = PROJECT / "notes" / "TOMO1-INDEX.json"
OUTDIR = PROJECT / "books" / "tomo1-text"
REPORT = PROJECT / "notes" / "GLOSSARY-SEED.md"

BASE = "https://ollama.com/v1"
MODEL = "glm-5.2"

SYSTEM = (
    "You are a translator of Latin American popular-education literature. "
    "Translate a single Spanish technique name or pedagogical term into the "
    "standard English term used in participatory education literature. "
    "Output ONLY the English term - no quotes, no explanation, no alternatives. "
    "Keep it short, as a noun phrase or verb phrase. "
    "For example: 'dinamica de grupos' -> 'group dynamics'; "
    "'reglas del juego' -> 'ground rules'; "
    "'taller' -> 'workshop'; 'dinamica' -> 'group dynamic'."
)


def strip_accents(text):
    import unicodedata
    up = unicodedata.normalize("NFD", text)
    return "".join(c for c in up if unicodedata.category(c) != "Mn")


def call(messages, max_tokens=1200, temperature=0.1, retries=2):
    key = os.environ["OLLAMA_PRO_API_KEY"]
    body = json.dumps(
        {
            "model": MODEL,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
    ).encode()
    req = urllib.request.Request(
        BASE + "/chat/completions",
        data=body,
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + key},
    )
    last = None
    for attempt in range(retries + 1):
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                data = json.loads(r.read())
            ch = data["choices"][0]
            content = (ch.get("message") or {}).get("content") or ""
            if ch.get("finish_reason") == "length" or not content.strip():
                last = RuntimeError("truncated or empty response")
                time.sleep(2 ** attempt)
                continue
            return content.strip()
        except Exception as exc:  # noqa: BLE001
            last = exc
            time.sleep(2 ** attempt)
    raise RuntimeError(f"call failed: {last}")


def main():
    glossary = json.loads(GLOSSARY.read_text(encoding="utf-8"))
    core = glossary.setdefault("core_terms", {})
    index = json.loads(INDEX.read_text(encoding="utf-8"))

    # Candidate Spanish terms: the technique titles, plus their leading
    # significant words (which are often the reusable terms).
    candidates = []
    seen = set()
    for t in index["techniques"]:
        title = t["title_es"].strip()
        key = strip_accents(title.lower())
        if key and key not in seen:
            seen.add(key)
            candidates.append(title)

    # Terms already locked (accent-insensitive) are skipped.
    locked_keys = {strip_accents(k.lower()) for k in core}

    print(f"candidates: {len(candidates)}, already locked: {len(locked_keys)}")

    added = []
    for i, term in enumerate(candidates):
        key = strip_accents(term.lower())
        if key in locked_keys:
            continue
        try:
            en = call(
                [
                    {"role": "system", "content": SYSTEM},
                    {"role": "user", "content": term},
                ]
            )
        except Exception as exc:  # noqa: BLE001
            print(f"  [{i+1}/{len(candidates)}] FAILED {term!r}: {exc}")
            continue
        en = en.strip().strip('"').strip("'").split("\n")[0].strip()
        if not en or len(en) > 70:
            print(f"  [{i+1}/{len(candidates)}] rejected {term!r} -> {en!r}")
            continue
        core[key] = en
        locked_keys.add(key)
        added.append({"es": term, "en": en})
        print(f"  [{i+1}/{len(candidates)}] {term!r} -> {en!r}")

    # Backup then write.
    shutil.copy(GLOSSARY, GLOSSARY.with_suffix(".json.bak"))
    glossary["version"] = glossary.get("version", 1) + 1
    glossary["notes"] = [
        n for n in glossary.get("notes", [])
        if "technique titles" not in n
    ] + ["Technique titles seeded from the book itself (2026-11-19)."]
    GLOSSARY.write_text(json.dumps(glossary, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = ["# Glossary seed", "",
             f"Seeded {len(added)} terms from the book's 95 technique titles.", "",
             "| Spanish | English |", "|---|---|"]
    for a in added:
        lines.append(f"| {a['es']} | {a['en']} |")
    lines.append("")
    REPORT.write_text("\n".join(lines), encoding="utf-8")

    print(f"\nadded {len(added)} terms; glossary now has {len(core)} core terms")
    print(f"report -> {REPORT}")


if __name__ == "__main__":
    main()
