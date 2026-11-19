#!/usr/bin/env python3
"""Build notes/BATCH-RESULTS.json from what is actually on disk.

The batch runner writes that file, but it can also be rebuilt from the
existing outputs so the vault publisher can run over a partial or resumed
batch.

A technique counts as translated when its .en.md exists AND its QA report
says PASS.
"""
import json
import re
import unicodedata
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
BOOK = "tecnicas-participativas"
INDEX = PROJECT / "notes" / "TOMO1-INDEX.json"
RESULTS = PROJECT / "notes" / "BATCH-RESULTS.json"


def slugify(text, maxlen=48):
    up = unicodedata.normalize("NFD", text.lower())
    ascii_text = up.encode("ascii", "ignore").decode()
    s = re.sub(r"[^a-z0-9]+", "-", ascii_text).strip("-")
    return s[:maxlen].strip("-")


def main():
    index = json.loads(INDEX.read_text(encoding="utf-8"))
    out_dir = PROJECT / "output" / BOOK
    qa_dir = PROJECT / "notes" / BOOK

    results = []
    for t in index["techniques"]:
        page_id = f"{t['n']:03d}-{slugify(t['title_es'])}"
        md = out_dir / f"{page_id}.en.md"
        qa = qa_dir / f"{page_id}.qa.md"
        if not md.exists():
            results.append({"n": t["n"], "title": t["title_es"], "status": "missing"})
            continue
        passed = qa.exists() and "Overall: PASS" in qa.read_text(encoding="utf-8")
        results.append({
            "n": t["n"],
            "title": t["title_es"],
            "status": "pass" if passed else "qa_failed",
            "page_id": page_id,
        })

    passed = sum(1 for r in results if r["status"] == "pass")
    RESULTS.write_text(
        json.dumps({"results": results, "passed": passed, "total": len(results)},
                   ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"{passed}/{len(results)} techniques translated and QA-passing")
    print(f"-> {RESULTS}")


if __name__ == "__main__":
    main()
