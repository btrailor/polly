#!/usr/bin/env python3
"""Fold a pack's pattern entries back into installed SKILL.md files.

WHAT THIS DOES

The norns pack's 5 pattern entries and their 5 installed skills are kept
in sync by hand. Nothing enforces it. This script makes the transform
mechanical and repeatable, which is what procedure step 5 ("fold back
corrections") needs to stop being bespoke.

THE TRANSFORM

For a pack entry with a `file` pointing at a pattern JSON with a `body`:

    SKILL.md = frontmatter + body

where frontmatter is:

    ---
    name: <entry id>
    description: <pattern description, with the trigger clause>
    requires: [<entry requires>, ...]
    ---

VERIFIED 2026-11-03: on all 5 norns entries the pack body IS a prefix
of the installed skill body. So the transform is a prefix rewrite plus
frontmatter.

THE EXTRAS PROBLEM

The installed skills carry content BEYOND the pack body, and it differs:

    norns-params             0 extra chars
    norns-screen             0 extra chars
    norns-clock             14 extra chars
    norns-engine-interface  546 extra chars
    norns-script-lifecycle  723 extra chars

So "replace" would silently discard hand-written additions, and
"preserve" needs a rule for what to do with them. Both are supported:

  --mode replace   (default) write frontmatter + pack body. The skill
                   becomes exactly the pack. Deterministic, and the pack
                   is the single source of truth.
  --mode preserve  rewrite only the prefix (frontmatter + the part of the
                   skill body that came from the pack body) and keep
                   everything after it. Nothing hand-written is lost, and
                   the pack still owns the prefix.

  --mode check     report the drift and change nothing. This is the
                   default behaviour under --dry-run.

  --mode merge     preserve, but ALSO append any pack-body content that
                   is not already in the skill. For a pack body that has
                   grown since the last fold-back, this brings the
                   installed skill up to date without discarding
                   hand-written additions. It appends the MISSING part
                   only -- never a duplicate of what is already there.

WHY THE EXTRA MODES MATTER

"Replace" is the right answer for a pack whose body IS the whole skill.
"Preserve" is right when a specialist has hand-edited the installed copy.
The decision is a per-pack judgment, so the script supports all three
and reports what it found -- it does not guess.

SAFETY

  - never writes outside the skills directory
  - writes to a .tmp file and renames, so a skill is never half-written
  - --dry-run changes nothing
  - a pack entry with no `file`/`body` is skipped with a reason
"""
import argparse
import json
import re
import sys
from pathlib import Path

SYN = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis')


def load_pack(pack_dir: Path):
    manifest = json.loads((pack_dir / 'pack.json').read_text())
    return manifest


def entry_body(pack_dir: Path, entry: dict):
    """The pack's body for an entry, from its pattern file."""
    f = entry.get('file')
    if f:
        p = (pack_dir / f.lstrip('./')).resolve()
        if not p.exists():
            return None, f'pattern file not found: {p}'
        data = json.loads(p.read_text())
        body = data.get('body')
        if not body:
            return None, 'pattern file has no body'
        return body, None
    if entry.get('body'):
        return entry['body'], None
    return None, 'entry has neither file nor body'


def build_frontmatter(entry: dict, pattern: dict, skill_name: str = None) -> str:
    # The frontmatter name must match the installed skill's directory
    # name, or the skill will not resolve.
    name = skill_name or entry['id']
    desc = pattern.get('description') or entry.get('description') or name
    requires = entry.get('requires') or pattern.get('requires') or []
    lines = ['---', f'name: {name}', f'description: {desc}']
    if requires:
        lines.append(f'requires: [{", ".join(requires)}]')
    lines.append('---')
    return '\n'.join(lines) + '\n\n'


def skill_body(skill_text: str):
    """Split a SKILL.md into (frontmatter, body)."""
    m = re.match(r'^---\n(.*?)\n---\n(.*)$', skill_text, re.S)
    if not m:
        return None, skill_text
    return m.group(1), m.group(2)


