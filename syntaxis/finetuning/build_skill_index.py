#!/usr/bin/env python3
"""Generate the Polly Router's available-skills index from the LIVE catalog.

WHY THIS EXISTS
---------------
The router reads its skill signal from
`~/.openclaw/workspace/skills/available-skills/SKILL.md`. That file was
last touched on 2026-07-11 and has rotted in two ways:

1. It lists skills that NO LONGER EXIST. Measured 2026-12-18: 14 of its
   26 entries pointed at nothing. The router would match one of those
   (its trigger keywords fire) and then fail to load its body --
   83 occurrences of "matched skill but procedure not found" in the
   router log.

2. It lists NO skills that were learned since. Every skill the system
   learned through Skill Workshop, and every Syntaxis pack skill, is
   invisible to the router.

A hand-maintained index is a rot vector. This script derives it from
what is actually on disk, so it cannot go stale.

WHAT IT EMITS
--------------
The exact table format the router's `skillCoverage.ts` parses:

    | `skill-name` | One-line purpose | trigger, keywords |

The parser requires the backticked name, and splits triggers on `,`
and `;`. So the emitted file is deliberately plain.

WHERE THE DATA COMES FROM
-------------------------
  - state-dir skills   `~/.openclaw/skills/<name>/SKILL.md`
                        frontmatter: name, description
  - workspace skills   `~/.openclaw/workspace/skills/<name>/SKILL.md`
                        (the Syntaxis pack skills)
  - pack patterns      `syntaxis/packs/<pack>/patterns/<entry>.json`
                        name, description, techniqueIds

A skill is emitted ONLY if its body actually exists. That is the whole
point: an index entry is a promise that the router can load the body.

TRIGGERS
--------
A skill's triggers come from, in order of preference:
  1. an explicit `triggers` list in its frontmatter
  2. the "## When to use" section of its body, when present
  3. its techniqueIds (for pack patterns)
  4. keywords derived from its name and description

Triggers are what the router MATCHES on, so they must be phrases a
request would actually contain.

Usage:
    python3 build_skill_index.py                 # write the index
    python3 build_skill_index.py --dry-run       # print what would change
    python3 build_skill_index.py --check         # exit 1 if stale (for cron)
"""

import argparse
import json
import os
import pathlib
import re
import sys

STATE_DIR = pathlib.Path(os.environ.get("OPENCLAW_STATE_DIR", "~/.openclaw")).expanduser()
WORKSPACE = STATE_DIR / "workspace"
SKILLS_ROOTS = [
    STATE_DIR / "skills",
    WORKSPACE / "skills",
]
PACKS_DIR = WORKSPACE / "main" / "syntaxis" / "packs"
INDEX_PATH = WORKSPACE / "skills" / "available-skills" / "SKILL.md"


def parse_frontmatter(text):
    """Return (name, description, triggers) from a SKILL.md frontmatter."""
    if not text.startswith("---"):
        return None, None, []
    end = text.find("\n---", 3)
    if end == -1:
        return None, None, []
    fm = text[3:end]
    name = desc = None
    triggers = []
    m = re.search(r"^name:\s*(.+)$", fm, re.M)
    if m:
        name = m.group(1).strip().strip('"\'')
    m = re.search(r"^description:\s*(.+)$", fm, re.M)
    if m:
        desc = m.group(1).strip().strip('"\'')
    m = re.search(r"^triggers:\s*\[(.*)\]$", fm, re.M)
    if m:
        triggers = [t.strip().strip('"\'') for t in m.group(1).split(",") if t.strip()]
    return name, desc, triggers


def when_to_use_triggers(body):
    """Pull trigger phrases out of a '## When to use' section."""
    m = re.search(r"##\s*When to use\s*\n(.*?)(?:\n##\s|\Z)", body, re.S | re.I)
    if not m:
        return []
    out = []
    for line in m.group(1).splitlines():
        line = line.strip()
        if not line.startswith("-"):
            continue
        phrase = line.lstrip("- ").strip()
        # Keep it to the leading clause -- a trigger is a phrase, not a
        # sentence the request would never contain verbatim.
        phrase = re.split(r"[.:,]", phrase)[0].strip()
        if 3 <= len(phrase) <= 60:
            out.append(phrase)
    return out[:8]


def collect_file_skills():
    """Every real skill with a loadable body."""
    found = {}
    for root in SKILLS_ROOTS:
        if not root.exists():
            continue
        for d in sorted(root.iterdir()):
            skill_md = d / "SKILL.md"
            if not d.is_dir() or not skill_md.exists():
                continue
            try:
                text = skill_md.read_text(errors="replace")
            except Exception:
                continue
            name, desc, triggers = parse_frontmatter(text)
            if not name:
                continue
            body = text[text.find("\n---", 3) + 4:] if "\n---" in text[:400] else text
            if not triggers:
                triggers = when_to_use_triggers(body)
            found[name] = {
                "name": name,
                "description": desc or "",
                "triggers": triggers,
                "root": root.name,
                "file": str(skill_md),
            }
    return found


