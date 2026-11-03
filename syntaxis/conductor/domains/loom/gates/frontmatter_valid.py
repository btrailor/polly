#!/usr/bin/env python3
"""Gate helper: validate frontmatter of the most recently created scene file.

Checks that frontmatter exists, has required fields (scene, title, status,
pov, word_count), and that pov, setting, and arc_beat are non-empty.

Exit 0 = pass, Exit 1 = fail.
"""
import sys
import re
from pathlib import Path


def main():
    scene_path = Path(sys.argv[1])
    text = scene_path.read_text(encoding="utf-8", errors="replace")

    if not text.startswith("---"):
        print("FAIL: no frontmatter delimiter at start of file", file=sys.stderr)
        sys.exit(1)

    end = text.find("---", 3)
    if end < 0:
        print("FAIL: no closing frontmatter delimiter", file=sys.stderr)
        sys.exit(1)

    fm_text = text[3:end].strip()

    # Parse frontmatter into a dict
    fm = {}
    for line in fm_text.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            fm[k.strip()] = v.strip().strip('"').strip("'")

    required = ["scene", "title", "status", "pov", "word_count"]
    missing = [f for f in required if f not in fm]
    if missing:
        print(f"FAIL: missing frontmatter fields: {missing}", file=sys.stderr)
        sys.exit(1)

    # Check that pov, setting, and arc_beat are non-empty (not just whitespace)
    non_empty_required = ["pov", "setting", "arc_beat"]
    empty_fields = []
    for field in non_empty_required:
        val = fm.get(field, "").strip()
        if not val or val in ("(unspecified)", "\u2014", "-"):
            empty_fields.append(field)

    if empty_fields:
        print(f"FAIL: frontmatter fields have empty values: {empty_fields}", file=sys.stderr)
        sys.exit(1)

    print(f"PASS: frontmatter valid in {scene_path.name}")


if __name__ == "__main__":
    main()