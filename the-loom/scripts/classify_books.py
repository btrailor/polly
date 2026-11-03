#!/usr/bin/env python3
"""
Classify The Loom ebook library into creative vs technical (and related) categories.

Outputs:
    index/book-classification.json
    index/classification-summary.md
"""

import json
import re
import sqlite3
from collections import Counter
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_DIR / "index" / "loom-rag.db"
JSON_OUT = PROJECT_DIR / "index" / "book-classification.json"
MD_OUT = PROJECT_DIR / "index" / "classification-summary.md"


CATEGORIES = [
    "technical",
    "music-tech",
    "creative-writing",
    "mythology-folklore",
    "philosophy",
    "practical",
    "reference",
    "other",
]


def load_books():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("SELECT book_id, title, author, format, source_path FROM books ORDER BY title")
    books = [dict(row) for row in cur.fetchall()]
    conn.close()
    return books


def normalize(text: str) -> str:
    return re.sub(r" +", " ", re.sub(r"[^a-z0-9 ]", " ", text.lower())).strip()


# Craft-reference titles: books that *explain* writing technique,
# as opposed to fiction/poetry that *demonstrates* it.
# Matched against normalized title (+ author when needed for disambiguation).
_CRAFT_TITLE_PATTERNS = [
    # Explicit craftinstruction
    "diy mfa",
    "portable mfa",
    "how fiction works",
    "how to write dialogue",
    "writing fiction",
    "write right",
    "writing the blockbuster",
    "writing the mind alive",
    "writing workbook",
    "on writing and worldbuilding",
    "the sense of style",
    "the story grid",
    "story structure architect",
    "creating characters",
    "a writer s guide to characterization",
    "writer s guide to character traits",
    "the fiction writer s guide to dialogue",
    "guide to literary agents",
    "whose story is it anyway",
    # The Art of ... series (Graywolf / craft essays)
    "the art of daring",
    "the art of description",
    "the art of intimacy",
    "the art of perspective",
    "the art of subtext",
    "the art of the poetic line",
    # Toolshed series
    "the short story writer s toolshed",
    "the novel writer s toolshed",
    # Now Write! exercise anthologies
    "now write",
    # Worldbuilding / story theory
    "building imaginary worlds",
    # Poetry craft (not poetry itself)
    "poetry a very short introduction",
    # SF writer's guide (craft, not fiction)
    "using medicine in science fiction",
]

# Author-driven craft-reference (when title alone is ambiguous)
_CRAFT_AUTHORS = [
    # Linda Edelstein — Writer's Guide to Character Traits (handled by title)
    # But be explicit for safety:
    "edelstein",
    "haven kendall",   # Write Right
    "zuckerman",       # Writing the Blockbuster Novel
    "metcalf",         # Writing the Mind Alive
    "moore alan",      # Writing Workbook
    "hickson timothy", # On Writing and Worldbuilding
    "coyne shawn",     # Story Grid
    "pinker",          # The Sense of Style
]

# Titles that are clearly fiction/poetry despite having crafty-sounding words
_FICTION_OVERRIDES = [
    "on fairy stories",          # Tolkien essay — literary criticism, not craft manual
    "words are my matter",        # Le Guin essays — literary, not craft manual
    "attending daedalus",         # Wolfe criticism — literary analysis
    "gene wolfe s the book of the new sun",  # Chapter guide — criticism, not craft
]


def subclassify(book: dict, category: str) -> str:
    """For creative-writing books, return craft-reference or fiction-poetry.

    For all other categories, returns "" (empty — no subcategory needed).
    """
    if category != "creative-writing":
        return ""

    norm_title = normalize(book["title"] or "")
    norm_author = normalize(book["author"] or "")
    norm_combined = f"{norm_title} {norm_author}"

    # Check fiction overrides first — these are NOT craft books despite title hints.
    for pat in _FICTION_OVERRIDES:
        if pat in norm_title:
            return "fiction-poetry"

    # Check craft-reference title patterns.
    for pat in _CRAFT_TITLE_PATTERNS:
        if pat in norm_title:
            return "craft-reference"

    # Check craft-reference authors.
    for pat in _CRAFT_AUTHORS:
        if pat in norm_author:
            return "craft-reference"

    # Default: it's fiction or poetry.
    return "fiction-poetry"