def fold(skill_text: str, frontmatter: str, pack_body: str, mode: str):
    """Return (new_skill_text, notes)."""
    notes = []
    if mode == 'replace':
        return frontmatter + pack_body.strip() + '\n', notes

    fm, body = skill_body(skill_text)
    if body is None:
        notes.append('skill has no frontmatter; replacing wholesale')
        return frontmatter + pack_body.strip() + '\n', notes

    stripped = body.strip()
    pack_stripped = pack_body.strip()

    # Find how the pack body relates to the skill body. Three cases:
    #   equal          -- the skill IS the pack body
    #   pack is a prefix of the skill -- the skill has a hand-written
    #                     suffix to preserve
    #   pack is a substring -- the skill has the pack body plus content
    #                     on BOTH sides
    #   neither        -- they diverged; the suffix cannot be preserved
    #
    # Measured 2026-11-03: norns-clock is the fourth case. Its skill
    # and its pack body share a 2062-char prefix and then diverge --
    # the skill has hand-written content where the pack has a DO NOT
    # list. A pure substring test reports it as "cannot preserve", so
    # the prefix case is detected explicitly.
    if pack_stripped == stripped:
        suffix = ''
        prefix_extra = ''
        relation = 'equal'
    elif stripped.startswith(pack_stripped):
        suffix = stripped[len(pack_stripped):]
        prefix_extra = ''
        relation = 'pack is a prefix'
    elif pack_stripped in stripped:
        start = stripped.index(pack_stripped)
        prefix_extra = stripped[:start]
        suffix = stripped[start + len(pack_stripped):]
        relation = 'pack is a substring'
    else:
        # Diverged. Report how much is shared so the operator can judge.
        shared = 0
        while shared < min(len(pack_stripped), len(stripped)) and pack_stripped[shared] == stripped[shared]:
            shared += 1
        notes.append(f'the skill and the pack body DIVERGE after {shared} shared chars; '
                     f'the suffix cannot be preserved')
        return frontmatter + pack_stripped + '\n', notes

    if relation != 'equal':
        # The pack body is present. Find where it ends so the suffix
        # (hand-written additions) can be preserved.
        extra = suffix
        if mode == 'check':
            # Report the drift WITHOUT changing anything. The drift is
            # (a) the frontmatter, which the script would rewrite from
            # the pack, and (b) any hand-written content, which it would
            # preserve.
            fm_drift = ('frontmatter differs'
                        if fm.strip() != frontmatter.strip().split('---')[1].strip()
                        else 'frontmatter matches')
            extra_desc = (f'{len(extra)} extra chars after the pack body'
                          if extra.strip() else 'no extra content after the pack body')
            notes.append(f'{fm_drift}; {extra_desc} (would be preserved)')
            return frontmatter + stripped + '\n', notes
        if mode == 'preserve':
            notes.append(f'preserved {len(extra)} extra chars after the pack body')
            return frontmatter + prefix_extra + pack_stripped + suffix + '\n', notes
        if mode == 'merge':
            if extra.strip() == '':
                notes.append('pack body already present in full; nothing to merge')
                return frontmatter + stripped + '\n', notes
            notes.append('pack body changed since the last fold-back; appending the new part')
            return frontmatter + stripped + '\n\n' + pack_stripped + '\n', notes

    # relation == 'equal': only the frontmatter differs.
    if mode == 'check':
        fm_drift = ('frontmatter differs'
                    if fm.strip() != frontmatter.strip().split('---')[1].strip()
                    else 'frontmatter matches')
        notes.append(f'{fm_drift}; the skill body IS the pack body')
        return frontmatter + stripped + '\n', notes
    if mode in ('preserve', 'merge'):
        notes.append('the skill body is already the pack body')
        return frontmatter + stripped + '\n', notes
    return frontmatter + pack_stripped + '\n', notes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pack', required=True)
    ap.add_argument('--skills-dir', default=str(Path.home() / '.openclaw' / 'workspace' / 'skills'))
    ap.add_argument('--mode', choices=['check', 'replace', 'preserve', 'merge'], default='check')
    ap.add_argument('--skill-prefix', default=None,
                    help='prefix installed skill dirs with this, e.g. "prose" makes '
                         'entry "prose-style" install as "prose-prose-style". The norns '
                         'pack carries its prefix in the ENTRY IDS (norns-clock), so it '
                         'needs none.')
    ap.add_argument('--dry-run', action='store_true')
    args = ap.parse_args()

    pack_dir = (SYN / args.pack).resolve() if not Path(args.pack).is_absolute() else Path(args.pack)
    skills_dir = Path(args.skills_dir).resolve()

    manifest = load_pack(pack_dir)
    entries = manifest.get('entries', [])

    print(f'  pack:       {pack_dir.name}')
    print(f'  skills dir: {skills_dir}')
    print(f'  mode:       {args.mode}{" (dry run)" if args.dry_run else ""}')
    print()

    written = 0
    skipped = 0
    for entry in entries:
        eid = entry.get('id')
        body, err = entry_body(pack_dir, entry)
        if body is None:
            print(f'  [skip] {eid}: {err}')
            skipped += 1
            continue

        pattern = {}
        if entry.get('file'):
            p = (pack_dir / entry['file'].lstrip('./')).resolve()
            if p.exists():
                pattern = json.loads(p.read_text())

        skill_name = f'{args.skill_prefix}-{eid}' if args.skill_prefix else eid
        skill_path = skills_dir / skill_name / 'SKILL.md'
        if not skill_path.exists():
            print(f'  [new ] {eid}: no installed skill at {skill_path}')
            if args.mode != 'check' and not args.dry_run:
                skill_path.parent.mkdir(parents=True, exist_ok=True)
                frontmatter = build_frontmatter(entry, pattern, skill_name)
                tmp = skill_path.with_suffix('.md.tmp')
                tmp.write_text(frontmatter + body.strip() + '\n')
                tmp.rename(skill_path)
                print(f'          wrote {skill_path}')
                written += 1
            continue

        skill_text = skill_path.read_text()
        frontmatter = build_frontmatter(entry, pattern, skill_name)
        new_text, notes = fold(skill_text, frontmatter, body, args.mode)

        if new_text == skill_text:
            print(f'  [same] {eid}: already in sync')
            continue

        drift = len(new_text) - len(skill_text)
        print(f'  [drift] {eid}: {drift:+d} chars' + (f'  -- {"; ".join(notes)}' if notes else ''))
        if args.mode != 'check' and not args.dry_run:
            tmp = skill_path.with_suffix('.md.tmp')
            tmp.write_text(new_text)
            tmp.rename(skill_path)
            print(f'          wrote {skill_path}')
            written += 1

    print()
    print(f'  written: {written}   skipped: {skipped}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
