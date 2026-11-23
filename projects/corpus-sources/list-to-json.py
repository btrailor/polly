#!/usr/bin/env python3
"""Turn a pasted book list into books.json for book-lookup.py.

Brett will most likely paste a list straight from chat. This parser is
DELIBERATELY CONSERVATIVE: an author is only extracted when the author slot is
explicit, because a WRONG author causes a false rejection downstream, while a
missing author just means the matcher skips author verification.

Accepted shapes:
    Education for Participation - Arvonne S. Fraser (1993)
    "Pedagogy of the Oppressed" by Paulo Freire
    Pedagogy of the Oppressed / Paulo Freire / 1970
    Children as Citizens: Education for Participation (Holden & Clough, 1998) [ISBN 9781858741842]
    1. The Tyranny of Structurelessness - Jo Freeman

Lines starting with # or // are comments; blank lines are ignored.
Anything uncertain is flagged with needs_review so nothing silently vanishes.

Usage:
    /usr/bin/python3 list-to-json.py list.txt
    /usr/bin/python3 list-to-json.py list.txt --out books.json
    cat list.txt | /usr/bin/python3 list-to-json.py - --stdout
"""
import argparse
import json
import os
import re
import sys

YEAR_RE = re.compile(r"\b(1[5-9]\d{2}|20\d{2})\b")
ISBN_RE = re.compile(r"\b(?:97[89][\d\- ]{10,16}[\dXx]|[\d\-]{10,17}[\dXx])\b")
DASH_SPLIT_RE = re.compile(r"\s+(?:--|[\u2014\u2013\u2012])\s+")
LEAD_NUM_RE = re.compile(r"^\s*(?:\d+[\.\)]|[-*])\s+")

# A name token: Capitalized word, optional trailing period (initial).
NAME_TOKEN = r"[A-Z\u00C0-\u00DE][\w'\u2019\-]*\.?"
CONNECTIVES = {"&", "and", "y", "de", "del", "van", "von", "da", "dos", "la", "le", "\u00E1"}
# Token-level validation is clearer and more robust than one giant regex.
NAME_TOKEN_RE = re.compile(r"^(?:%s)$" % NAME_TOKEN)

STOP_WORDS = {
    "the", "a", "an", "of", "and", "for", "in", "on", "to", "with", "art",
    "science", "volume", "edition", "edition.", "press", "university",
    "publisher", "book", "tomo", "part", "participation", "education",
    "practice", "studies", "guide", "handbook", "reader", "anthology",
}


def _name_tokens_ok(tokens):
    """Validate a token list as a name sequence.

    Accepts: "Arvonne S. Fraser", "Holden & Clough", "Freire, Paulo" (comma
    already split by the caller), "de la Cruz", "Jean-Pierre Sartre".
    Rejects: publisher names, all-stop-word strings, lowercase runs.
    """
    if not tokens or len(tokens) > 8:
        return False
    content = [t for t in tokens if t.lower() not in CONNECTIVES]
    if not content:
        return False
    # Every content token must look like a capitalized name token.
    for t in content:
        if not NAME_TOKEN_RE.match(t):
            return False
    # Reject if nearly every token is a common title word.
    stops = sum(1 for t in content if t.lower().strip(".") in STOP_WORDS)
    if stops >= len(content):
        return False
    # A single lowercase connective alone is not a name.
    return True


def looks_like_name(s, allow_single=False):
    """True when s reads like a personal name (or a list of names)."""
    s = s.strip().strip(",;:.")
    if not s or len(s) > 70:
        return False
    # Normalize "Last, First" into "First Last" for validation only.
    if "," in s:
        pieces = [p.strip() for p in s.split(",") if p.strip()]
        if len(pieces) == 2:
            s = pieces[1] + " " + pieces[0]
        else:
            return False
    tokens = [t for t in re.split(r"\s+", s) if t]
    if not tokens:
        return False
    if len(tokens) == 1:
        if not allow_single:
            return False
        if tokens[0].lower().strip(".") in STOP_WORDS:
            return False
        return bool(NAME_TOKEN_RE.match(tokens[0]))
    return _name_tokens_ok(tokens)


def extract_year_and_author_from_parens(text):
    """Pull (year, author_hint) out of a parenthetical/bracketed segment."""
    year = None
    author = ""
    m = YEAR_RE.search(text)
    if m:
        year = int(m.group(1))
        rest = (text[: m.start()] + " " + text[m.end():]).strip(" ,;:-&")
    else:
        rest = text.strip(" ,;:-&")
    if rest and looks_like_name(rest):
        author = rest
    return year, author


