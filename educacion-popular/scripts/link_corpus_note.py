#!/usr/bin/env python3
"""Link published technique notes from the Popular Education corpus note.

Each published technique gets a wikilink in
`03-Scrolls/Popular Education Theory Corpus.md` under a "Translated
Techniques" heading. The block is regenerated from what is actually
published, so it stays accurate as the batch completes.

Existing content outside the block is preserved exactly. The block is
delimited by explicit markers so it can be replaced without touching the
rest of the note.

Usage:
    python3 scripts/link_corpus_note.py [--dry-run]
"""
import argparse
import json
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
PUBLISHED = PROJECT / "notes" / "PUBLISHED.json"
VAULT_NOTE = Path(
    "/Volumes/polly-workspace/vault/03-Scrolls/Popular Education Theory Corpus.md"
)

START = "<!-- BEGIN TRANSLATED TECHNIQUES -->"
END = "<!-- END TRANSLATED TECHNIQUES -->"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if not PUBLISHED.exists():
        raise SystemExit(f"no published list at {PUBLISHED}")
    published = json.loads(PUBLISHED.read_text(encoding="utf-8"))

    titles = [p["title"] for p in published]
    titles = sorted(set(titles), key=str.lower)

    block = [
        START,
        "",
        "## Translated Techniques",
        "",
        "*From [[Técnicas participativas para la educación popular]] (Tomo I), "
        "translated into English. Full set in progress.*",
        "",
    ]
    for t in titles:
        block.append(f"- [[{t}]]")
    block.append("")
    block.append(END)
    block_text = "\n".join(block)

    if not VAULT_NOTE.exists():
        raise SystemExit(f"vault note not found: {VAULT_NOTE}")
    s = VAULT_NOTE.read_text(encoding="utf-8")

    if START in s and END in s:
        pre = s[: s.index(START)]
        post = s[s.index(END) + len(END):]
        new = pre + block_text + post
    else:
        marker = "\n---\n\n*Domain: [[00_Scrolls Hub]]*"
        if marker not in s:
            raise SystemExit("could not find an insertion point in the vault note")
        new = s.replace(marker, "\n" + block_text + "\n" + marker, 1)

    if args.dry_run:
        print(f"would write {len(titles)} links into {VAULT_NOTE.name}")
    else:
        VAULT_NOTE.write_text(new, encoding="utf-8")
        print(f"linked {len(titles)} technique notes into {VAULT_NOTE.name}")


if __name__ == "__main__":
    main()