def classify(book: dict) -> str:
    title = book["title"] or ""
    author = book["author"] or ""
    fmt = (book["format"] or "unknown").upper()
    source = book["source_path"] or ""
    combined = f"{title} {author} {source}"
    norm_title = normalize(title)
    norm_author = normalize(author)
    norm_combined = normalize(combined)

    # Format-derived fallback (only if no better signal)
    ext = Path(source).suffix.lower().lstrip(".") if source else fmt.lower()

    # Edge cases explicitly named by the spec.
    if title == "DIY MFA" or "diy mfa" in norm_title:
        return "creative-writing"
    if title == "If Hemingway Wrote Javascript" or "if hemingway wrote javascript" in norm_title:
        return "technical"
    if title == "A Canticle For Leibowitz" or "a canticle for leibowitz" in norm_title:
        return "creative-writing"
    if title == "Building a Second Brain" or "building a second brain" in norm_title:
        return "practical"
    if title == "Algorithms to Live By" or "algorithms to live by" in norm_title:
        return "technical"

    # Additional explicit overrides discovered during review.
    if "dare to repair" in norm_title or "do it herself" in norm_combined:
        return "practical"
    if "diy solar panels" in norm_title:
        return "practical"
    if "notes on a nervous planet" in norm_title:
        return "practical"
    if "parable" in norm_title and "subversive speech" in norm_title:
        return "philosophy"
    if title == "Revolution and Other Writings" or "revolution and other writings" in norm_title:
        return "philosophy"
    if "chapter guide" in norm_title and "book of the new sun" in norm_title:
        return "creative-writing"
    if title == "On Fairy Stories" or "on fairy stories" in norm_title:
        return "creative-writing"
    if title == "Into the Silence" and "davis" in norm_author:
        return "other"
    if title == "Building Imaginary Worlds" or "building imaginary worlds" in norm_title:
        return "creative-writing"
    if "chod" in norm_title and "kongtrul" in norm_author:
        return "mythology-folklore"
    if "british goblins" in norm_title:
        return "mythology-folklore"
    if "the poetics of space" in norm_title:
        return "philosophy"
    if "tiny experiments" in norm_title:
        return "practical"
    if "never enough" in norm_title and "achievement culture" in norm_title:
        return "practical"
    if "armies and enemies of dragon pass" in norm_title or "runequest" in norm_title:
        return "mythology-folklore"
    if "book of doom" in norm_title and "phipp" in norm_author:
        return "mythology-folklore"
    if "the question book" in norm_title:
        return "practical"

    # Author-driven heuristics (when author is known and strongly signals a domain).
    author_map = {
        # Theology / philosophy
        "hart, david bentley": "philosophy",
        "bulgakov, sergius": "philosophy",
        "solovyov, vladimir": "philosophy",
        "agamben": "philosophy",
        "tiqqun": "philosophy",
        "invisible committee": "philosophy",
        "kingsnorth, paul": "philosophy",
        "haraway, donna": "philosophy",
        "herzog, william": "philosophy",
        "white, dan": "philosophy",
        "prechtel, martín": "philosophy",
        # Fiction / creative writing
        "lafferty, r.a.": "creative-writing",
        "lafferty, r. a.": "creative-writing",
        "wolfe, gene": "creative-writing",
        "tolkien": "creative-writing",
        "williams, charles": "creative-writing",
        "cherryh, c. j.": "creative-writing",
        "windling, terri": "creative-writing",
        "drndić, daša": "creative-writing",
        "murakami, haruki": "creative-writing",
        "kingsolver, barbara": "creative-writing",
        "pessoa, fernando": "creative-writing",
        "wangerin, walter": "creative-writing",
        "grossman, david": "creative-writing",
        "beachy-quick, dan": "creative-writing",
        "weinberger, eliot": "creative-writing",
        "herrera, yuri": "creative-writing",
        # Music technology
        "roads, curtis": "music-tech",
        "nierhaus, gerhard": "music-tech",
        "lazzarini, victor": "music-tech",
        "monome": "music-tech",
    }
    for author_key, cat in author_map.items():
        if author_key in norm_author:
            # A few author-specific exceptions by title.
            if "on fairy stories" in norm_title and "tolkien" in norm_author:
                return "creative-writing"
            return cat

    # Title-driven overrides: check normalized substring.
    title_overrides = {
        "intervention 23  now": "philosophy",
        "an elemental thing": "creative-writing",
        "an impenetrable screen of purest sky": "creative-writing",
        "mythical creatures and magical beasts": "mythology-folklore",
        "beast": "creative-writing",
        "beauty of the infinite": "philosophy",
        "book of doom": "mythology-folklore",
        "come of age": "philosophy",
        "compelling conversations": "practical",
        "cultural fronts": "philosophy",
        "descent into hell": "creative-writing",
        "die wise": "practical",
        "enlightenment  a very short introduction": "philosophy",
        "entangled life": "philosophy",
        "everything is f": "practical",
        "flora screens": "music-tech",
        "how forests think": "philosophy",
        "infinity  a very short introduction": "philosophy",
        "learn enough text editor": "technical",
        "lion s honey": "creative-writing",
        "methodological conclusions": "philosophy",
        "methodology of coyuntural analysis": "philosophy",
        "microsound": "music-tech",
        "norns study": "music-tech",
        "one no  many yeses": "philosophy",
        "oranges": "creative-writing",
        "peanuts for sale": "creative-writing",
        "panentheism and panpsychism": "philosophy",
        "parzival": "mythology-folklore",
        "past master": "creative-writing",
        "patterns of intuition": "music-tech",
        "quantum theory": "philosophy",
        "quick start guide": "other",
        "rescuing the light": "philosophy",
        "roland in moonlight": "philosophy",
        "scatterlings": "creative-writing",
        "shapes   picture chords": "music-tech",
        "signs and wonders": "mythology-folklore",
        "signs preceding the end of the world": "creative-writing",
        "staying with the trouble": "philosophy",
        "subterranean": "philosophy",
        "tatterdemalion": "creative-writing",
        "that all shall be saved": "philosophy",
        "the art of the poetic line": "creative-writing",
        "the beauty of the infinite": "philosophy",
        "the book of disquiet": "creative-writing",
        "the book of the dun cow": "creative-writing",
        "the faded sun trilogy": "creative-writing",
        "the flowering wand": "mythology-folklore",
        "the hidden and the manifest": "philosophy",
        "the lamb of god": "philosophy",
        "the nonprofit industrial complex": "philosophy",
        "the selected prose of fernando pessoa": "creative-writing",
        "the sophiology of death": "philosophy",
        "the technological society": "philosophy",
        "the unlikely peace at cuchumaquic": "philosophy",
        "the wake": "creative-writing",
        "the wild folk": "creative-writing",
        "the willingness to weave": "philosophy",
        "the wizard knight duology": "creative-writing",
        "the wood wife": "creative-writing",
        "trieste": "creative-writing",
        "unfading light": "philosophy",
        "we do this  til we free us": "philosophy",
        "whose story is it anyway": "creative-writing",
        "wonderful investigations": "creative-writing",
        "words are my matter": "creative-writing",
        "written on the sky": "creative-writing",
        "yurugu": "philosophy",
    }
    for key, cat in title_overrides.items():
        if key in norm_title:
            return cat

    # More targeted explicit overrides.
    if "alexandria" in norm_title and "kingsnorth" in norm_author:
        return "creative-writing"
    if "now write" in norm_title and "science fiction" in norm_title:
        return "creative-writing"
    if "no unhappy revolution" in norm_title or "communism of destitution" in norm_title:
        return "philosophy"
    if "mythical creatures and magical beasts" in norm_title:
        return "mythology-folklore"
    if "fishmanual" in norm_title or title.lower() == "fishmanual":
        return "music-tech"
    if "guide to literary agents" in norm_title:
        return "creative-writing"
    if "cow in the elevator" in norm_title:
        return "other"
    if "wayfinders" in norm_title and "davis" in norm_author:
        return "other"
    if "serpent and the rainbow" in norm_title:
        return "other"
    if "etymological dictionary" in norm_title:
        return "reference"
    music_tech_hints = [
        "supercollider", "electronic music", "synthesizer", "synthesis", "midi", "circuit bending",
        "computer music", "algorithmic composition", "max/msp", "touchdesigner", "pure data",
        "chuck", "audio programming", "musimathics", "music theory for computer", "music habits",
        "electronic music circuits", "cigar box midi", "max msp", "multimedia programming",
        "virtual music", "music instruments",
    ]
    for hint in music_tech_hints:
        if hint in norm_combined:
            return "music-tech"

    # Technical: programming, CS, web dev, software engineering, general electronics, algorithms, command-line/Linux.
    technical_hints = [
        "programming", "javascript", "python", "haskell", "lisp", "clojure", "java", "c++", "perl",
        "rust", "f#", "assembly language", "algorithm", "data structure", "computer science",
        "web development", "bootstrap", "html", "css", "linux", "command line", "git", "ssh",
        "shell", "code", "coding", "software", "interpreter", "compiler", "interpreters",
        "nature of code", "secret life of programs", "self-taught programmer", "think like a programmer",
        "book of r", "book of f#", "art of assembly", "crash course", "programmer", "developers",
        "vim", " efficient linux", "coding interview", "top 20 coding", "web dev", "full stack",
        "repl", "walkthroughs", "reference guide", "pocket reference", "manual", "one-liners",
        "etymological dictionary",  # language reference, not mythology reference
        "electronics", "electronic components", "electronic devices", "solar panels",
    ]
    for hint in technical_hints:
        if hint in norm_combined:
            # Avoid misclassifying writer's guides that mention 'character' or 'fiction' as programming.
            if hint in ("programming", "code", "coding") and any(
                w in norm_combined for w in ["fiction", "novel", "story", "writer", "writing", "poetry", "literary"]
            ):
                # Exceptions already handled above; otherwise a title like "The Art of ..." should be checked.
                continue
            return "technical"

    # Reference: dictionaries, encyclopedias, etymology, medical, thesauruses, style guides, grammar.
    reference_hints = [
        "dictionary", "encyclopedia", "thesaurus", "etymological", "style guide", "handbook of style",
        "rules of", "medical dictionary", "oxford dictionary", "reference guide", "yearbook",
        "new hart", "apa style",
    ]
    for hint in reference_hints:
        if hint in norm_combined:
            return "reference"

    # Mythology / folklore / religion / occult.
    myth_hints = [
        "mythology", "myth", "folklore", "fairy", "symbols", "symbol", "legend", "gods", "goddess",
        "demon", "ghost", "shinto", "hermetic", "kabbalah", "tarot", "bible", "new testament",
        "old testament", "apocrypha", "apocalyptic", "theological", "saints", "angel", "religious",
        "pagan", "wicca", "occult", "magic", "spell", "esoteric", "cosmic conflict", "singer trilogy",
        "runequest", "cults of runequest", "morrigan", "celtic", "norse", "greek myths", "baal cycle",
        "ugartic", "messianic", "orthodox study bible", "sermon", "gospel", "church fathers",
        "book of the new sun", "lexicon urthus", "blake dictionary", "nervous planet",  # not myth, practical
    ]
    for hint in myth_hints:
        if hint in norm_combined:
            return "mythology-folklore"

    # Practical: bushcraft, survival, household, DIY, health, habits, productivity, homesteading, self-help with methodology.
    practical_hints = [
        "bushcraft", "survival", "homestead", "household", "diy", "health", "habit", "atomic habits",
        "second brain", "vagus nerve", "healing", "trauma", "anxiety", "depression", "adhd",
        "focus", "attention", "organized", "organization", "self-discipline", "discipline",
        "talk to anyone", "how to learn", "cookbook", "meats and small game", "plant foods",
        "country living", "kitchen know-how", "trapping", "gathering", "backyard", "solar",
        "repair", "renovate", "cleaning", "household hacks", "wellness", "exercise",
        "willpower", "grit", "mindset", "procrastination", "burnout", "stress", "sleep",
        "dare to repair", "making it", "the war of art",  # practical/creative methodology
        "subtle art of not giving", "everything is fucked", "unhappy revolution",
    ]
    for hint in practical_hints:
        if hint in norm_combined:
            return "practical"

    # Philosophy / consciousness / identity / political theory.
    phil_hints = [
        "philosophy", "consciousness", "identity", "political theory", "political",
        "marx", "heidegger", "phenomenology", "existentialism", "post-structural", "deleuze",
        "agamben", "tiqqun", "invisible committee", "communism", "democracy", "anarchism",
        "liberalism", "socialism", "capitalism", "feminism", "gender", "race theory",
        "intersectionality", "social justice", "class", "queer", "posthuman", "reality is not what",
        "experience of god", "theological", "theology", "meaning of love",
    ]
    for hint in phil_hints:
        if hint in norm_combined:
            return "philosophy"

    # Creative writing / fiction / novels / short stories / poetry / literary criticism / craft of writing.
    creative_hints = [
        "novel", "fiction", "short story", "stories", "poetry", "poetical", "poems", "literary",
        "writing", "writer", "write", "worldbuilding", "dialogue", "character", "fiction works",
        "craft of writing", "creative writing", "mfa", "story structure", "toolshed", "yearbook",
        "1q84", "wind-up bird", "murakami", "tolkien", "gene wolfe", "r.a. lafferty",
        "new sun", "silmarillion", "history of middle-earth", "book of lost tales",
        "canticle", "parable", "serpent and the rainbow", " into the silence", "wayfinders",
        "cow in the elevator", " these wilds", "chasing homer", "altai", "phantastes",
        "urban setting thesaurus", "rural setting thesaurus", "emotion thesaurus", "positive trait thesaurus",
        "conflict thesaurus", "writer's guide", "how to write", "on writing", "story grid",
        "sense of style", "blockbuster novel", "write right", "writing fiction", "art of description",
        "art of perspective", "art of subtext", "art of intimacy", "art of daring",
        "mythopoeic", "fae", "faerie", "weird fiction", "speculative", "horror",
    ]
    for hint in creative_hints:
        if hint in norm_combined:
            return "creative-writing"

    # Default to other.
    return "other"


