"""Resolve a pack name to its directory, consistently.

THE BUG THIS FIXES (measured 2026-11-03):

The lexicographer-review flow ran all five steps and FOUR OF THEM FAILED,
while the flow itself reported "steps executed: 5" and the infer step
wrote a perfectly well-formed review note saying the A/B had not run.

The cause was three scripts resolving `--pack` three different ways:

  review_select_pack.py    SYN / args.pack          -> syntaxis/creative-prose
  build_rules_sidecar.py  SYN / args.pack          -> syntaxis/creative-prose
  run-ab-validation.js     path.resolve(cwd, pack)  -> packs/creative-prose

The packs live in `packs/`. So a bare name resolved to a directory that
does not exist, and every step failed with a path error that had nothing
to do with the pack being unreviewable.

The failure was quiet in the worst way: the flow's `on_fail` policy is
`warn`, so a step that fails does not stop the flow, and the review note
step then summarized the failures as if they were a verdict. A run that
measured nothing produced a readable review note saying the measurement
could not be completed. Nobody had to look at the stderr to know --
except that the stderr was the only place the real cause appeared.

So: ONE resolver, used by every script, that accepts either a bare pack
name or a path, and finds the pack wherever it actually lives.

Usage:
    from pack_resolver import resolve_pack
    pack_dir = resolve_pack(args.pack)
"""

from pathlib import Path

SYN = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis')

# The directory packs actually live in, relative to the Syntaxis root.
PACKS_DIR = SYN / 'packs'


def resolve_pack(pack: str) -> Path:
    """Resolve a pack name or path to its directory.

    Accepts, in order of preference:
      - an absolute path                       -> used as-is
      - a path relative to the Syntaxis root   -> used as-is
      - a bare pack name                       -> packs/<name>

    The bare-name case is the one that was broken, and it is the one a
    flow spec passes (`${params.pack}`), so it is the one that matters.
    """
    p = Path(pack)

    if p.is_absolute():
        return p.resolve()

    # Relative to the Syntaxis root: syntaxis/packs/creative-prose
    from_root = (SYN / p).resolve()
    if from_root.is_dir():
        return from_root

    # A bare pack name: packs/<name>
    from_packs = (PACKS_DIR / p.name).resolve()
    if from_packs.is_dir():
        return from_packs

    # Nothing matched. Return the most likely intended path so the
    # error message names the place it looked.
    if len(p.parts) == 1:
        return from_packs
    return from_root
