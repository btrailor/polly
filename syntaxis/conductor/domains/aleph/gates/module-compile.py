#!/usr/bin/env python3
"""Gate: module-compile

Sister gate to ``c-compile.py`` — same reason for existing (gates get a
15-second timeout, container builds take minutes) — but shaped to what a
Blackfin module build ACTUALLY produces.

A ``build_module`` run emits ``{{module}}.ldr`` (+ ``.dsc``, ``.elf``)
and stop there. It produces NO AVR32 linker map, NO dependency files,
NO SPF file. Applying the BEES-shaped ``c-compile.py`` to it yields a
Cascade of false failures (missing elf/hex/map etc.). This gate is the
module-shaped check.

Checks:

  * the build report at ``{{build_dir}}/meta.json`` exists and describes
    a real container build
  * the container exited 0 and make exited 0
  * no compiler errors
  * at least one required module artifact (``.ldr``) exists and is
    non-empty (defaults: ``{{module}}.ldr``; configurable)
  * the build log's make marker is present
  * git-state freshness (same rule as the BEES gate)
  * build kind (optional sanity check that meta.json kind == "module")

Params:
  build_dir     dir holding meta.json, build.log, artifacts/, tree/
  repo          source tree (default ~/aleph)
  module        module name (e.g. 'dacs') — used to find the .ldr
  kind          expected kind in meta.json (default 'module')
  allow_dirty   permit dirty source tree (default: yes)
"""
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "helpers"))

from gate_common import fail, param, pass_, repo_path  # noqa: E402


def git_state(repo):
    try:
        head = subprocess.check_output(
            ["git", "-C", repo, "rev-parse", "HEAD"],
            stderr=subprocess.DEVNULL).decode().strip()
    except (OSError, subprocess.CalledProcessError):
        return None, None
    try:
        dirty = bool(subprocess.check_output(
            ["git", "-C", repo, "status", "--porcelain"],
            stderr=subprocess.DEVNULL).decode().strip())
    except (OSError, subprocess.CalledProcessError):
        dirty = None
    return head, dirty


def main():
    build_dir = param("build_dir")
    if not build_dir:
        fail("no build_dir param",
             "pass build_dir=<dir with meta.json and build.log>\n"
             "produce it with: helpers/build_module.sh --source-dir <repo> "
             "--out-dir <dir> --module <name>")
    build_dir = os.path.abspath(os.path.expanduser(build_dir))

    meta_path = os.path.join(build_dir, "meta.json")
    log_path = os.path.join(build_dir, "build.log")
    artifacts = os.path.join(build_dir, "artifacts")

    if not os.path.exists(meta_path):
        fail("build report not found", "expected %s" % meta_path)
    if not os.path.exists(log_path):
        fail("build log not found", "expected %s" % log_path)

    with open(meta_path) as f:
        meta = json.load(f)
    with open(log_path, errors="replace") as f:
        log = f.read()

    problems = []

    if meta.get("schema") != "aleph.build-report.v1":
        problems.append("unexpected report schema: %r" % meta.get("schema"))
    if meta.get("docker_exit") != 0:
        problems.append("docker exited %s" % meta.get("docker_exit"))

    make_exit = None
    for line in log.splitlines():
        m = re.match(r"^make_exit=(\d+)\s*$", line)
        if m:
            make_exit = int(m.group(1))
    if make_exit is None:
        problems.append("build log has no make_exit marker "
                        "(the build did not run to completion)")
    elif make_exit != 0:
        problems.append("make exited %d" % make_exit)

    errors = [ln for ln in log.splitlines() if "error:" in ln]
    if errors:
        problems.append("compiler errors: %s" % "; ".join(errors[:5]))

    module = param("module")
    if module:
        expected_ldr = "%s.ldr" % module
    else:
        # fall back: any .ldr under artifacts
        expected_ldr = None
    if not os.path.isdir(artifacts):
        problems.append("artifacts directory missing: %s" % artifacts)
        ldrs = []
    else:
        ldrs = [f for f in os.listdir(artifacts) if f.lower().endswith(".ldr")]
    if expected_ldr:
        if expected_ldr not in (os.listdir(artifacts) if os.path.isdir(artifacts) else []):
            problems.append("missing required artifact: %s" % expected_ldr)
        else:
            p = os.path.join(artifacts, expected_ldr)
            if os.path.getsize(p) == 0:
                problems.append("empty required artifact: %s" % expected_ldr)
    elif not ldrs:
        problems.append("no .ldr artifacts found (module produced nothing)")
    else:
        for l in ldrs:
            if os.path.getsize(os.path.join(artifacts, l)) == 0:
                problems.append("empty .ldr artifact: %s" % l)

    kind = param("kind", "module")
    if kind and meta.get("kind") and meta.get("kind") != kind:
        problems.append("build kind mismatch: report %s, expected %s"
                        % (meta.get("kind"), kind))
    # Do NOT require AVR32 toolchain markers for a module build. The
    # module Makefile only runs bfin-elf-gcc (not avr32), so any avr32
    # requirement would be a false negative here.

    repo = repo_path()
    if os.path.isdir(repo):
        head, dirty = git_state(repo)
        if head and meta.get("git_head") and head != meta.get("git_head"):
            problems.append(
                "build is stale: report was made at %s, tree is now at %s"
                % (meta.get("git_head")[:12], head[:12]))
        allow_dirty = str(param("allow_dirty", "yes")).lower() not in (
            "0", "no", "false")
        if not allow_dirty and dirty:
            problems.append("source tree is dirty")

    if problems:
        fail("the module build did not come out clean", "\n".join(problems))

    ldr_list = ldrs if not expected_ldr else [expected_ldr]
    detail = [
        "make_exit=%s docker_exit=%s" % (make_exit, meta.get("docker_exit")),
        "artifacts: %s" % (", ".join(ldr_list) if ldr_list else "none"),
        "git_head: %s" % (meta.get("git_head") or "unknown")[:12],
    ]
    pass_("the Blackfin module builds cleanly", "\n".join(detail))


if __name__ == "__main__":
    main()
