#!/usr/bin/env python3
"""D11 regression test — the conductor's state map must always be valid JSON.

Defect (confirmed 2026-10-29): StateMap.compact() truncated the RENDERED text
at a raw character offset and appended "... (truncated)". That produced
INVALID JSON past a measured threshold of 18 scenes. The model silently
received malformed input and could not be trusted to notice.

A live 15-scene project (quarry) had three scenes of headroom.

Two separate bugs are covered:

  1. Byte-truncation -> invalid JSON past the threshold.
  2. The list cap dropped items past 20 with NO indication, so the model
     could believe a truncated list was complete.

The fix is structure-aware: lists are trimmed with an explicit omission
marker, and if even that does not fit the budget, the output is a summary
that is still valid JSON and still states what was left out.

Run:  python3 test_d11_state_map.py
Exits 0 on success, 1 on failure.
"""
import json
import sys
from pathlib import Path

CONDUCTOR_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(CONDUCTOR_DIR))

from conductor import StateMap  # noqa: E402

FAILURES = []
BUDGET = 4000


def check(name: str, condition: bool, detail: str = "") -> None:
    status = "PASS" if condition else "FAIL"
    print(f"  [{status}] {name}" + (f" — {detail}" if detail and not condition else ""))
    if not condition:
        FAILURES.append(name)


def scene(i: int) -> dict:
    return {
        "file": f"{i:02d}-scene-{i}.md",
        "scene": str(i),
        "title": f"Scene {i}",
        "status": "draft",
        "pov": "Sestet",
        "words": "1500",
    }


def build(n: int) -> dict:
    """A loom-shaped state map with n scenes."""
    return {
        "domain": "loom",
        "timestamp": "2026-10-29T00:00:00Z",
        "services": {
            "loom_api": "running",
            "muse_glimmer": "running",
            "ollama": "running",
        },
        "project_count": 1,
        "projects": [
            {
                "slug": "quarry",
                "path": "/vault/quarry",
                "scenes": [scene(i) for i in range(1, n + 1)],
                "scene_count": n,
                "drafted": n,
                "final": 0,
                "character_count": 12,
                "characters": ["a", "b", "c"],
                "outline_scenes": n,
                "pending_scenes": ["1", "2", "3", "4", "5"],
                "has_world_bible": True,
                "world_bible_entries": 42,
            }
        ],
    }


def compact(n: int, max_chars: int = BUDGET) -> str:
    sm = StateMap.__new__(StateMap)
    sm.data = build(n)
    return sm.compact(max_chars=max_chars)


def test_valid_json_at_every_scale() -> None:
    print("\n[1] output is valid JSON at every scene count")
    for n in (5, 15, 17, 18, 19, 20, 25, 40, 100, 500):
        text = compact(n)
        try:
            json.loads(text)
            ok = True
            detail = ""
        except Exception as e:
            ok = False
            detail = f"n={n}: {e}"
        check(f"{n:>4} scenes -> valid JSON", ok, detail)


def test_within_budget() -> None:
    print("\n[2] output always fits the context budget")
    for n in (15, 18, 25, 100, 500):
        text = compact(n)
        check(f"{n:>4} scenes -> <= {BUDGET} chars (got {len(text)})",
              len(text) <= BUDGET)


def test_threshold_crossing_is_survivable() -> None:
    print("\n[3] the old 18-scene break point is survivable")
    for n in (17, 18, 19):
        text = compact(n)
        try:
            json.loads(text)
            ok = True
            detail = ""
        except Exception as e:
            ok = False
            detail = str(e)
        check(f"{n:>4} scenes parses", ok, detail)


def test_omission_is_visible() -> None:
    print("\n[4] omissions are VISIBLE, not silent")
    text = compact(40)
    parsed = json.loads(text)
    proj = parsed["projects"][0]
    present = len(proj.get("scenes", []))
    marker = proj.get("scenes_omitted")
    inline_marker = any(
        isinstance(s, str) and "items omitted" in s for s in proj.get("scenes", [])
    )
    check("an omission marker is present somewhere",
          marker is not None or inline_marker,
          f"scenes_omitted={marker} inline={inline_marker}")
    check("the marker states how many were dropped",
          (marker is not None and marker > 0) or inline_marker,
          f"scenes_omitted={marker}")


def test_no_silent_scene_loss() -> None:
    print("\n[5] the model is never misled about list completeness")
    # 40 scenes in. Either all 40 are present, or the output must say how
    # many were omitted. Silence is the failure.
    text = compact(40)
    parsed = json.loads(text)
    proj = parsed["projects"][0]
    present = len(proj.get("scenes", []))
    marker = proj.get("scenes_omitted")
    inline = sum(1 for s in proj.get("scenes", []) if isinstance(s, str) and "omitted" in s)
    accounted = present + (marker or 0)
    if inline:
        accounted += inline
    check("every scene is either present or accounted for",
          accounted >= 40 or present >= 40,
          f"present={present} marker={marker} inline={inline} total={accounted}")


def test_small_map_unchanged() -> None:
    print("\n[6] a small state map is passed through intact")
    text = compact(3)
    parsed = json.loads(text)
    proj = parsed["projects"][0]
    check("all 3 scenes present", len(proj.get("scenes", [])) == 3,
          f"got {len(proj.get('scenes', []))}")
    check("no omission marker on a small map", "scenes_omitted" not in proj)


def test_real_state_map_still_valid() -> None:
    print("\n[7] the LIVE loom state map compacts to valid JSON")
    from conductor import Domain
    dom = Domain(CONDUCTOR_DIR / "domains" / "loom").load()
    sm = StateMap(dom, CONDUCTOR_DIR).generate()
    text = sm.compact()
    try:
        json.loads(text)
        ok = True
        detail = ""
    except Exception as e:
        ok = False
        detail = str(e)
    check("live state map -> valid JSON", ok, detail)
    check("live state map within budget", len(text) <= BUDGET, f"len={len(text)}")
    print(f"       (live length {len(text)} chars)")


def main() -> int:
    print("D11 regression test — state map compaction")
    print("=" * 62)

    test_valid_json_at_every_scale()
    test_within_budget()
    test_threshold_crossing_is_survivable()
    test_omission_is_visible()
    test_no_silent_scene_loss()
    test_small_map_unchanged()
    test_real_state_map_still_valid()

    print("\n" + "=" * 62)
    if FAILURES:
        print(f"FAILED: {len(FAILURES)} check(s): {FAILURES}")
        return 1
    print("ALL CHECKS PASSED — D11 is closed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