def collect_pack_skills():
    """Syntaxis pack patterns, which the router matches semantically."""
    found = {}
    if not PACKS_DIR.exists():
        return found
    for pack_dir in sorted(PACKS_DIR.iterdir()):
        pat_dir = pack_dir / "patterns"
        if not pat_dir.is_dir():
            continue
        for pf in sorted(pat_dir.glob("*.json")):
            try:
                d = json.loads(pf.read_text())
            except Exception:
                continue
            entry_id = d.get("id")
            if not entry_id:
                continue
            desc = d.get("description") or ""
            trig = list(d.get("techniqueIds") or [])
            # The pack-qualified name is what the ROUTER RECORDS, so the
            # index must use that exact form or the two will not line up.
            #
            # Measured 2026-12-18: the live decision log records skills as
            # `norns-lua/norns-params` and `aleph-bees/aleph-bees-codemap`,
            # while the workspace also has a bare `norns-params/SKILL.md`.
            # Both exist and both are real; only the pack-qualified form
            # matches what the router's semantic probe returns.
            name = f"{pack_dir.name}/{entry_id}"
            found[name] = {
                "name": name,
                "description": desc,
                "triggers": trig,
                "root": "pack",
                # The pattern file's NAME does not always match the entry
                # id: `agent-ops/api-introspection.json` holds the entry
                # `agent-ops-api-introspection`, while
                # `aleph-bees/aleph-bees-codemap.json` holds
                # `aleph-bees-codemap`. Recording the real path is the
                # only way to verify the index against disk instead of
                # against a naming convention.
                "file": str(pf),
            }
    return found


def derive_triggers(skill):
    """Fallback triggers when a skill declares none."""
    trig = list(skill.get("triggers") or [])
    if trig:
        return trig
    out = []
    name = skill["name"].split("/")[-1]
    # The bare name is the strongest signal.
    out.append(name.replace("-", " "))
    desc = skill.get("description") or ""
    for kw in re.findall(r"\b[a-z]{4,}\b", desc.lower())[:6]:
        if kw not in ("with", "that", "this", "from", "when", "into", "your", "each"):
            out.append(kw)
    return out[:6]


def verify_resolvable(skills):
    """Every indexed skill must have a body the router can actually load.

    This is the whole promise of the index. An entry the router matches
    but cannot load produces "matched skill but procedure not found" --
    83 such events in the router log before the index was regenerated.
    """
    bad = []
    for name, s in skills.items():
        f = s.get("file")
        if f and os.path.exists(f):
            continue
        bad.append(name)
    return bad


def render(skills):
    lines = [
        "# Available Skills Index",
        "",
        "<!-- GENERATED FILE -- do not edit by hand.",
        "",
        "Regenerated from the live skill catalog by "
        "`syntaxis/finetuning/../build_skill_index.py`.",
        "Every entry below resolves to a real SKILL.md, so the router can",
        "load the body of anything it matches.",
        "",
        "**Version:** " + "auto-generated",
        "**Purpose:** A compact index of the skills the router may load. "
        "Match the request to the trigger keywords, then load that skill.",
        "",
        "## Skill table",
        "",
        "| Skill | One-line purpose | Trigger keywords |",
        "|-------|------------------|------------------|",
    ]
    for name in sorted(skills):
        s = skills[name]
        desc = (s.get("description") or "").replace("|", "/").replace("\n", " ").strip()
        if not desc:
            desc = "Skill in the live catalog"
        trig = derive_triggers(s)
        trig_str = ", ".join(t for t in trig if t) or name.split("/")[-1]
        lines.append(f"| `{name}` | {desc} | {trig_str} |")
    lines.append("")
    return "\n".join(lines)

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=pathlib.Path, default=INDEX_PATH)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--check", action="store_true",
                    help="exit 1 if the index on disk differs from the generated one")
    args = ap.parse_args()

    skills = collect_file_skills()
    pack_skills = collect_pack_skills()
    # A pack entry and a workspace skill can share a bare name (e.g.
    # `agent-ops-tool-protocol` exists as both a SKILL.md and a pack
    # pattern). The router's PACK probe runs first and returns the
    # pack-qualified name, so the pack form is what gets recorded --
    # the index must carry that form, or the trigger keywords will be
    # matched against a name the router never emits.
    #
    # The bare workspace form is kept only when no pack claims it.
    pack_bare = {n.split("/", 1)[1] for n in pack_skills}
    for bare in pack_bare:
        skills.pop(bare, None)
    skills.update(pack_skills)
    if not skills:
        print("ERROR: no skills found -- refusing to write an empty index", file=sys.stderr)
        return 1

    # Refuse to publish an index whose entries cannot be loaded. A
    # phantom entry is worse than a missing one: the router MATCHES it
    # (its trigger keywords fire) and then fails to read the body.
    unresolvable = verify_resolvable(skills)
    if unresolvable:
        print(f"ERROR: {len(unresolvable)} entries do not resolve to a real "
              f"file -- refusing to write:", file=sys.stderr)
        for u in unresolvable[:20]:
            print(f"    {u}", file=sys.stderr)
        return 1

    content = render(skills)

    current = ""
    if args.out.exists():
        current = args.out.read_text(errors="replace")
    changed = current != content

    if args.check:
        if changed:
            print(f"STALE: {args.out} differs from the live catalog "
                  f"({len(skills)} skills would be indexed)")
            return 1
        print(f"current: {len(skills)} skills")
        return 0

    if args.dry_run:
        old_names = set(re.findall(r"^\|\s*`([^`]+)`", current, re.M))
        new_names = set(re.findall(r"^\|\s*`([^`]+)`", content, re.M))
        print(f"skills in live catalog : {len(new_names)}")
        print(f"skills in current index : {len(old_names)}")
        print(f"  added   : {len(new_names - old_names)}")
        for n in sorted(new_names - old_names):
            print(f"    + {n}")
        print(f"  removed : {len(old_names - new_names)}  (phantom entries)")
        for n in sorted(old_names - new_names):
            print(f"    - {n}")
        print(f"unchanged: {len(old_names & new_names)}")
        return 0

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(content)
    print(f"wrote {len(skills)} skills to {args.out}"
          + (" (changed)" if changed else " (unchanged)"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
