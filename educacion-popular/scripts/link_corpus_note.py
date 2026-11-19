#!/usr/bin/env python3
"""Link published notes from the Popular Education corpus note.

Each published technique and front-matter note gets a wikilink in
`03-Scrolls/Popular Education Theory Corpus.md`. The blocks are regenerated
from what is actually published, so they stay accurate as the batch completes.

Wikilink text must match the note's FILENAME exactly - Obsidian resolves
wikilinks case-sensitively. The publisher writes files using the note's
title, but the link block was previously built from the title, which differs
in case for 32 notes ("Presentación por Parejas" vs the file
"Presentación por parejas"). This reads the actual filenames from disk and
links those, so every link resolves.

Existing content outside the blocks is preserved exactly.

Usage:
    python3 scripts/link_corpus_note.py [--dry-run]
"""
import argparse
import json
import re
import unicodedata
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
PUBLISHED = PROJECT / "notes" / "PUBLISHED.json"
FRONTMATTER_PUBLISHED = PROJECT / "notes" / "FRONTMATTER-PUBLISHED.json"
VAULT = Path("/Volumes/polly-workspace/vault/03-Scrolls")
VAULT_NOTE = VAULT / "Popular Education Theory Corpus.md"

START = "<!-- BEGIN TRANSLATED TECHNIQUES -->"
END = "<!-- END TRANSLATED TECHNIQUES -->"
FM_START = "<!-- BEGIN TRANSLATED FRONT MATTER -->"
FM_END = "<!-- END TRANSLATED FRONT MATTER -->"


def filenames_on_disk():
    """Every note in the vault, by its exact filename (without .md).

    Only real notes count: Path.glob('*.md') also matches '*.md.bak' backups,
    whose stem would then be 'Note.md' instead of 'Note'.
    """
    return {p.stem for p in VAULT.glob("*.md") if p.suffix == ".md"}


def resolve(title, available):
    """Find the on-disk filename for a published title.

    Obsidian resolves wikilinks against the filename byte-for-byte, and the
    vault mount returns NORMALISED (NFD) filenames while the published titles
    are NFC. "Presentación por Parejas" and "Presentacio´n por Parejas" are
    the same word but not the same string, so the link must carry the form the
    filesystem actually holds.

    Matching is therefore done on the normalised form, and the ON-DISK string
    is what gets written.
    """
    def nfc(s):
        return unicodedata.normalize("NFC", s)

    if title in available:
        return title
    by_normalised = {nfc(n): n for n in available}
    if nfc(title) in by_normalised:
        return by_normalised[nfc(title)]
    # The publisher title-cases the note name; the file may keep the book's
    # own casing ("Presentación por parejas"). Fall back to a
    # case-insensitive match on the normalised form.
    by_folded = {nfc(n).casefold(): n for n in available}
    hit = by_folded.get(nfc(title).casefold())
    if hit:
        return hit
    # The publisher strips characters a filesystem forbids, which includes a
    # trailing question mark: "¿Es Así?" becomes "¿Es Así". Retry without
    # trailing punctuation.
    trimmed = title.rstrip("?!.")
    if trimmed != title:
        by_folded = {nfc(n).casefold(): n for n in available}
        return by_folded.get(nfc(trimmed).casefold(), title)
    return title


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if not PUBLISHED.exists():
        raise SystemExit(f"no published list at {PUBLISHED}")
    available = filenames_on_disk()

    technique_links = []
    for p in json.loads(PUBLISHED.read_text(encoding="utf-8")):
        technique_links.append(resolve(p["title"], available))

    fm_links = []
    if FRONTMATTER_PUBLISHED.exists():
        for p in json.loads(FRONTMATTER_PUBLISHED.read_text(encoding="utf-8")):
            fm_links.append(resolve(p["title"], available))

    def block(start, end, heading, blurb, links):
        out = [start, "", heading, "", blurb, ""]
        for t in sorted(set(links), key=str.lower):
            out.append(f"- [[{t}]]")
        out += ["", end]
        return "\n".join(out)

    tech_block = block(
        START, END,
        "## Translated Techniques",
        "*From [[Técnicas participativas para la educación popular]] (Tomo I), "
        "translated into English. Full set in progress.*",
        technique_links,
    )
    fm_block = block(
        FM_START, FM_END,
        "## Translated Front Matter",
        "*The authors' own framework from the front matter of the same book, "
        "translated into English.*",
        fm_links,
    )

    if not VAULT_NOTE.exists():
        raise SystemExit(f"vault note not found: {VAULT_NOTE}")
    s = VAULT_NOTE.read_text(encoding="utf-8")

    if START in s and END in s:
        s = s[: s.index(START)] + tech_block + s[s.index(END) + len(END):]
    else:
        marker = "\n---\n\n*Domain: [[00_Scrolls Hub]]*"
        if marker not in s:
            raise SystemExit("could not find an insertion point in the vault note")
        s = s.replace(marker, "\n" + tech_block + "\n" + marker, 1)

    if FM_START in s and FM_END in s:
        s = s[: s.index(FM_START)] + fm_block + s[s.index(FM_END) + len(FM_END):]
    else:
        s = s.rstrip() + "\n\n" + fm_block + "\n"

    if args.dry_run:
        print(f"would write {len(technique_links)} technique + "
              f"{len(fm_links)} front-matter links")
    else:
        VAULT_NOTE.write_text(s, encoding="utf-8")
        print(f"linked {len(set(technique_links))} technique and "
              f"{len(set(fm_links))} front-matter notes")

    # Verify every link resolves against the real filenames. Compare on the
    # normalised form: the vault mount returns NFD filenames while the link
    # text is NFC, so a raw comparison reports every accented link as broken.
    links = re.findall(r"^- \[\[(.+?)\]\]$", s, re.M)
    resolvable = {unicodedata.normalize("NFC", n) for n in available}
    broken = [
        l for l in links
        if unicodedata.normalize("NFC", l) not in resolvable
    ]
    if broken:
        print(f"WARNING: {len(broken)} links do not resolve:")
        for b in broken[:10]:
            print(f"  {b}")
    else:
        print(f"all {len(links)} wikilinks resolve")


if __name__ == "__main__":
    main()
