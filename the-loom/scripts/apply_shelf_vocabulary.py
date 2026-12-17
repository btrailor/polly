#!/usr/bin/env python3
"""
apply_shelf_vocabulary.py — propagate Brett's own shelf vocabulary across
the whole catalogue.

Why
---
The catalogue's `collection` column came from the bulk import's
guesses: 4,174 `politics`, 3,434 `academic`, 1,128 `fiction`. Four
buckets for 9,196 books, which is why organising felt like a large job.

Brett already did the work. The curated Calibre library in `_inbox`
carries 201 hand-applied tags on 276 books. Those tags are his
subjects, and they are a much better vocabulary than the classifier's
guesses.

This script applies that vocabulary across the catalogue by matching
each book to the vocabulary terms that appear in its title, author, or
publisher. A book called "The Origins of Totalitarianism" lands in
`Politics` and `Philosophy`; one called "Eloquent JavaScript" lands in
`Coding` and `Programming`.

It writes a PREVIEW and a PROPOSAL. Nothing is written to the
catalogue without `--apply`, because the match is keyword-based and
Brett should see it first.

Modes
-----
  --preview   Show what would change. Writes nothing to the catalogue.
  --apply     Write the proposed collections to library.db.
  --out FILE  Write the proposal as JSON (for review or editing).

Matching
--------
A term matches a book when the term's words appear in the book's
title, author, or publisher. Multi-word terms must match as a phrase.
Each term also carries "boost" terms -- related words that make the
match stronger (e.g. `Philosophy` also matches "thought", "ethics").

Usage:
    ./apply_shelf_vocabulary.py --preview
    ./apply_shelf_vocabulary.py --apply
"""

import argparse
import collections
import json
import re
import sqlite3
import unicodedata
from pathlib import Path

HOME = Path.home()
LIBRARY_DB = HOME / "Documents/EbookLibrary/library.db"
VOCAB_JSON = HOME / "Documents/EbookLibrary/shelf_vocabulary.json"

