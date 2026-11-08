#!/usr/bin/env python3
"""Gate: obj-diff

Compares a candidate object manifest against the recorded baseline.

This is the cheapest gate in the domain and the most useful one. It needs
no Docker, no toolchain and no hardware -- just two manifests of object
hashes. It answers the question a reviewer actually asks after a change:
*did this change what I think it changed, and nothing else?*

The object universe is derived from the compiler's own dependency files,
not from a glob over `.o`, so a dirty host tree cannot smuggle in stale
objects.

Two properties make the comparison meaningful:

  1. FIXED BUILD PATH. Object files embed the source paths they were
     compiled from, so the baseline and the candidate must be built at the
     same path inside the container. `capture_build.sh` always builds at
     /tmp/aleph for exactly this reason.

  2. EXPLICIT EXPECTATIONS. A changed object is not automatically a
     failure -- adding an operator is *supposed* to change op.o and the
     new operator's object. The failure is a change nobody asked for.
     So the gate fails when an object changed that was not listed in
     `expect_changed`; with no expectation supplied, it fails on any
     change at all.

Params:
  manifest        path to the candidate object manifest (JSON)
  expect_changed  optional comma-separated list of source paths that are
                  allowed to change. Sources, not objects: the gate maps
                  changed objects back to the source that produced them.

Exit 0 = pass, Exit 1 = fail.
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "helpers"))

from gate_common import (DOMAIN_DIR, fail, load_baseline, param,  # noqa: E402
                          pass_)

BASELINE_OBJECTS = DOMAIN_DIR / "baseline" / "aleph-objects.json"


def load_json(path, label):
    if not path or not os.path.exists(path):
        fail("%s not found" % label, "path=%s" % path)
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        fail("%s is not readable JSON" % label, "%s: %s" % (path, e))


def main():
    manifest_path = param("manifest")
    if not manifest_path:
        fail("no manifest param",
             "pass manifest=<path to object manifest JSON>")
    candidate = load_json(manifest_path, "candidate manifest")

    baseline_path = param("object_baseline", None) or str(BASELINE_OBJECTS)
    baseline = load_json(baseline_path, "baseline object manifest")

    base_objs = {o["object"]: o for o in baseline.get("objects", [])}
    cand_objs = {o["object"]: o for o in candidate.get("objects", [])}

    # -- the manifest itself must be complete. A manifest with missing
    #    objects or orphan deps describes a build that did not happen
    #    cleanly, and comparing it would be meaningless.
    if candidate.get("missing_objects"):
        fail("candidate manifest reports missing objects",
             "\n".join(candidate["missing_objects"][:20]))
    if candidate.get("orphan_deps"):
        fail("candidate manifest reports orphan dependencies",
             "\n".join(candidate["orphan_deps"][:20]))

    added = sorted(set(cand_objs) - set(base_objs))
    removed = sorted(set(base_objs) - set(cand_objs))
    changed = sorted(o for o in set(base_objs) & set(cand_objs)
                     if base_objs[o]["sha256"] != cand_objs[o]["sha256"])

    changed_sources = sorted({
        cand_objs[o].get("source") or base_objs[o].get("source") or o
        for o in changed})

    # -- what is allowed to change
    raw_expect = param("expect_changed", "")
    expected = {s.strip() for s in raw_expect.split(",") if s.strip()}

    unexpected = []
    if expected:
        for src in changed_sources:
            if src not in expected:
                # A source may be named relative to the repo root while
                # the manifest records a different prefix; compare on the
                # tail as well so both spellings are accepted.
                tail = os.path.basename(src)
                if not any(os.path.basename(e) == tail for e in expected):
                    unexpected.append(src)
    else:
        unexpected = list(changed_sources)

    problems = []
    if unexpected:
        problems.append("objects changed that were not expected: %s"
                        % ", ".join(unexpected))
    if removed:
        problems.append("objects present in the baseline are gone: %s"
                        % ", ".join(removed))
    if added:
        problems.append("new objects appeared: %s" % ", ".join(added))

    if problems:
        fail("object diff does not match the expectation", "\n".join(problems))

    detail = [
        "objects: %d baseline / %d candidate"
        % (len(base_objs), len(cand_objs)),
        "changed: %d  added: %d  removed: %d"
        % (len(changed), len(added), len(removed)),
    ]
    if changed_sources:
        detail.append("changed sources: %s" % ", ".join(changed_sources))
    if expected:
        detail.append("expected to change: %s" % ", ".join(sorted(expected)))
    pass_("object diff matches the expectation", "\n".join(detail))


if __name__ == "__main__":
    main()
