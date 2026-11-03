#!/usr/bin/env python3
"""
growth_write_triage.py — Write the flow's triage note into the review artifact.

Runs as a `script` step at the END of the `lexicographer-growth` flow. It
receives the infer step's output through a step reference
(`${steps.review_note.<field>}`) and writes a short triage section into the
review artifact a human actually opens.

Before this, the flow's triage note was computed and then buried in
conductor/flows/.lexicographer-growth-state.json — a state file no human
opens. The review artifact is the thing Brett reads, so the triage belongs
there.

Usage:
  growth_write_triage.py --artifact <path> --note '<json>'
  growth_write_triage.py --artifact <path> --note-file <path>
"""
import argparse
import json
import os
import sys
from pathlib import Path
from typing import Optional

MARKER = "## Triage (model-assisted)"


def parse_watching(raw: str):
    """Parse the --watching value.

    The flow passes the infer step's `worthWatching` list through a step
    reference, which renders it as JSON (["C-1","C-2"]). Accept that, and
    also accept a plain comma-separated list, so the script is usable by
    hand as well.
    """
    raw = (raw or "").strip()
    if not raw:
        return []
    if raw.startswith("["):
        try:
            val = json.loads(raw)
            if isinstance(val, list):
                return [str(v).strip() for v in val if str(v).strip()]
        except Exception:
            pass
    return [w.strip().strip("'\"") for w in raw.split(",") if w.strip().strip("'\"")]


def format_triage(note: dict) -> str:
    """Render the model's note as a compact markdown block."""
    if not isinstance(note, dict):
        return ""

    lines = []
    summary = str(note.get("summary", "")).strip()
    if summary:
        lines.append(summary)

    watching = note.get("worthWatching")
    if isinstance(watching, list) and watching:
        ids = [str(w).strip() for w in watching if str(w).strip()]
        if ids:
            lines.append("")
            lines.append("**Worth a look first:** " + ", ".join(f"`{i}`" for i in ids))

    first = str(note.get("firstToLook", "")).strip()
    if first:
        lines.append("")
        lines.append(f"**Start here:** `{first}`")

    lines.append("")
    lines.append("_Triage is a model suggestion over structural scores only. "
                 "It does not approve anything — judge by eye at the renders._")
    return "\n".join(lines)


def find_artifact(pack_dir: str, seed: str = "") -> Optional[Path]:
    """Find the review artifact this run produced.

    The filename embeds the date and the seed (`...-staging-2026-11-03-seed
    20261103.md`), and neither is known until the run happens -- so the
    artifact is DISCOVERED, not passed in.
    """
    review = Path(os.path.expanduser(pack_dir)) / "review"
    if not review.exists():
        return None
    candidates = sorted(review.glob("Syntaxis-Spatial-Composition-staging-*.md"))
    if not candidates:
        return None
    if seed:
        exact = [c for c in candidates if c.name.endswith(f"-seed{seed}.md")]
        if exact:
            return exact[-1]
        # The seed may carry a suffix the filename does not use.
        stem = seed.split("-")[0]
        loose = [c for c in candidates if stem and stem in c.name]
        if loose:
            return loose[-1]
    # Newest wins: the staging artifact carries the run's timestamp.
    return candidates[-1]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--artifact", default="", help="review artifact to update")
    ap.add_argument("--pack", default="", help="pack dir; the artifact is discovered from it")
    ap.add_argument("--seed", default="", help="the run's seed, used to find the artifact")
    ap.add_argument("--note", default="", help="the triage note as JSON")
    ap.add_argument("--note-file", default="", help="file holding the triage note as JSON")
    ap.add_argument("--summary", default="", help="triage summary (alternative to --note)")
    ap.add_argument("--watching", default="", help="comma-separated candidate ids worth watching")
    ap.add_argument("--first", default="", help="the candidate id to start with")
    args = ap.parse_args()

    artifact = None
    if args.artifact:
        artifact = Path(os.path.expanduser(args.artifact))
    elif args.pack:
        artifact = find_artifact(args.pack, args.seed)
    if artifact is None:
        print("no review artifact to write (pass --artifact or --pack)", file=sys.stderr)
        return 1
    if not artifact.exists():
        print(f"review artifact not found: {artifact}", file=sys.stderr)
        return 1

    raw = args.note
    if args.note_file:
        fp = Path(os.path.expanduser(args.note_file))
        if not fp.exists():
            print(f"note file not found: {fp}", file=sys.stderr)
            return 1
        raw = fp.read_text()

    raw = raw.strip()
    if not raw and (args.summary or args.watching or args.first):
        raw = json.dumps({
            "summary": args.summary,
            "worthWatching": parse_watching(args.watching),
            "firstToLook": args.first,
        })

    if not raw:
        print("no triage note supplied; nothing to write", file=sys.stderr)
        return 0

    try:
        note = json.loads(raw)
    except Exception as e:
        print(f"triage note is not valid JSON: {e}", file=sys.stderr)
        return 1

    body = format_triage(note)
    if not body:
        print("triage note produced no content", file=sys.stderr)
        return 0

    text = artifact.read_text()

    # Replace an existing triage section, or insert one before "## Candidates"
    # so it sits above the candidate list a human scrolls through.
    if MARKER in text:
        head, _, tail = text.partition(MARKER)
        # Drop the old section: everything up to the next "## " heading.
        rest = tail
        idx = rest.find("\n## ")
        if idx != -1:
            rest = rest[idx + 1:]
        text = head.rstrip() + "\n\n" + MARKER + "\n\n" + body + "\n\n" + rest.lstrip("\n")
    else:
        anchor = "\n## Candidates"
        if anchor in text:
            head, _, tail = text.partition(anchor)
            text = head.rstrip() + "\n\n" + MARKER + "\n\n" + body + "\n" + anchor + tail
        else:
            text = text.rstrip() + "\n\n" + MARKER + "\n\n" + body + "\n"

    artifact.write_text(text)
    print(f"triage written to {artifact}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
