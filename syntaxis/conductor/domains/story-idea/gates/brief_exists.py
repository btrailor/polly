#!/usr/bin/env python3
"""Gate helper: validate idea/brief.md frontmatter and premise section."""
import re
import sys
from pathlib import Path


def main():
    if len(sys.argv) < 2:
        print("FAIL: missing brief path argument", file=sys.stderr)
        sys.exit(1)

    brief_path = Path(sys.argv[1])
    if not brief_path.exists():
        print(f"FAIL: {brief_path} does not exist", file=sys.stderr)
        sys.exit(1)

    text = brief_path.read_text(encoding="utf-8", errors="replace")

    if not text.startswith("---"):
        print("FAIL: brief.md has no YAML frontmatter", file=sys.stderr)
        sys.exit(1)

    end = text.find("---", 3)
    if end < 0:
        print("FAIL: brief.md frontmatter never closes", file=sys.stderr)
        sys.exit(1)

    fm_text = text[3:end].strip()
    fm = {}
    for line in fm_text.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            fm[k.strip()] = v.strip().strip('"').strip("'")

    required = ["title", "slug", "form", "created", "status"]
    missing = [k for k in required if k not in fm]
    if missing:
        print(f"FAIL: missing frontmatter keys: {missing}", file=sys.stderr)
        sys.exit(1)

    # Non-empty premise section
    m = re.search(r"^## Premise\s*\n(.*?)(?=^\n?## |\Z)", text, re.S | re.M)
    if not m:
        print("FAIL: no ## Premise section", file=sys.stderr)
        sys.exit(1)

    premise = m.group(1).strip()
    if not premise:
        print("FAIL: ## Premise section is empty", file=sys.stderr)
        sys.exit(1)

    print(f"PASS: brief.md valid at {brief_path}")


if __name__ == "__main__":
    main()