# Words that strengthen a term's match beyond its literal text.
# These are the ones Brett's own tags imply -- a book about "thought"
# is philosophy even if the title never says so.
BOOSTS = {
    "philosophy": ["thought", "ethics", "metaphysic", "epistemolog", "wisdom",
                   "reason", "conscious", "existential", "ontolog", "moral"],
    "theology": ["god", "christ", "scripture", "faith", "church", "religio",
                 "gospel", "bible", "doctrin", "holy", "spirituality"],
    "religion": ["god", "religio", "faith", "church", "ritual", "myth",
                 "prayer", "devotion"],
    "mythology": ["myth", "legend", "god", "goddess", "folklore", "pantheon",
                  "epic", "deity", "ritual"],
    "folklore & mythology": ["myth", "legend", "folk", "folklore", "tale",
                              "fairy", "pagan", "saga"],
    "writing": ["write", "writer", "novel", "fiction", "story", "prose",
                "manuscript", "draft", "author", "narrat", "dialogue",
                "character", "plot", "screenplay", "poet", "poetry", "verse"],
    "writing skills": ["write", "draft", "manuscript", "outline", "plot",
                       "character", "dialogue", "revision", "prose"],
    "organizing": ["order", "organis", "organiz", "clutter", "filing",
                   "system", "workflow", "inbox"],
    "coding": ["code", "program", "software", "script", "develop", "github",
               "javascript", "python", "ruby", "compiler", "debug", "api"],
    "programming": ["code", "program", "software", "algorithm", "language",
                    "syntax", "developer"],
    "code": ["code", "program", "software", "script"],
    "computers": ["computer", "machine", "hardware", "software", "data",
                  "chip", "processor", "binary"],
    "math": ["mathemat", "equation", "algebra", "calculus", "geometry",
             "theorem", "number", "theorem", "statistics"],
    "science": ["science", "physics", "chemistry", "biology", "experiment",
                "theory", "laborator", "molecular"],
    "electronics": ["circuit", "voltage", "diode", "transistor", "solder",
                    "oscilloscope", "breadboard", "led", "resistor"],
    "diy electronics": ["circuit", "voltage", "diode", "transistor", "solder",
                        "oscilloscope", "breadboard", "led", "resistor",
                        "arduino", "raspberry"],
    "technology & engineering / robotics": ["robot", "engineer", "machine",
                                           "automat", "control", "servo"],
    "survival": ["surviv", "wilderness", "shelter", "forage", "fire",
                 "emergency", "prepar"],
    "bushcraft": ["bush", "wilderness", "camp", "fire", "forag", "knife",
                  "hatchet", "outdoor"],
    "homecraft": ["craft", "woodwork", "sew", "knit", "mend", "repair",
                  "making", "homestead"],
    "house & home": ["house", "home", "kitchen", "furniture", "decor",
                     "cleaning", "garden"],
    "sustainable living": ["sustainab", "permaculture", "organic", "renewab",
                           "compost", "local"],
    "permaculture": ["permaculture", "perennial", "compost", "hugelkultur",
                     "food forest"],
    "music studies": ["music", "musical", "song", "melody", "rhythm",
                      "harmony", "composition", "composer", "listener"],
    "electronic music production": ["electronic", "synth", "sequenc", "midi",
                                    "daw", "ableton", "modular", "sampler",
                                    "drum machine", "audio", "patch"],
    "music": ["music", "musical", "song", "album", "composer", "jazz"],
    "fiction": ["novel", "fiction", "story", "tale", "narrat", "protagonist"],
    "sci-fi": ["sci fi", "science fiction", "space", "dystopia", "alien",
               "robot", "future"],
    "fantasy": ["fantasy", "wizard", "dragon", "sword", "quest", "magic",
                "kingdom"],
    "classics": ["classic", "homer", "virgil", "greek", "roman", "plato",
                 "aristotle", "iliad", "odyssey", "aeneid"],
    "literature": ["literature", "novel", "poem", "poetry", "drama",
                   "shakespeare", "essay"],
    "criticism": ["critic", "review", "essay", "study of", "analysis of"],
    "cultural analysis": ["cultural", "culture", "anthropolog", "sociolog",
                          "media", "gender"],
    "sociology": ["sociolog", "social", "society", "class", "inequal"],
    "psychology": ["psycholog", "psycho", "behavior", "behaviour", "freud",
                   "jung", "cognitive", "therapy"],
    "identity": ["identity", "self", "race", "gender", "nation", "belong"],
    "self": ["self", "ego", "authentic", "growth", "habit"],
    "personal growth": ["self help", "self improvement", "habit", "mindset",
                        "motivation", "growth"],
    "self-help": ["self help", "motivation", "mindset", "habit",
                  "productivity"],
    "general": [],
    "nonfiction": ["history", "essay", "report", "memoir", "journalism",
                   "documentary"],
    "reference": ["dictionary", "encyclopedia", "encyclopaedia", "handbook",
                  "atlas", "manual", "companion", "almanac"],
    "very short introduction": ["very short introductions", "very short intro"],
    "body language": ["body language", "nonverbal", "gesture", "posture"],
    "interpersonal communication": ["interpersonal", "communication",
                                    "conversation", "dialogue", "speech"],
    "christian life": ["christian", "devotional", "discipleship", "prayer",
                        "faith"],
    "scripture": ["scripture", "bible", "old testament", "new testament",
                  "genesis", "psalm", "gospel"],
    "criticism": ["criticism", "critique", "review"],
    "theory": ["theory", "theoretical", "framework", "model"],
    "essays": ["essay", "essays"],
    "science": ["science", "research", "study"],
    "books": [],
    "art": ["art", "artist", "painting", "drawing", "sculpture", "gallery"],
    "photography": ["photograph", "photo", "camera", "lens"],
}


def norm(text: str) -> str:
    """Lowercase, strip accents, punctuation to spaces."""
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = text.lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text).split())


def load_vocabulary():
    if not VOCAB_JSON.exists():
        raise SystemExit(f"no vocabulary at {VOCAB_JSON} "
                         f"-- run build_shelf_vocabulary.py first")
    data = json.loads(VOCAB_JSON.read_text(encoding="utf-8"))
    return data