def parse_line(raw):
    line = raw.strip()
    if not line or line.startswith("#") or line.startswith("//"):
        return None

    line = LEAD_NUM_RE.sub("", line)

    # 1) ISBN anywhere -> remove it.
    isbn = ""
    m = ISBN_RE.search(line)
    if m:
        isbn = re.sub(r"[\s\-]", "", m.group(0))
        line = line[: m.start()] + " " + line[m.end():]

    # 2) Parenthetical / bracketed segments. The FIRST one may carry
    #    "Author, Year" or "Year" or "Author & Author".
    year = None
    author = ""
    # Process bracket segments back-to-front so earlier offsets stay valid.
    segs = list(re.finditer(r"[\(\[\{]([^\)\]\}]*)[\)\]\}]", line))
    for seg in reversed(segs):
        inner = seg.group(1)
        if not inner.strip():
            line = line[: seg.start()] + " " + line[seg.end():]
            continue
        if ISBN_RE.search(inner):
            # The ISBN was already lifted; drop the whole bracket.
            line = line[: seg.start()] + " " + line[seg.end():]
            continue
        if re.match(r"^\s*isbn\s*$", inner, re.IGNORECASE):
            line = line[: seg.start()] + " " + line[seg.end():]
            continue
        y, a = extract_year_and_author_from_parens(inner)
        if y is not None and year is None:
            year = y
        if a and not author:
            author = a
        line = line[: seg.start()] + " " + line[seg.end():]
    line = re.sub(r"\s+", " ", line).strip(" ,;:-")

    title = ""
    explicit_author = False

    # 3) Explicit author slots.
    m = re.search(r"\s+by\s+(.+)$", line, re.IGNORECASE)
    if m:
        title, author = line[: m.start()], m.group(1)
        explicit_author = True
    else:
        parts = DASH_SPLIT_RE.split(line, 1)
        if len(parts) == 2:
            title, author = parts[0], parts[1]
            explicit_author = True
        else:
            if " / " in line:
                parts = [p.strip() for p in line.split(" / ")]
                title = parts[0]
                if len(parts) >= 2 and looks_like_name(parts[1], allow_single=True):
                    author = parts[1]
                    explicit_author = True
                # "Title / Author / Year" or "Title / Author / Publisher, Year"
                if len(parts) >= 3 and year is None:
                    ym = YEAR_RE.search(parts[2])
                    if ym:
                        year = int(ym.group(1))
            else:
                title = line
                # Comma fallback only when the title has no subtitle, since a
                # colon means the comma is almost certainly a publisher.
                if "," in title and ":" not in title:
                    head, tail = title.rsplit(",", 1)
                    if looks_like_name(tail):
                        title, author = head, tail
                        explicit_author = True

    # 4) Reject an author that does not read like a name.
    if author:
        author = author.strip().strip(",;:.")
        if not looks_like_name(author, allow_single=explicit_author):
            author = ""

    title = title.strip().strip(",;:.").strip()
    title = re.sub(r'^[\"\'\u201c\u2018]+|[\"\'\u201d\u2019]+$', "", title).strip()

    # 5) A bare year left in the title becomes the year.
    if year is None:
        ym = YEAR_RE.search(title)
        if ym:
            year = int(ym.group(1))
            title = (title[: ym.start()] + " " + title[ym.end():]).strip(" ,;:-")

    book = {"title": title, "author": author, "year": year, "isbn": isbn}

    problems = []
    if not title:
        problems.append("no title")
    elif len(title) < 3:
        problems.append("title too short")
    if title and not author:
        problems.append("no author")
    if title and year is None:
        problems.append("no year")
    if title and title.count(":") > 2:
        problems.append("unusual title punctuation")
    if problems:
        book["needs_review"] = True
        book["review_reason"] = "; ".join(problems)
    return book


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input", help="path to list file, or - for stdin")
    ap.add_argument("--out", default=None, help="output json path (default: books.json beside input)")
    ap.add_argument("--stdout", action="store_true", help="print json to stdout instead of writing")
    args = ap.parse_args()

    if args.input == "-":
        text = sys.stdin.read()
        out_path = None
    else:
        with open(args.input, "r", encoding="utf-8") as fh:
            text = fh.read()
        out_path = args.out or os.path.join(
            os.path.dirname(os.path.abspath(args.input)), "books.json"
        )

    books = []
    for line in text.splitlines():
        b = parse_line(line)
        if b:
            books.append(b)

    payload = {"books": books}
    blob = json.dumps(payload, indent=2, ensure_ascii=False)

    if args.stdout or not out_path:
        sys.stdout.write(blob + "\n")
    else:
        with open(out_path, "w", encoding="utf-8") as fh:
            fh.write(blob + "\n")
        flagged = sum(1 for b in books if b.get("needs_review"))
        print("wrote %s (%d books, %d flagged for review)" % (out_path, len(books), flagged))
        for b in books:
            if b.get("needs_review"):
                print("  ? %s -- %s" % (b.get("title") or "(no title)", b.get("review_reason")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
