"""Inject installed skills into a specialist's AGENTS.md.

THE NORNS PATTERN

A specialist in injection mode gets its skills by having them embedded
in its AGENTS.md between marker blocks:

    <!-- BEGIN norns-clock -->
    ...the skill's SKILL.md content...
    <!-- END norns-clock -->

The norns workspace does this for all 5 of its skills. The block says
"build artifact — injected per-turn with this file ... Do not hand-edit
below this line; regenerate from the skill files when the lexicon
changes."

That last clause is the point: the AGENTS.md is GENERATED, and the skill
files are the source. So the injection has to be a script, or the
specialist's context drifts from the skills it claims to have.

The alternative -- letting the skills system resolve them -- also works,
and the creative-prose specialist is currently set up that way (its 7
skills show as "ready"). But norns excludes its skills from the skills
system and injects them, because the pack's full text is what the
specialist must reason against: 5 skills is 11,868 chars, and the rules
only make sense together.

So: this script writes the injection blocks, and can also remove them.

  --mode inject   write the blocks (creating them if absent)
  --mode remove   strip the blocks, leaving the rest of the file alone
  --mode check    report which blocks are missing or stale

A block is STALE if the skill file has changed since the block was
written -- detected by a content hash recorded in the block header.
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

SYN = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis')

BEGIN = '<!-- BEGIN {name} -->'
END = '<!-- END {name} -->'
MARKER = '# {pack} LEXICON (build artifact — injected per-turn with this file)'


def skill_content(skill_dir: Path) -> str:
    p = skill_dir / 'SKILL.md'
    return p.read_text().rstrip()


def digest(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def block_for(name: str, content: str, pack: str) -> str:
    return (
        f'{BEGIN.format(name=name)}\n'
        f'<!-- sha256:{digest(content)} -->\n'
        f'{content}\n'
        f'{END.format(name=name)}'
    )


def find_blocks(text: str, name: str):
    b = BEGIN.format(name=name)
    e = END.format(name=name)
    i = text.find(b)
    if i == -1:
        return None
    j = text.find(e, i)
    if j == -1:
        return None
    return i, j + len(e)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pack', required=True)
    ap.add_argument('--workspace', required=True, help='the specialist workspace dir')
    ap.add_argument('--skills-dir', default=str(Path.home() / '.openclaw' / 'workspace' / 'skills'))
    ap.add_argument('--mode', choices=['inject', 'remove', 'check'], default='check')
    ap.add_argument('--dry-run', action='store_true')
    args = ap.parse_args()

    pack_dir = (SYN / args.pack).resolve() if not Path(args.pack).is_absolute() else Path(args.pack)
    ws = Path(args.workspace).resolve()
    skills_dir = Path(args.skills_dir).resolve()
    agents_md = ws / 'AGENTS.md'

    if not agents_md.exists():
        print(f'ERROR: {agents_md} not found', file=sys.stderr)
        return 1

    manifest = json.loads((pack_dir / 'pack.json').read_text())
    names = [e['id'] for e in manifest.get('entries', [])]

    text = agents_md.read_text()
    print(f'  pack:      {pack_dir.name}')
    print(f'  workspace: {ws}')
    print(f'  mode:      {args.mode}{" (dry run)" if args.dry_run else ""}')
    print()

    changed = 0
    for name in names:
        skill_dir = skills_dir / name
        if not skill_dir.exists():
            print(f'  [miss] {name}: no installed skill at {skill_dir}')
            continue
        content = skill_content(skill_dir)
        new_block = block_for(name, content, pack_dir.name)

        existing = find_blocks(text, name)
        if args.mode == 'remove':
            if existing:
                i, j = existing
                text = text[:i] + text[j:]
                text = text.replace('\n\n\n\n', '\n\n')
                print(f'  [rm  ] {name}: block removed')
                changed += 1
            else:
                print(f'  [none] {name}: no block')
            continue

        if existing:
            i, j = existing
            current = text[i:j]
            m = re.search(r'<!-- sha256:([0-9a-f]+) -->', current)
            cur_digest = m.group(1) if m else None
            if cur_digest == digest(content):
                print(f'  [ok  ] {name}: block current')
                continue
            text = text[:i] + new_block + text[j:]
            print(f'  [stale] {name}: block refreshed')
            changed += 1
        else:
            # No block exists for this skill.
            if args.mode == 'check':
                # REPORT IT. An earlier version only printed inside the
                # 'inject' branch, so 'check' mode was SILENT about
                # every missing block -- it printed nothing and looked
                # like "nothing to do" rather than "nothing is
                # installed". A check that cannot fail is not a check.
                print(f'  [MISS] {name}: no injection block')
                continue
            if args.mode == 'inject':
                addition = f'\n\n{MARKER.format(pack=pack_dir.name.upper())}\n\n' \
                           'Generated by scripts/inject_skills.py from the installed skill files.\n' \
                           'Do not hand-edit below this line; regenerate when the pack changes.\n\n' \
                           + new_block
                text = text.rstrip() + addition + '\n'
                print(f'  [new ] {name}: block added')
                changed += 1

    if changed and args.mode != 'check' and not args.dry_run:
        agents_md.write_text(text)
        print(f'\n  wrote {agents_md}')
    else:
        print(f'\n  changed: {changed}' + ('  (dry run -- nothing written)' if args.dry_run else ''))

    return 0


if __name__ == '__main__':
    sys.exit(main())
