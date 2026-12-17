#!/usr/bin/env python3
"""
refine_shelves.py — split the coarse shelves into real subjects.

Why
---
After the source-folder re-shelving, four shelves held 4,228 books --
a third of the library -- under names that describe a FOLDER rather
than a subject:

    General                1,141   (actually science fiction & fantasy)
    Nonfiction Pack        1,056
    Publisher: Cambridge   1,166
    Publisher: Routledge      865

"General" is a good example of the problem: sampling it gave Neil
Gaiman, Terry Pratchett, Iain M. Banks, Anne McCaffrey, Neal
Stephenson, Tom Clancy -- science fiction and fantasy, obviously, and
obviously not "General".

This script classifies those books by their own titles and authors
using a subject lexicon, and proposes finer shelves.

It writes a PROPOSAL. Nothing changes without --apply.

Usage:
    ./refine_shelves.py --preview
    ./refine_shelves.py --apply --out ~/shelf_refinement.json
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

# The shelves this script refines.
COARSE = ("General", "Nonfiction Pack", "Publisher: Cambridge",
          "Publisher: Routledge")

# A subject lexicon. The first match wins, so the more specific
# patterns come first.
LEXICON = [
    # -- science fiction & fantasy --
    ("Science Fiction", [
        "dune", "foundation", "expanse", "space", "starship", "galaxy",
        "alien", "robot", "cyborg", "planet", "star trek", "star wars",
        "matrix", "hitchhiker", "discworld", "world of", "warp drive",
    ]),
    ("Fantasy", [
        "dragon", "wizard", "sorcere", "magic", "witch", "mordor",
        "middle-earth", "tolkien", "harry potter", "hogwarts", "narnia",
        "witcher", "wheel of time", "game of thrones", "forgotten realms",
        "warhammer", "dungeons", "cleric", "rpg", "pathfinder", "dnd",
    ]),
    # -- thrillers, crime, mystery --
    ("Thriller & Spy", [
        "jack ryan", "harry hole", "bond", "spy", "assassin", "thriller",
        "treason", "espionage", "killing", "assassination",
    ]),
    ("Crime & Mystery", [
        "murder", "mystery", "detective", "crime", "noir", "holmes",
        "poirot", "marple", "hercule", "parker", "leverage",
    ]),
    # -- literature & history --
    ("Literary Fiction", [
        "novel of", "a novel", "literary", "pulitzer", "booker",
        "man booker", "nation", "penguin", "knopf", "vintage",
    ]),
    ("Historical Fiction", [
        "historical", "victorian", "edwardian", "regency", "19th century",
        "18th century", "medieval", "ancient", "war of", "world war",
        "civil war", "revolution",
    ]),
    ("History & War", [
        "history of", "history:", "empire", "dynasty", "century",
        "ancient", "medieval", "war", "battle", "soldier", "empire",
        "collapse of", "rise and fall",
    ]),
    # -- politics, philosophy, religion --
    ("Politics & Ideology", [
        "politics", "political", "democra", "republic", "capitalism",
        "socialism", "marx", "imperialism", "colonial", "propaganda",
        "revolution", "anarchis", "left", "right", "state", "nation",
        "authoritar", "populis",
    ]),
    ("Philosophy & Ideas", [
        "philosoph", "ethics", "moral", "metaphysic", "epistemolog",
        "conscious", "existential", "ontolog", "meaning of", "thought",
        "reason", "wisdom", "logic",
    ]),
    ("Religion & Spirituality", [
        "god", "christ", "scripture", "bible", "testament", "faith",
        "church", "religio", "evangel", "gospel", "holy", "prayer",
        "spiritual", "mytholog", "theolog",
    ]),
    ("Psychology & Self", [
        "psycholog", "psycho", "self help", "self-help", "habit",
        "mindset", "motivation", "emotion", "behavio", "therapy", "anxiety",
        "depress", "mind",
    ]),
    ("Society & Culture", [
        "sociolog", "anthropolog", "cultural", "gender", "race", "class",
        "inequal", "identity", "culture", "ethnograph", "immigrant",
        "diaspora",
    ]),
    # -- science & maths --
    ("Science & Nature", [
        "physics", "quantum", "chemistr", "biolog", "ecolog", "evolution",
        "genet", "astronom", "cosmolog", "universe", "particle", "dna",
        "cellular", "neuron", "brain", "geolog", "climate",
    ]),
    ("Mathematics", [
        "mathemat", "algebra", "calculus", "geometry", "theorem",
        "equation", "number theory", "topolog", "statistic",
    ]),
    ("Computing & Technology", [
        "comput", "program", "software", "algorithm", "coding", "code",
        "hack", "python", "javascript", "linux", "network", "internet",
        "artificial intelligence", "machine learning", "data", "robot",
        "engineer", "technolog", "cyber",
    ]),
    # -- business, money, law --
    ("Business & Economics", [
        "econom", "market", "capital", "invest", "money", "bank",
        "business", "management", "leadership", "entrepreneur", "supply",
        "corporate", "finance", "trading",
    ]),
    ("Law & Justice", [
        "law", "legal", "justice", "court", "crime", "constitution",
        "civil rights", "police", "prison",
    ]),
    ("Health & Medicine", [
        "medic", "health", "disease", "illness", "brain", "nutrition",
        "diet", "fitness", "exercise", "healing", "mental",
    ]),
    # -- nature, craft, home --
    ("Nature & Outdoors", [
        "nature", "wilderness", "surviv", "bushcraft", "forest", "wild",
        "mountain", "river", "bird", "animal", "plant", "garden",
        "permaculture", "farming", "outdoor",
    ]),
    ("Home & Craft", [
        "home", "house", "kitchen", "cook", "recipe", "woodwork", "sew",
        "knit", "mend", "repair", "craft", "diy", "build", "making",
    ]),
    # -- art, music, film --
    ("Music & Audio", [
        "music", "musical", "song", "album", "jazz", "piano", "guitar",
        "composer", "synthes", "electronic music", "audio", "recording",
        "orchestra", "symphony",
    ]),
    ("Art & Photography", [
        "art", "artist", "painting", "draw", "sculpt", "gallery",
        "photograph", "camera", "museum", "design",
    ]),
    ("Film & Theatre", [
        "film", "movie", "cinema", "hollywood", "actor", "director",
        "screenplay", "theatre", "theater", "play", "drama",
    ]),
    # -- sports, games, hobbies --
    ("Games & Hobby", [
        "game", "puzzle", "chess", "card", "magic trick", "dice",
        "role-playing", "sport", "football", "baseball", "marathon",
    ]),
    # -- reference & language --
    ("Reference & Language", [
        "dictionary", "thesaurus", "encyclop", "atlas", "handbook",
        "guide to", "manual", "grammar", "etymolog", "philolog",
        "latin", "greek", "lexicon", "reader", "phrasebook",
    ]),
]

# The writing craft books, which appear in their own folders.
WRITING_PAT = re.compile(
    r"write|writing|writer|novel|story|plot|character|dialogue|"
    r"manuscript|outline|draft|prose|screenplay|poet|poetry|"
    r"fiction|wordsmith|storyteller|infostack|highconcept|"
    r"narrat|voice and tone|descript", re.I)

# An obvious genre marker in the title: "Book 3 - Title", "Title (Series 2)".
SERIES_NUM = re.compile(r"\b(?:book|vol|volume|part)\s*\.?\s*(\d+)\b", re.I)


def norm(text: str) -> str:
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = text.lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text).split())


# The bulk import prefixed 1,088 titles with the SOURCE FOLDER name.
# "University Press Remembering Partition Violence..." is really
# "Remembering Partition Violence...". Left in, the prefix pollutes
# every match: "press" reads as writing, "university press" as
# university.
FOLDER_PREFIXES = [
    "University Press ",
    "Routledge ",
    "Leftist Bookshelf ",
    "marx torrent ",
    "EPub Books ",
    "Epub ",
]


def clean_title(title: str) -> str:
    """Strip a leading source-folder name from a title."""
    t = (title or "").strip()
    for prefix in FOLDER_PREFIXES:
        if t.startswith(prefix):
            t = t[len(prefix):].strip()
            break
    return t


# Tags in the topic field that are not subjects -- they are author
# names (the Calibre tags sometimes carry them) or placeholders.
NOT_SUBJECTS = {
    "unknown", "general", "self", "books", "ebook", "book", "genre",
    "reviews", "speeches", "essays", "reviews, speeches",
}


# The hand-applied tag names map onto the canonical shelf names, so a
# book tagged "Coyuntural Analysis" and a book matched by the lexicon
# both land on one shelf.
TAG_TO_SHELF = {
    "writing": "Writing",
    "writing skills": "Writing",
    "organizing": "Writing",
    "coding": "Computing & Technology",
    "code": "Computing & Technology",
    "programming": "Computing & Technology",
    "computers": "Computing & Technology",
    "electronic music production": "Music & Audio",
    "music studies": "Music & Audio",
    "music": "Music & Audio",
    "norns": "Music & Audio",
    "mythology": "Religion & Spirituality",
    "folklore & mythology": "Religion & Spirituality",
    "theology": "Religion & Spirituality",
    "religion": "Religion & Spirituality",
    "scripture": "Religion & Spirituality",
    "christian life": "Religion & Spirituality",
    "fantasy": "Fantasy",
    "sci fi": "Science Fiction",
    "fiction": "Literary Fiction",
    "literature": "Literary Fiction",
    "classics": "History & War",
    "reference": "Reference & Language",
    "very short introduction": "Reference & Language",
    "body language": "Psychology & Self",
    "interpersonal communication": "Psychology & Self",
    "self help": "Psychology & Self",
    "personal growth": "Psychology & Self",
    "identity": "Society & Culture",
    "self": "Psychology & Self",
    "coyuntural analysis": "Politics & Ideology",
    "poltics": "Politics & Ideology",
    "politics": "Politics & Ideology",
    "nonfiction": "History & War",
    "essays": "Literary Fiction",
    "criticism": "Criticism",
    "theory": "Politics & Ideology",
    "cultural analysis": "Society & Culture",
    "sociology": "Society & Culture",
    "psychology": "Psychology & Self",
    "homecraft": "Home & Craft",
    "house & home": "Home & Craft",
    "diy electronics": "Computing & Technology",
    "bushcraft": "Nature & Outdoors",
    "survival": "Nature & Outdoors",
    "sustainable living": "Nature & Outdoors",
    "math": "Mathematics",
    "science": "Science & Nature",
    "general": "General",
    "unknown": "General",
    "folkcrafts": "Home & Craft",
    "nature": "Nature & Outdoors",
    "working": "Writing",
    "gravity": "Science & Nature",
    "mind": "Psychology & Self",
    "neuroscience": "Science & Nature",
    "phenomenology": "Philosophy & Ideas",
    "science philosophy": "Philosophy & Ideas",
}


def real_tags(topic: str):
    """The subject tags in a topic field, or [].

    The topic column is EITHER a source-folder name (for the bulk
    import) or a comma-separated list of hand-applied subject tags
    (for the Calibre-sourced books). Only the latter is useful here.
    """
    if not topic or "," not in topic:
        return []
    out = []
    for part in topic.split(","):
        p = part.strip()
        if not p or norm(p) in NOT_SUBJECTS:
            continue
        # An author name in the tags: "Eliot Weinberger", "Paul
        # Kingsnorth". Those have two capitalised words and no subject
        # meaning.
        if p.split() and all(w[:1].isupper() for w in p.split() if w[:1].isalpha()):
            words = p.split()
            if len(words) == 2 and not any(
                    w.lower() in ("press", "university", "books", "the")
                    for w in words):
                continue
        out.append(p)
    return out


def classify(title: str, author: str, topic: str):
    """The subject shelf for a book, or None.

    Preference order:
      1. the hand-applied subject tags in the topic field (the strongest
         signal -- a human chose them)
      2. the writing-craft pattern
      3. the keyword lexicon
    """
    clean = clean_title(title)
    tags = real_tags(topic)
    if tags:
        # The most specific tag wins: the one that is not a broad
        # catch-all.
        for t in sorted(tags, key=lambda x: (len(x), x)):
            if norm(t) in NOT_SUBJECTS:
                continue
            return TAG_TO_SHELF.get(norm(t), t)
    hay = norm(" ".join([clean, author or ""]))
    if not hay:
        return None
    if WRITING_PAT.search(clean):
        return "Writing"
    for shelf, needles in LEXICON:
        for needle in needles:
            n = norm(needle)
            if n and f" {n} " in f" {hay} ":
                return shelf
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--out")
    args = ap.parse_args()
    if not args.preview and not args.apply:
        ap.error("one of --preview or --apply is required")

    conn = sqlite3.connect(f"file:{LIBRARY_DB}?mode=ro", uri=True, timeout=60)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "select id, title, author, collection, topic from books").fetchall()

    proposal = []
    unresolved = []
    for r in rows:
        if r["collection"] not in COARSE:
            continue
        shelf = classify(r["title"], r["author"], r["topic"])
        if shelf:
            proposal.append({"id": r["id"], "title": r["title"],
                             "author": r["author"], "from": r["collection"],
                             "to": shelf})
        else:
            unresolved.append(r)

    print(f"  catalogue rows:            {len(rows):,}")
    print(f"  rows in the coarse shelves: {len(proposal)+len(unresolved):,}")
    print(f"  resolved to a subject:      {len(proposal):,}")
    print(f"  unresolved:                 {len(unresolved):,}")
    print()
    print("  the refined distribution:")
    for shelf, n in collections.Counter(p["to"] for p in proposal).most_common():
        print(f"    {n:>6,}  {shelf}")
    print()
    print("  samples:")
    for p in proposal[:12]:
        print(f"    {p['title'][:42]:44} {p['from']:20} -> {p['to']}")
    print()
    print("  unresolved samples (these keep their coarse shelf):")
    for r in unresolved[:10]:
        print(f"    {r['title'][:52]:54} [{r['collection']}]")

    if args.out:
        Path(args.out).write_text(json.dumps({
            "generated": __import__("datetime").datetime.now().isoformat(
                timespec="seconds"),
            "changes": proposal,
            "unresolved": [{"id": r["id"], "title": r["title"],
                            "from": r["collection"]} for r in unresolved],
        }, indent=2, ensure_ascii=False), encoding="utf-8")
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
        print(f"  applied: {len(proposal):,} rows updated")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
