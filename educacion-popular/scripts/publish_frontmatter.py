#!/usr/bin/env python3
"""Publish the translated front matter to the vault (03-Scrolls).

The front matter is the authors' own framework, not a technique, so it gets
its own notes with the same frontmatter convention as the techniques.

Also links the front-matter notes from the Popular Education corpus note,
alongside the technique links.

Usage:
    python3 scripts/publish_frontmatter.py [--dry-run]
"""
import argparse
import json
import re
import shutil
import unicodedata
from datetime import date
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
BOOK = "tecnicas-participativas"
VAULT = Path("/Volumes/polly-workspace/vault/03-Scrolls")
RESULTS = PROJECT / "notes" / "FRONTMATTER-RESULTS.json"
CORPUS = VAULT / "Popular Education Theory Corpus.md"

FRONTMATTER = """---
title: "{title}"
created: {date}
updated: {date}
domain: scrolls
stage: knowledge
tags:
  - popular-education
  - participatory-methods
  - front-matter
aliases:
  - "{alt}"
source: "Vargas Vargas, Laura y Bustillos de Nunez, Graciela. Tecnicas participativas para la educacion popular, Tomo I. ALFORJA, 1984."
---

# {title}

*From the front matter of* *Técnicas participativas para la educación popular* *(Vargas Vargas and Bustillos de Núñez, ALFORJA, 1984).*

{body}
"""


def slugify(text, maxlen=44):
    up = unicodedata.normalize("NFD", text.lower())
    ascii_text = up.encode("ascii", "ignore").decode()
    s = re.sub(r"[^a-z0-9]+", "-", ascii_text).strip("-")
    return s[:maxlen].strip("-")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if not RESULTS.exists():
        raise SystemExit(f"no front-matter results at {RESULTS}")
    results = json.loads(RESULTS.read_text(encoding="utf-8"))["results"]
    passed = [r for r in results if r["status"] == "pass"]

    published = []
    for r in passed:
        page_id = r["page_id"]
        md = PROJECT / "output" / BOOK / f"{page_id}.en.md"
        if not md.exists():
            print(f"skip {r['slug']}: no output at {md.name}")
            continue
        title = r["title"]
        body = "\n".join(
            ln for ln in md.read_text(encoding="utf-8").split("\n")
            if not ln.startswith("# ")
        ).strip()
        content = FRONTMATTER.format(
            title=title,
            alt=r["slug"].replace("-", " "),
            date=date.today().isoformat(),
            body=body,
        )
        dest = VAULT / f"{title}.md"
        if args.dry_run:
            print(f"would write {dest.name} ({len(content)} chars)")
        else:
            if dest.exists():
                shutil.copy(dest, dest.with_suffix(".md.bak"))
            dest.write_text(content, encoding="utf-8")
            print(f"wrote {dest.name} ({len(content)} chars)")
        published.append({"title": title, "file": dest.name})

    if not args.dry_run:
        out = PROJECT / "notes" / "FRONTMATTER-PUBLISHED.json"
        out.write_text(json.dumps(published, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\npublished {len(published)} front-matter notes")


if __name__ == "__main__":
    main()