def _contains_word(haystack: str, needle: str) -> bool:
    """Whole-word containment, not substring.

    Substring matching was badly over-matching: "critic" matched
    "critical" (Critical Race Theory, Critical Studies) and "essay"
    matched "essays" -- which put 1,950 books in Criticism and 1,037 in
    Computers.

    A needle matches when it appears as a whole word, or -- for a
    needle that ends in a word like "study" -- when it appears as a
    phrase of whole words.
    """
    if not needle:
        return False
    needle = " " + " ".join(needle.split()) + " "
    haystack = " " + " ".join(haystack.split()) + " "
    return needle in haystack


def match_terms(title, author, publisher, vocab):
    """The vocabulary terms that apply to a book."""
    haystack = norm(" ".join([title or "", author or "", publisher or ""]))
    if not haystack:
        return []
    hits = []
    for entry in vocab["tags"]:
        term = entry["tag"]
        low = norm(term)
        if not low or low in ("general", "self", "books"):
            continue
        needles = [low] + BOOSTS.get(low, [])
        for needle in needles:
            if _contains_word(haystack, needle):
                hits.append(term)
                break
    return hits


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--preview", action="store_true", help="Show only")
    ap.add_argument("--apply", action="store_true", help="Write to library.db")
    ap.add_argument("--out", help="Write the proposal as JSON")
    ap.add_argument("--min-count", type=int, default=2,
                    help="Only use terms this many books carry in the "
                         "curated library (default 2)")
    args = ap.parse_args()

    if not args.preview and not args.apply:
        ap.error("one of --preview or --apply is required")

    vocab = load_vocabulary()
    # Only the terms Brett uses on more than one book are shelves.
    shelves = {e["tag"] for e in vocab["tags"] if e["count"] >= args.min_count}
    vocab = dict(vocab)
    vocab["tags"] = [e for e in vocab["tags"] if e["tag"] in shelves]
    print(f"  vocabulary: {len(shelves)} shelves")

    conn = sqlite3.connect(f"file:{LIBRARY_DB}?mode=ro", uri=True, timeout=60)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "select id, title, author, collection, topic, isbn from books").fetchall()
    conn.close()
    print(f"  catalogue rows: {len(rows):,}")

    proposal = []
    changed = 0
    for r in rows:
        hits = match_terms(r["title"], r["author"], r["topic"], vocab)
        if not hits:
            continue
        current = r["collection"] or ""
        # The primary shelf is the one with the most books behind it in
        # the curated library -- so 'Politics' beats a tag that happens to
        # match one title.
        order = {e["tag"]: e["count"] for e in vocab["tags"]}
        hits.sort(key=lambda t: -order.get(t, 0))
        primary = hits[0]
        if primary.lower() == current.lower():
            continue
        proposal.append({
            "id": r["id"],
            "title": r["title"],
            "author": r["author"],
            "from": current,
            "to": primary,
            "all_shelves": hits,
        })
        changed += 1

    print(f"  rows that would change: {changed:,}")
    print()
    print("  the proposed distribution:")
    dist = collections.Counter(p["to"] for p in proposal)
    for shelf, n in dist.most_common():
        print(f"    {n:>6,}  {shelf}")
    print()
    print("  samples:")
    for p in proposal[:12]:
        print(f"    {p['title'][:40]:42} {p['from'] or '-':10} -> {p['to']:26}"
              f" ({', '.join(p['all_shelves'][:3])})")

    if args.out:
        Path(args.out).write_text(
            json.dumps({"generated": __import__("datetime").datetime.now()
                        .isoformat(timespec="seconds"),
                        "shelves": sorted(shelves),
                        "changes": proposal},
                       indent=2, ensure_ascii=False), encoding="utf-8")
        print()
        print(f"  proposal written: {args.out}")

    if args.apply:
        conn = sqlite3.connect(str(LIBRARY_DB), timeout=120)
        conn.execute("PRAGMA busy_timeout=30000")
        for p in proposal:
            conn.execute("UPDATE books SET collection=? WHERE id=?",
                         (p["to"], p["id"]))
        conn.commit()
        conn.close()
        print(f"  applied: {changed:,} rows updated")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
