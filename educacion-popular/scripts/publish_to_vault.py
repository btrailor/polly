#!/usr/bin/env python3
"""Publish finished technique translations to the vault (03-Scrolls).

Each translated technique becomes one knowledge note with the vault's
frontmatter, linked back to the book corpus note and to its section. Notes are
named Title Case with spaces, per the vault conventions.

The vault's convention is that knowledge-note titles are claim-shaped, but a
catalogue of named techniques is an exception: the names are fixed by the
source book, and inventing a claim for each would misrepresent what the
technique is. So the title stays the book's technique name, and the note
carries the source attribution and section in frontmatter.

Usage:
    python3 scripts/publish_to_vault.py [--dry-run] [--limit N]
"""
import argparse
import json
import re
import shutil
import unicodedata
from datetime import date
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
VAULT = Path("/Volumes/polly-workspace/vault/03-Scrolls")
BOOK = "tecnicas-participativas"
RESULTS = PROJECT / "notes" / "BATCH-RESULTS.json"
INDEX = PROJECT / "notes" / "TOMO1-INDEX.json"

SECTION_NAMES = {
    1: "Dinamicas de animacion",
    2: "Tecnicas de analisis general",
    3: "Ejercicios de abstraccion",
    4: "Ejercicios de comunicacion",
    5: "Dinamicas de organizacion y planificacion",
}

FRONTMATTER = """---
title: "{title}"
created: {date}
updated: {date}
domain: scrolls
stage: knowledge
tags:
  - popular-education
  - participatory-technique
  - {tag}
aliases:
  - "{alt}"
source: "Vargas Vargas, Laura y Bustillos de Nunez, Graciela. Tecnicas participativas para la educacion popular, Tomo I. ALFORJA, 1984."
---

# {title}

{body}
"""

LIST_RE = re.compile(r"^\s*[-*]\s+")


def strip_accents(text):
    up = unicodedata.normalize("NFD", text)
    return "".join(c for c in up if unicodedata.category(c) != "Mn")


def title_case(name):
    """Title Case with spaces, keeping small words lowercase.

    Handles a leading inverted question mark: "¿quién empezó el movimiento"
    becomes "¿Quién Empezó el Movimiento", not "¿quién Empezó el Movimiento".
    """
    small = {"a", "an", "the", "de", "del", "la", "el", "y", "en", "por", "para", "con", "sin"}
    prefix = ""
    if name.startswith(("¿", "¡")):
        prefix = name[0]
        name = name[1:]
    words = name.split()
    out = []
    for i, w in enumerate(words):
        low = w.lower()
        if i not in (0, len(words) - 1) and low in small:
            out.append(low)
        else:
            out.append(low.capitalize())
    return prefix + " ".join(out)


def safe_filename(name):
    cleaned = re.sub(r'[\\/:*?"<>|]', "", name).strip()
    return cleaned or "Untitled"


def build_body(md_text, section_label, code):
    """Turn the emitted markdown into note prose."""
    lines = md_text.split("\n")
    # Drop the leading heading - the note's own H1 is the title.
    body = []
    for ln in lines:
        if ln.startswith("# ") and not body:
            continue
        body.append(ln)
    text = "\n".join(body).strip()

    header = (
        f"*From {section_label}, section {code} of* "
        f"*Técnicas participativas para la educación popular* "
        f"*(Vargas Vargas and Bustillos de Núñez, ALFORJA, 1984).*\n\n"
    )
    return header + text


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    if not RESULTS.exists():
        raise SystemExit(f"no batch results at {RESULTS} - run translate_book.py first")

    results = json.loads(RESULTS.read_text(encoding="utf-8"))["results"]
    index = {t["n"]: t for t in json.loads(INDEX.read_text(encoding="utf-8"))["techniques"]}

    passed = [r for r in results if r["status"] == "pass"]
    if args.limit:
        passed = passed[: args.limit]

    print(f"publishing {len(passed)} technique notes to {VAULT}\n")

    published = []
    for r in passed:
        n = r["n"]
        meta = index.get(n, {})
        page_id = r.get("page_id")
        md_path = PROJECT / "output" / BOOK / f"{page_id}.en.md"
        if not md_path.exists():
            print(f"[{n}] SKIP: no output at {md_path.name}")
            continue

        title_es = meta.get("title_es", r["title"])
        note_title = title_case(title_es)
        alt = title_es

        section = meta.get("section", 1)
        section_label = SECTION_NAMES.get(section, "Dinamicas")
        code = meta.get("code") or f"{section}.{n}"
        tag = strip_accents(section_label.lower()).replace(" ", "-")

        body = build_body(md_path.read_text(encoding="utf-8"), section_label, code)
        content = FRONTMATTER.format(
            title=note_title.replace('"', "'"),
            date=date.today().isoformat(),
            tag=tag,
            alt=alt.replace('"', "'"),
            body=body,
        )

        fname = safe_filename(note_title) + ".md"
        dest = VAULT / fname

        if args.dry_run:
            print(f"[{n}] would write {fname} ({len(content)} chars)")
        else:
            if dest.exists():
                shutil.copy(dest, dest.with_suffix(".md.bak"))
            dest.write_text(content, encoding="utf-8")
            print(f"[{n}] wrote {fname} ({len(content)} chars)")
        published.append({"n": n, "file": fname, "title": note_title})

    print(f"\n{'='*60}")
    print(f"published {len(published)} notes")
    if not args.dry_run:
        out = PROJECT / "notes" / "PUBLISHED.json"
        out.write_text(json.dumps(published, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"-> {out}")


if __name__ == "__main__":
    main()
