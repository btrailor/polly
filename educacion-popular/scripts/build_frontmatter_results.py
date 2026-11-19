#!/usr/bin/env python3
"""Rebuild notes/FRONTMATTER-RESULTS.json from what is on disk.

Running translate_frontmatter.py with --only overwrites the results file with
just that section. This rebuilds it from the actual outputs and QA reports, so
the publisher sees every section.

Usage:
    python3 scripts/build_frontmatter_results.py
"""
import json
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
BOOK = "tecnicas-participativas"
INDEX = PROJECT / "books" / "frontmatter" / "index.json"
RESULTS = PROJECT / "notes" / "FRONTMATTER-RESULTS.json"

TITLES = {
    "introduccion": "Introduction",
    "uso-y-papel-de-las-tecnicas": "The Role We Give to Participatory Techniques",
    "elementos-a-tomar-en-cuenta": "Things to Keep in Mind When Using the Techniques",
    "tipos-de-tecnicas": "Types of Techniques",
}


def main():
    index = json.loads(INDEX.read_text(encoding="utf-8"))["sections"]
    out_dir = PROJECT / "output" / BOOK
    qa_dir = PROJECT / "notes" / BOOK

    results = []
    for sec in index:
        slug = sec["slug"]
        page_id = f"fm-{sec['n']:02d}-{slug}"
        md = out_dir / f"{page_id}.en.md"
        qa = qa_dir / f"{page_id}.qa.md"
        if not md.exists():
            results.append({"n": sec["n"], "slug": slug, "status": "missing"})
            continue
        passed = qa.exists() and "Overall: PASS" in qa.read_text(encoding="utf-8")
        results.append({
            "n": sec["n"],
            "slug": slug,
            "title": TITLES.get(slug, slug.replace("-", " ").title()),
            "status": "pass" if passed else "qa_failed",
            "page_id": page_id,
        })

    RESULTS.write_text(json.dumps({"results": results}, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    passed = sum(1 for r in results if r["status"] == "pass")
    print(f"{passed}/{len(results)} front-matter sections translated and QA-passing")
    for r in results:
        print(f"  {r['n']}. {r['slug']}: {r['status']}")


if __name__ == "__main__":
    main()