def derive_format(book: dict) -> str:
    fmt = book.get("format")
    if fmt:
        return fmt
    source = book.get("source_path") or ""
    ext = Path(source).suffix.lower().lstrip(".")
    return ext.upper() if ext else "unknown"


def main():
    books = load_books()
    out = []
    for book in books:
        category = classify(book)
        sub = subclassify(book, category)
        entry = {
            "book_id": book["book_id"],
            "title": book["title"],
            "author": book["author"],
            "category": category,
        }
        if sub:
            entry["subcategory"] = sub
        out.append(entry)

    JSON_OUT.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    counts = Counter(item["category"] for item in out)
    total = len(out)

    # Subcategory counts for creative-writing.
    sub_counts = Counter(
        item.get("subcategory", "(none)") for item in out if item["category"] == "creative-writing"
    )

    lines = [
        "# The Loom — Book Classification Summary",
        "",
        f"Total books classified: **{total}**",
        "",
        "| Category | Count |",
        "| --- | --- |",
    ]
    for cat in CATEGORIES:
        lines.append(f"| {cat} | {counts.get(cat, 0)} |")
    lines.append(f"| **Total** | **{total}** |")
    lines.append("")
    lines.append("## Creative-writing subcategories")
    lines.append("")
    lines.append("| Subcategory | Count |")
    lines.append("| --- | --- |")
    for sub in ("craft-reference", "fiction-poetry"):
        lines.append(f"| {sub} | {sub_counts.get(sub, 0)} |")
    lines.append("")
    lines.append("## Notes")
    lines.append("")
    lines.append("- Categories are assigned by title and author judgment, not keyword matching alone.")
    lines.append("- Edge cases resolved per task instructions (e.g. 'DIY MFA' = creative-writing, 'If Hemingway Wrote Javascript' = technical, 'A Canticle For Leibowitz' = creative-writing, 'Building a Second Brain' = practical, 'Algorithms to Live By' = technical).")
    lines.append("")

    MD_OUT.write_text("\n".join(lines), encoding="utf-8")

    print(f"Wrote {JSON_OUT}")
    print(f"Wrote {MD_OUT}")
    for cat in CATEGORIES:
        print(f"  {cat}: {counts.get(cat, 0)}")
    print(f"  total: {total}")


if __name__ == "__main__":
    main()
