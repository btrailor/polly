#!/usr/bin/env python3
"""Gate helper: verify a world-bible domain has a populated .md file."""
import re
import sys
from pathlib import Path


def main():
    if len(sys.argv) < 3:
        print("FAIL: missing world-bible dir and domain args", file=sys.stderr)
        sys.exit(1)

    wb_dir = Path(sys.argv[1])
    domain = sys.argv[2]
    domain_dir = wb_dir / domain

    if not domain_dir.is_dir():
        print(f"FAIL: domain dir not found: {domain_dir}", file=sys.stderr)
        sys.exit(1)

    files = sorted([f for f in domain_dir.glob("*.md") if f.is_file()])
    if not files:
        print(f"FAIL: no .md files in {domain_dir}", file=sys.stderr)
        sys.exit(1)

    for f in files:
        text = f.read_text(encoding="utf-8", errors="replace")
        if not text.startswith("---"):
            continue
        end = text.find("---", 3)
        if end < 0:
            continue
        body = text[end + 3 :]
        words = len(re.findall(r"\w+", body))
        if words >= 200:
            print(f"PASS: {f.name} has {words} words in {domain}")
            sys.exit(0)

    print(f"FAIL: no file in {domain_dir} has ≥200 words and valid frontmatter", file=sys.stderr)
    sys.exit(1)


if __name__ == "__main__":
    main()
