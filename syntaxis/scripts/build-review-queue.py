#!/usr/bin/env python3
"""Build a consolidated review queue for staged Syntaxis candidates.

Problem this solves
-------------------
The staging queue accumulates across many weekly runs, and each run writes its
OWN review artifact. The review artifacts live in three places: the pack's
`review/` dir, the iCloud `_review` dir, and (before 2026-08-10) under the old
`lexicon` pack name. Reviewing "the candidates" therefore meant finding
several files scattered across several locations, some of which had been
staged but never presented for review at all.

This script builds ONE queue that:
  - enumerates every staged candidate not yet promoted,
  - reconciles it against every review artifact that mentions it,
  - carries forward any approval already recorded (so a candidate approved in
    an older batch is not re-litigated),
  - writes a single artifact with `- [ ] approve` / `- [x] approve` per
    candidate, sorted best-score-first,
  - notes which batch each candidate came from.

It approves nothing. It only consolidates and preserves prior approvals.

Usage:
    python3 build-review-queue.py
    python3 build-review-queue.py --pack <dir>
    python3 build-review-queue.py --include-promoted   # also list promoted ones
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

DEFAULT_PACK = Path.home() / ".openclaw/workspace/projects/syntaxis/packs/spatial-composition"

# A review entry looks like:
#   ### Some Name (`C-033-002`)
#
#   - [ ] approve
#   - **Score:** 0.845
HEADER_RE = re.compile(r"###\s+(.+?)\s*\(`([^`]+)`\)")
APPROVE_RE = re.compile(r"^\s*-\s*\[([ xX])\]\s*approve", re.M)
SCORE_RE = re.compile(r"\*\*Score:\*\*\s*([\d.]+)")


def parse_review(path: Path) -> dict:
    """Extract {candidate_id: approved_bool} from a review artifact."""
    try:
        text = path.read_text(errors="replace")
    except Exception:
        return {}
    out = {}
    current = None
    for line in text.splitlines():
        m = HEADER_RE.search(line)
        if m:
            current = m.group(2)
            out.setdefault(current, False)
            continue
        if current:
            am = APPROVE_RE.match(line)
            if am:
                out[current] = am.group(1).lower() == "x"
    return out


def _icloud_sources(icloud: Path) -> list:
    """List iCloud staging artifacts WITHOUT hanging on a wedged CloudDocs mount.

    Reading `~/Library/Mobile Documents/com~apple~CloudDocs/...` can block
    forever: `Path.exists()` returns, but `os.scandir` on that path never
    does (measured 2026-11-15: the directory lists 0 entries via `ls`, yet
    `os.scandir` hung past a 30s timeout and `pathlib.glob` past 60s).

    So the listing runs in a child process with a hard wall-clock bound. If
    the child times out we fall back to no iCloud sources and say so on
    stderr -- a degraded queue is strictly better than a hung step that
    silently stops rebuilding.
    """
    timeout = float(os.environ.get("SYNTAXIS_ICLOUD_TIMEOUT", "20"))
    code = (
        "import os,sys\n"
        "try:\n"
        "    for e in sorted(os.scandir(sys.argv[1]), key=lambda x: x.name):\n"
        "        if e.name.startswith('Syntaxis-') and e.name.endswith('-staging-.md'):\n"
        "            print(e.path)\n"
        "except Exception as exc:\n"
        "    print('ERR', exc, file=sys.stderr)\n"
    )
    try:
        proc = subprocess.run(
            [sys.executable, "-c", code, str(icloud)],
            capture_output=True, text=True, timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        print(
            f"  iCloud review dir not readable within {timeout:.0f}s -- "
            f"skipping iCloud sources ({icloud})",
            file=sys.stderr,
        )
        return []
    except Exception as exc:
        print(f"  iCloud review dir unreadable ({exc}) -- skipping", file=sys.stderr)
        return []

    out = []
    for line in proc.stdout.splitlines():
        line = line.strip()
        if line and line.startswith("/"):
            out.append(Path(line))
    if not out and proc.stderr.strip():
        print(f"  iCloud review dir: {proc.stderr.strip()[:200]}", file=sys.stderr)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="Build a consolidated Syntaxis review queue")
    ap.add_argument("--pack", default=str(DEFAULT_PACK))
    ap.add_argument("--out", default=None)
    ap.add_argument("--include-promoted", action="store_true")
    args = ap.parse_args()

    pack = Path(args.pack).expanduser()
    staging = pack / "staging"
    review_dir = pack / "review"
    manifest = json.loads((pack / "pack.json").read_text())

    if not staging.exists():
        print(f"No staging directory: {staging}", file=sys.stderr)
        return 2

    # --- Live (already promoted) ids ----------------------------------------
    live_ids = {e.get("id") for e in manifest.get("entries", []) if e.get("id")}

    # --- Reconcile every review artifact we can find -----------------------
    approvals: dict[str, bool] = {}
    sources: list[Path] = []
    if review_dir.exists():
        # Exclude the generated queue itself -- it is an OUTPUT, not an input,
        # and reading it back would make approvals self-referential.
        sources.extend(
            f for f in sorted(review_dir.glob("*.md")) if f.name != "QUEUE.md"
        )
    icloud = Path.home() / (
        "Library/Mobile Documents/com~apple~CloudDocs/Documents/_review")
    # 2026-11-15: reading this CloudDocs directory HANGS. `icloud.exists()`
    # returns, but `os.scandir` on it never returns -- the CloudDocs daemon
    # does not answer for this path and the syscall blocks indefinitely.
    # That made build-review-queue.py exceed 5 minutes and blow its 120s
    # flow-step timeout, so the "rebuild the queue" step silently stopped
    # running (the flow's on_fail is "warn", so it kept going and the queue
    # went stale).
    #
    # The fix is to bound the access in a SUBPROCESS with a hard timeout, so
    # a hung CloudDocs mount degrades to "no iCloud sources" instead of
    # hanging the whole step. Set SYNTAXIS_ICLOUD_TIMEOUT to change the bound.
    sources.extend(_icloud_sources(icloud))

    for src in sources:
        found = parse_review(src)
        for cid, approved in found.items():
            # An approval in ANY artifact counts. Never downgrade.
            approvals[cid] = approvals.get(cid, False) or approved

    # --- Enumerate staged candidates ---------------------------------------
    candidates = []
    for f in sorted(staging.glob("candidate-*.json")):
        try:
            d = json.loads(f.read_text())
        except Exception as e:
            print(f"  skip {f.name}: {e}", file=sys.stderr)
            continue
        cid = d.get("id")
        if not cid:
            continue
        promoted = cid in live_ids
        # Promoted candidates are still listed (in the "already live" section)
        # so the queue is a complete picture of the staging dir. The
        # --include-promoted flag is not needed: excluding them here made the
        # "already in the live pack" count always zero.
        candidates.append({
            "id": cid,
            "name": d.get("name", cid),
            "score": d.get("score", 0),
            "parents": d.get("parents") or (d.get("derivation") or {}).get("parents", []),
            "stagedAt": d.get("stagedAt", ""),
            "promoted": promoted,
            "approved": approvals.get(cid, False),
        })

    candidates.sort(key=lambda c: (-c["score"], c["id"]))

    pending = [c for c in candidates if not c["promoted"] and not c["approved"]]
    carried = [c for c in candidates if c["approved"] and not c["promoted"]]
    already = [c for c in candidates if c["promoted"]]

    # --- Write the queue ---------------------------------------------------
    out_path = Path(args.out).expanduser() if args.out else (review_dir / "QUEUE.md")
    review_dir.mkdir(parents=True, exist_ok=True)

    lines = []
    lines.append("# Syntaxis — Spatial Composition review queue")
    lines.append("")
    lines.append(f"**Pack:** {manifest.get('packId')} v{manifest.get('version')}  ")
    lines.append(f"**Generated:** {__import__('datetime').datetime.now().isoformat(timespec='seconds')}  ")
    lines.append(f"**Queue file:** `{out_path}`  ")
    lines.append(f"**Promotion threshold:** {manifest.get('governance', {}).get('promotionThreshold')}  ")
    lines.append("")
    lines.append("## How to review")
    lines.append("")
    lines.append("1. Render the candidates so you can *see* them:")
    lines.append("   ```bash")
    lines.append(f"   node {pack.parent.parent / 'scripts' / 'render-staged-svgs.js'}")
    lines.append("   ```")
    lines.append(f"   then open `{review_dir / 'renders' / 'index.html'}`.")
    lines.append("2. Judge each candidate **by eye**, not by score. The score measures")
    lines.append("   structural quality (balance, variety, stability), not aesthetic merit.")
    lines.append("3. Approve by changing `- [ ] approve` to `- [x] approve` below.")
    lines.append("4. Promote:")
    lines.append("   ```bash")
    lines.append(f"   node {pack.parent.parent / 'scripts' / 'promote-reviewed.js'} \\")
    lines.append(f"        --pack {pack} --review {out_path}")
    lines.append("   ```")
    lines.append("")
    lines.append("Approving here is the ONLY way a candidate enters the live pack.")
    lines.append("")

    lines.append("## Summary")
    lines.append("")
    lines.append(f"- **Pending review:** {len(pending)}")
    lines.append(f"- **Already approved** (carried forward, awaiting promotion): {len(carried)}")
    lines.append(f"- **Already in the live pack:** {len(already)}")
    lines.append("")

    if carried:
        lines.append("## Already approved — awaiting promotion")
        lines.append("")
        lines.append("These were approved in an earlier batch. Re-approve or leave as-is;")
        lines.append("promotion will include them.")
        lines.append("")
        for c in carried:
            lines.append(f"### {c['name']} (`{c['id']}`)")
            lines.append("")
            lines.append("- [x] approve")
            lines.append(f"- **Score:** {c['score']:.3f}")
            lines.append(f"- **Parents:** {' + '.join(c['parents'])}")
            lines.append(f"- **Staged:** {c['stagedAt']}")
            lines.append("")

    lines.append("## Pending review")
    lines.append("")
    lines.append("| # | id | name | score | parents |")
    lines.append("|---|----|------|-------|---------|")
    for i, c in enumerate(pending, 1):
        lines.append(f"| {i} | `{c['id']}` | {c['name']} | {c['score']:.3f} | "
                     f"{' + '.join(c['parents'])} |")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## Candidates in detail")
    lines.append("")
    for c in pending:
        lines.append(f"### {c['name']} (`{c['id']}`)")
        lines.append("")
        lines.append("- [ ] approve")
        lines.append(f"- **Score:** {c['score']:.3f}")
        lines.append(f"- **Parents:** {' + '.join(c['parents'])}")
        lines.append(f"- **Staged:** {c['stagedAt']}")
        lines.append("")

    if already:
        lines.append("---")
        lines.append("")
        lines.append("## Already in the live pack")
        lines.append("")
        for c in already:
            lines.append(f"- `{c['id']}` {c['name']} (score {c['score']:.3f}) — promoted")
        lines.append("")

    out_path.write_text("\n".join(lines))

    print(f"Queue written: {out_path}")
    print(f"  pending review : {len(pending)}")
    print(f"  already approved (carried): {len(carried)}")
    print(f"  already live   : {len(already)}")
    print(f"  review artifacts reconciled: {len(sources)}")
    for s in sources:
        print(f"    - {s}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
