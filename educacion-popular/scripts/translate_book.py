#!/usr/bin/env python3
"""Translate every technique in the book through the pipeline.

Drives the existing pipeline stages over all 95 techniques:

    repair -> segment -> translate -> qa -> emit -> glossary-diff

Each technique is independent, so a failure in one is recorded and the run
continues; the summary at the end reports exactly which techniques reached
QA PASS and which did not. Nothing is silently skipped.

Usage:
    python3 scripts/translate_book.py [--limit N] [--start N] [--only ID]
"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
SCRIPTS = PROJECT / "scripts"
INDEX = PROJECT / "notes" / "TOMO1-INDEX.json"
BOOK = "tecnicas-participativas"
PIPELINE = SCRIPTS / "pipeline.py"


def slugify(text, maxlen=48):
    import re
    import unicodedata
    up = unicodedata.normalize("NFD", text.lower())
    up = "".join(c for c in up if unicodedata.category(c) != "Mn")
    s = re.sub(r"[^a-z0-9]+", "-", up).strip("-")
    return s[:maxlen].strip("-")


def run(args, timeout=1800):
    proc = subprocess.run(
        [sys.executable, str(PIPELINE), *args],
        capture_output=True,
        text=True,
        timeout=timeout,
        cwd=str(PROJECT),
    )
    return proc.returncode, proc.stdout, proc.stderr


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0, help="stop after N techniques")
    ap.add_argument("--start", type=int, default=1, help="1-based index to start at")
    ap.add_argument("--only", help="translate just this index number")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument(
        "--reprocess",
        action="store_true",
        help="redo repair/segment/translate for techniques that already have "
             "output (use after a pipeline fix changes the segmentation)",
    )
    args = ap.parse_args()

    index = json.loads(INDEX.read_text(encoding="utf-8"))
    techniques = index["techniques"]

    if args.only:
        techniques = [t for t in techniques if t["n"] == args.only]
    else:
        techniques = [t for t in techniques if t["n"] >= args.start]
    if args.limit:
        techniques = techniques[: args.limit]

    print(f"translating {len(techniques)} techniques\n")

    inbox = PROJECT / "inbox"
    inbox.mkdir(exist_ok=True)

    results = []
    t0 = time.time()

    for t in techniques:
        n = t["n"]
        title = t["title_es"]
        src = PROJECT / "books" / "tomo1-text" / t["file"]
        if not src.exists():
            print(f"[{n}] SKIP {title!r}: source file missing ({t['file']})")
            results.append({"n": n, "title": title, "status": "missing_source"})
            continue

        page_id = f"{n:03d}-{slugify(title)}"

        # Skip a technique that already has an output and a passing QA report.
        # Lets a re-run continue where it stopped without redoing work.
        existing_md = PROJECT / "output" / BOOK / f"{page_id}.en.md"
        existing_qa = PROJECT / "notes" / BOOK / f"{page_id}.qa.md"
        if existing_md.exists() and existing_qa.exists() and not args.reprocess:
            if "Overall: PASS" in existing_qa.read_text(encoding="utf-8"):
                print(f"[{n}] SKIP {title!r} (already translated, QA PASS)")
                results.append({"n": n, "title": title, "status": "pass",
                                "page_id": page_id, "skipped": True})
                continue

        raw = inbox / f"{page_id}.raw.txt"
        raw.write_text(src.read_text(encoding="utf-8"), encoding="utf-8")

        if args.dry_run:
            print(f"[{n}] would translate {title!r} -> {page_id}")
            continue

        # repair
        rc, out, err = run(
            ["--book", BOOK, "repair", "--input", str(raw), "--page-id", page_id]
        )
        if rc != 0:
            print(f"[{n}] FAIL repair {title!r}: {err.strip()[-200:]}")
            results.append({"n": n, "title": title, "status": "repair_failed",
                            "detail": err.strip()[-300:]})
            continue

        es_path = PROJECT / "pages" / BOOK / f"{page_id}.es.txt"

        # segment
        rc, out, err = run(
            ["--book", BOOK, "segment", "--input", str(es_path), "--page-id", page_id]
        )
        if rc != 0:
            print(f"[{n}] FAIL segment {title!r}: {err.strip()[-200:]}")
            results.append({"n": n, "title": title, "status": "segment_failed",
                            "detail": err.strip()[-300:]})
            continue

        seg_path = PROJECT / "pages" / BOOK / f"{page_id}.segments.json"

        # translate
        rc, out, err = run(
            ["--book", BOOK, "translate", "--input", str(seg_path), "--page-id", page_id]
        )
        if rc != 0:
            print(f"[{n}] FAIL translate {title!r}: {err.strip()[-200:]}")
            results.append({"n": n, "title": title, "status": "translate_failed",
                            "detail": err.strip()[-300:]})
            continue

        en_json = PROJECT / "output" / BOOK / f"{page_id}.en.json"

        # qa
        rc, out, err = run(["--book", BOOK, "qa", "--input", str(en_json)])
        qa_pass = rc == 0
        if not qa_pass:
            print(f"[{n}] QA FAIL {title!r}")
            results.append({"n": n, "title": title, "status": "qa_failed",
                            "detail": out.strip()[-400:]})
            continue

        # emit
        rc, out, err = run(
            ["--book", BOOK, "emit", "--input", str(en_json), "--page-id", page_id]
        )
        if rc != 0:
            print(f"[{n}] FAIL emit {title!r}: {err.strip()[-200:]}")
            results.append({"n": n, "title": title, "status": "emit_failed",
                            "detail": err.strip()[-300:]})
            continue

        # glossary-diff (never blocks the technique)
        run(["--book", BOOK, "glossary-diff", "--input", str(en_json)])

        print(f"[{n}] PASS {title!r} ({len(out)} bytes)")
        results.append({"n": n, "title": title, "status": "pass", "page_id": page_id})

    if args.dry_run:
        return

    ok = [r for r in results if r["status"] == "pass"]
    bad = [r for r in results if r["status"] != "pass"]
    print(f"\n{'='*60}")
    print(f"translated {len(ok)}/{len(results)}  ({time.time()-t0:.0f}s)")
    if bad:
        print(f"\nfailures ({len(bad)}):")
        for b in bad:
            print(f"  [{b['n']}] {b['title']!r}  {b['status']}")

    out = PROJECT / "notes" / "BATCH-RESULTS.json"
    out.write_text(
        json.dumps({"results": results, "passed": len(ok), "total": len(results)},
                   ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"\nresults -> {out}")


if __name__ == "__main__":
    main()
