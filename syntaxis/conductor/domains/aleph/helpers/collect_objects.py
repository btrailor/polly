#!/usr/bin/env python3
"""Collect the object universe of a compiled Aleph tree into a manifest.

The object universe is derived from the compiler-generated dependency files
(``.d``), NOT from a glob over ``.o``. That distinction matters: a glob picks
up stale objects left behind by an earlier build, so a dirty host tree
reports objects that the current source cannot account for. The dependency
files are the build's own statement of what it compiled.

One ``.d`` file exists per compiled translation unit, and each names its
object target and its source. This script pairs them and hashes the object,
producing a manifest that is stable across build directories: paths are
normalised to repo-root-relative form before hashing, so the same source
tree yields the same manifest no matter where it was built.

Usage:
    collect_objects.py --build-root DIR --out FILE [--make-cwd DIR]
"""
import argparse
import hashlib
import json
import os
import sys

SCHEMA = "aleph.object-manifest.v1"


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_dep_file(path):
    """Return (target, first_prerequisite) or None.

    The first rule in a ``.d`` file is the real target; ``-MP`` adds empty
    phony rules for each header afterwards, and those must be ignored.
    """
    target = None
    deps = []
    with open(path, "r", errors="replace") as f:
        text = f.read()
    # Join continuation lines.
    text = text.replace("\\\n", " ")
    for line in text.splitlines():
        if ":" not in line:
            continue
        head, _, rest = line.partition(":")
        head = head.strip()
        if not head or head.startswith("|"):
            continue
        parts = rest.split()
        if target is None:
            target = head
            deps = parts
        else:
            # Subsequent phony rules: keep scanning for more prerequisites
            # of the real target only if the first rule had none.
            if not deps:
                deps = parts
    if not target:
        return None
    source = deps[0] if deps else None
    return target, source


def rel_to_root(abs_path, build_root):
    try:
        rel = os.path.relpath(abs_path, build_root)
    except ValueError:
        return None
    if rel.startswith(".."):
        return None
    return rel


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--build-root", required=True,
                    help="Root of the built source tree (repo root)")
    ap.add_argument("--make-cwd", default=None,
                    help="Directory make ran in; dependency paths are "
                         "relative to it. Defaults to <build-root>/apps/bees")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    build_root = os.path.abspath(args.build_root)
    # The make runs in apps/bees. Dependency-file paths are relative to the
    # directory make ran in, so the default MUST be apps/bees -- resolving
    # them against libavr32/asf (the VPATH directory) yields 0/178 and a
    # manifest that looks empty rather than wrong.
    make_cwd = os.path.abspath(
        args.make_cwd or os.path.join(build_root, "apps", "bees"))

    dep_files = []
    for dirpath, dirnames, filenames in os.walk(build_root):
        # Skip the git database; it holds no build products.
        if ".git" in dirnames:
            dirnames.remove(".git")
        for fn in filenames:
            if fn.endswith(".d"):
                dep_files.append(os.path.join(dirpath, fn))
    dep_files.sort()

    objects = []
    missing_objects = []
    orphan_deps = []
    seen = {}

    for dep in dep_files:
        parsed = parse_dep_file(dep)
        if not parsed:
            continue
        target, source = parsed
        obj_abs = os.path.normpath(os.path.join(make_cwd, target))
        if not os.path.exists(obj_abs):
            missing_objects.append(os.path.relpath(obj_abs, build_root))
            continue
        src_rel = None
        if source:
            src_abs = os.path.normpath(os.path.join(make_cwd, source))
            src_rel = rel_to_root(src_abs, build_root)
            if src_rel is None:
                orphan_deps.append(os.path.relpath(dep, build_root))
        obj_rel = rel_to_root(obj_abs, build_root)
        if obj_rel is None:
            orphan_deps.append(os.path.relpath(dep, build_root))
            continue
        if obj_rel in seen:
            continue
        seen[obj_rel] = True
        objects.append({
            "object": obj_rel,
            "source": src_rel,
            "sha256": sha256_file(obj_abs),
            "size": os.path.getsize(obj_abs),
        })

    objects.sort(key=lambda o: o["object"])
    manifest = {
        "schema": SCHEMA,
        "source": "dep-files",
        "build_root": build_root,
        "make_cwd": make_cwd,
        "dep_file_count": len(dep_files),
        "object_count": len(objects),
        "missing_objects": sorted(missing_objects),
        "orphan_deps": sorted(orphan_deps),
        "objects": objects,
    }

    out = os.path.abspath(args.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        json.dump(manifest, f, indent=2, sort_keys=True)
        f.write("\n")

    print("dep_files=%d objects=%d missing=%d orphans=%d -> %s"
          % (len(dep_files), len(objects), len(missing_objects),
             len(orphan_deps), out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
