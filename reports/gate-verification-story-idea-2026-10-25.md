# Gate Verification — story-idea conductor domain pack

**Date:** 2026-10-25
**Author:** The Ward (main)
**Pack:** `~/.openclaw/workspace/projects/syntaxis/conductor/domains/story-idea/gates/`

## Principle applied

A gate that only ever passes is not a gate. Every gate was exercised with a
**passing input** and a **failing input**, and the exit code checked in both
directions. Exit 0 = pass, exit 1 = fail.

Fixture was built at
`~/.openclaw/workspace/projects/the-loom/stories/gate-fixture-probe/` — inside the
workspace stories fallback, because `loom_config.find_project()` searches the vault
first and the workspace second, and a fixture outside both is correctly rejected.
The fixture was removed after testing.

## Results

| Gate | Pass case | Exit | Fail case | Exit |
|---|---|---|---|---|
| `project_dir_exists` | `GATE_PARAM_SLUG=quarry` → found at `Stories/Underlight/Quarry` | 0 | `GATE_PARAM_SLUG=does-not-exist-xyz` | 1 |
| `brief_exists` | fixture with `idea/brief.md` + required frontmatter + non-empty `## Premise` | 0 | (covered by no-brief case below) | 1 |
| `world_bible_skeleton` | fixture with `world-bible.md` + all 11 domain subdirs + `project.json` | 0 | (covered by missing-subdir case below) | 1 |
| `world_domain_populated` | `magic` domain, 269-word file with valid frontmatter | 0 | `geography` — no `.md` files | 1 |
| `world_bible_index_current` | index mtime ≥ newest domain file mtime | 0 | index backdated to 2020-01-01 | 1 |

### Observed failure output

```
FAIL: project 'does-not-exist-xyz' not found via loom_config.find_project()
FAIL: no .md files in .../world-bible/geography
FAIL: world-bible.md is stale (index mtime=1577854800, newest domain mtime=1792980141)
```

## Notable finding — a gate caught my own bad fixture

The first `world_domain_populated` run **failed on a case I expected to pass**. The
gate was right and my fixture was wrong: the body was 104 words against a 200-word
threshold. After padding to 270 words the same gate passed.

This is exactly the behavior the threshold exists to enforce — a 104-word stub must
not be counted as a populated world bible domain. A weaker gate (existence-only) would
have passed the stub and let the conductor believe a domain was built when it was
not.

```
FAIL: no file in .../world-bible/magic has ≥200 words and valid frontmatter
PASS: arcane-lore.md has 269 words in magic
```

## Path resolution

Gates resolve through `loom_config.find_project()` rather than string-concatenated
vault paths (PITFALLS §9), so they work for the nested `Stories/Underlight/Quarry/`
layout and for the workspace fallback. Verified against both: `quarry` (vault, nested)
and `gate-fixture-probe` (workspace fallback).

## State map size

`state-gen.sh` output: **511 bytes** standalone; the conductor reported a
**1388-char** state map in dry-run (includes wrapper fields). Both are well under the
~4KB limit where context crowding degrades action selection (PITFALLS §6).

## Conductor load

```
$ conductor.py --list-domains
  loom          (7 actions)
  norns         (3 actions)
  story-idea    (7 actions)
```

Dry-run loaded cleanly with no missing-gate errors — the domain loader validates that
every referenced gate script exists on disk (PITFALLS §2). System prompt 6495 chars,
comparable to the existing `loom` pack's ~5.8–6.1K, so a 7B–32B local model sees a
comparable menu size.
