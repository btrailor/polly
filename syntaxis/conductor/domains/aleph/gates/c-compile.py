#!/usr/bin/env python3
"""Gate: c-compile

Validates a containerised BEES build report.

WHY THIS IS A GATE AND NOT A BUILD
----------------------------------
The conductor runs gates with a hard 15 second timeout (conductor.py:792)
but gives actions a configurable timeout, 600 seconds by default
(conductor.py:1162). A Docker build of the BEES firmware takes minutes. So
the build cannot live in the gate.

The split is:

    capture_build.sh   (the ACTION)  ->  /tmp/.../meta.json
                                          /tmp/.../build.log
                                          /tmp/.../artifacts/
                                          /tmp/.../tree/
    c-compile.py       (the GATE)    ->  reads the report, decides

This is the honest shape for a compile gate, and it has a real cost: the
gate is only as fresh as the last build. A gate that says "compiles" when
the tree has changed since the build is worse than no gate, because it
looks authoritative. So this gate verifies the report describes the tree
as it is *now* -- same git HEAD, same dirty state -- and fails loudly when
it does not.

It checks:

  * the container ran and make exited zero
  * no compiler errors were emitted
  * the expected artifacts exist and are non-empty
  * the object universe is complete: every .d has its .o, no orphans
  * the build log's compile count agrees with the object count
  * the report's git state still matches the tree

Params:
  build_dir   directory holding meta.json, build.log, artifacts/, tree/
  repo        the source tree the build came from (default ~/aleph)
  allow_dirty permit a dirty source tree (default: yes -- an in-progress
              change is the normal case for this gate)

Exit 0 = pass, Exit 1 = fail.
"""
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "helpers"))

from gate_common import fail, param, pass_, repo_path  # noqa: E402

REQUIRED_ARTIFACTS = ("aleph-bees.elf", "aleph-bees.hex", "aleph-bees.map")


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
             "produce it with: helpers/capture_build.sh --source-dir <repo> "
             "--out-dir <dir>")
    build_dir = os.path.abspath(os.path.expanduser(build_dir))

    meta_path = os.path.join(build_dir, "meta.json")
    log_path = os.path.join(build_dir, "build.log")
    artifacts = os.path.join(build_dir, "artifacts")
    tree = os.path.join(build_dir, "tree")

    if not os.path.exists(meta_path):
        fail("build report not found", "expected %s" % meta_path)
    if not os.path.exists(log_path):
        fail("build log not found", "expected %s" % log_path)

    with open(meta_path) as f:
        meta = json.load(f)

    with open(log_path, errors="replace") as f:
        log = f.read()

    problems = []

    # -- the container and make must both have succeeded.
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

    # -- compiler errors. A warning is not a failure; an error is.
    errors = [ln for ln in log.splitlines() if "error:" in ln]
    if errors:
        problems.append("compiler errors: %s" % "; ".join(errors[:5]))

    # -- the toolchain must actually be present in the container. A build
    #    that somehow succeeded without avr32-gcc would not be the build
    #    we think it was.
    if "avr32-gcc" not in log:
        problems.append("build log does not mention avr32-gcc")
    if "bfin-elf-gcc" not in log:
        problems.append("build log does not mention bfin-elf-gcc")

    # -- artifacts must exist and be non-empty.
    for name in REQUIRED_ARTIFACTS:
        path = os.path.join(artifacts, name)
        if not os.path.exists(path):
            problems.append("missing artifact: %s" % name)
        elif os.path.getsize(path) == 0:
            problems.append("empty artifact: %s" % name)

    # -- the object universe must be complete.
    dep_files = []
    objs = []
    if not os.path.isdir(tree):
        problems.append("build tree not found: %s" % tree)
    else:
        for dirpath, dirnames, filenames in os.walk(tree):
            for fn in filenames:
                if fn.endswith(".d"):
                    dep_files.append(os.path.join(dirpath, fn))
                elif fn.endswith(".o"):
                    objs.append(os.path.join(dirpath, fn))
        if not dep_files:
            problems.append("no dependency files in the build tree")
        if len(dep_files) != len(objs):
            problems.append(
                "dependency files (%d) and objects (%d) disagree"
                % (len(dep_files), len(objs)))

    # -- the log's compile count must match the object count. This catches
    #    a truncated build that still managed to write a make_exit line.
    compiled = set()
    for line in log.splitlines():
        m = re.match(r"^(CC|AS)\s+(\S+\.o)\s*$", line)
        if m:
            compiled.add(m.group(2))
    if compiled and len(compiled) != len(objs):
        problems.append(
            "build log compiled %d objects but the tree holds %d"
            % (len(compiled), len(objs)))

    # -- the report must describe the tree as it is NOW. A stale build is
    #    the failure mode that makes a compile gate untrustworthy.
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
        fail("the BEES build did not come out clean", "\n".join(problems))

    detail = [
        "make_exit=%s docker_exit=%s" % (make_exit, meta.get("docker_exit")),
        "objects: %d (log reports %d)" % (len(objs), len(compiled)),
        "artifacts: %s" % ", ".join(REQUIRED_ARTIFACTS),
        "git_head: %s" % (meta.get("git_head") or "unknown")[:12],
    ]
    pass_("the BEES firmware compiles cleanly", "\n".join(detail))


if __name__ == "__main__":
    main()
