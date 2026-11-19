#!/usr/bin/env python3
"""Translate the book's front matter through the same pipeline.

The front matter is the authors' own framework - why participatory
techniques, what role they play, what to keep in mind when using them, and
the taxonomy of technique types. It is separate from the 91 techniques and
was not part of the technique slicer.

This runs the same repair -> segment -> translate -> qa -> emit chain over
each front-matter section, then publishes each as a note in 03-Scrolls.

Usage:
    python3 scripts/translate_frontmatter.py [--dry-run] [--only N]
"""
import argparse
import json
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
BOOK = "tecnicas-participativas"
PIPELINE = PROJECT / "scripts" / "pipeline.py"
FRONTMATTER = PROJECT / "books" / "frontmatter"
INDEX = FRONTMATTER / "index.json"

# English titles for the front-matter sections.
TITLES = {
    "introduccion": "Introduction",
    "uso-y-papel-de-las-tecnicas": "The Role We Give to Participatory Techniques",
    "elementos-a-tomar-en-cuenta": "Things to Keep in Mind When Using the Techniques",
    "tipos-de-tecnicas": "Types of Techniques",
}


def run(args, timeout=1800):
    proc = subprocess.run(
        [sys.executable, str(PIPELINE), *args],
        capture_output=True, text=True, timeout=timeout, cwd=str(PROJECT),
    )
    return proc.returncode, proc.stdout, proc.stderr


def slugify(text, maxlen=44):
    up = unicodedata.normalize("NFD", text.lower())
    ascii_text = up.encode("ascii", "ignore").decode()
    s = re.sub(r"[^a-z0-9]+", "-", ascii_text).strip("-")
    return s[:maxlen].strip("-")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--only", type=int, default=0)
    args = ap.parse_args()

    if not INDEX.exists():
        raise SystemExit(f"no front-matter index at {INDEX}")
    index = json.loads(INDEX.read_text(encoding="utf-8"))["sections"]

    results = []
    for sec in index:
        if args.only and sec["n"] != args.only:
            continue
        slug = sec["slug"]
        src = FRONTMATTER / sec["file"]
        if not src.exists():
            print(f"[{sec['n']}] SKIP {slug}: source missing")
            continue

        page_id = f"fm-{sec['n']:02d}-{slugify(slug)}"
        raw = PROJECT / "inbox" / f"{page_id}.raw.txt"
        raw.write_text(src.read_text(encoding="utf-8"), encoding="utf-8")

        if args.dry_run:
            print(f"[{sec['n']}] would translate {slug} -> {page_id}")
            continue

        rc, out, err = run(["--book", BOOK, "repair", "--input", str(raw), "--page-id", page_id])
        if rc != 0:
            print(f"[{sec['n']}] FAIL repair {slug}: {err.strip()[-200:]}")
            results.append({"n": sec["n"], "slug": slug, "status": "repair_failed"})
            continue

        es_path = PROJECT / "pages" / BOOK / f"{page_id}.es.txt"
        rc, out, err = run(["--book", BOOK, "segment", "--input", str(es_path), "--page-id", page_id])
        if rc != 0:
            print(f"[{sec['n']}] FAIL segment {slug}: {err.strip()[-200:]}")
            results.append({"n": sec["n"], "slug": slug, "status": "segment_failed"})
            continue

        seg_path = PROJECT / "pages" / BOOK / f"{page_id}.segments.json"
        rc, out, err = run(["--book", BOOK, "translate", "--input", str(seg_path), "--page-id", page_id])
        if rc != 0:
            print(f"[{sec['n']}] FAIL translate {slug}: {err.strip()[-200:]}")
            results.append({"n": sec["n"], "slug": slug, "status": "translate_failed"})
            continue

        en_json = PROJECT / "output" / BOOK / f"{page_id}.en.json"
        rc, out, err = run(["--book", BOOK, "qa", "--input", str(en_json)])
        if rc != 0:
            print(f"[{sec['n']}] QA FAIL {slug}")
            for line in out.splitlines():
                if line.strip().startswith("-") or "Overall" in line:
                    print(f"      {line.strip()}")
            results.append({"n": sec["n"], "slug": slug, "status": "qa_failed"})
            continue

        rc, out, err = run(["--book", BOOK, "emit", "--input", str(en_json), "--page-id", page_id])
        if rc != 0:
            print(f"[{sec['n']}] FAIL emit {slug}")
            results.append({"n": sec["n"], "slug": slug, "status": "emit_failed"})
            continue

        title = TITLES.get(slug, slug.replace("-", " ").title())
        print(f"[{sec['n']}] PASS {slug} -> {title}")
        results.append({
            "n": sec["n"], "slug": slug, "title": title, "status": "pass",
            "page_id": page_id,
        })

    if args.dry_run:
        return

    out_path = PROJECT / "notes" / "FRONTMATTER-RESULTS.json"
    out_path.write_text(json.dumps({"results": results}, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    passed = sum(1 for r in results if r["status"] == "pass")
    print(f"\n{passed}/{len(results)} front-matter sections translated")
    print(f"-> {out_path}")


if __name__ == "__main__":
    main()
