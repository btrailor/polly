#!/usr/bin/env python3
"""Regression tests for the S5 increment of the aleph conductor domain.

S5 added three things, and each of them can fail SILENTLY -- which is
why each needs a check that fires on the broken shape:

  1. template resolution in gate_common.param()
  2. the module-compile gate
  3. the add_operator helper

The tests below cover the failure modes that matter:

  * a template that resolves to a path that does not exist
  * a template that resolves to a path that DOES exist, through the
    conductor's real delivery (env var + context file), because the
    conductor delivers BOTH and the env var carries the RAW template
  * the module gate accepting a BEES build report, or a report for the
    wrong module, or a stale report
  * add_operator writing a config.mk whose line continuation is broken
    (a `\\` doubling silently drops sources from the build)
  * add_operator leaving the operator system inconsistent, which the
    existing symbol-registered gate must catch

These tests operate on COPIES. They never touch ~/aleph.

Run:  python3 test_s5_integration.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
HELPERS = os.path.join(HERE, "helpers")
GATES = os.path.join(HERE, "gates")
sys.path.insert(0, HELPERS)

import aleph_source  # noqa: E402
from gate_common import param  # noqa: E402

CANONICAL_REPO = os.path.expanduser("~/aleph")

_failures = []


def check(label, condition, detail=""):
    if condition:
        print("  [PASS] %s" % label)
    else:
        print("  [FAIL] %s" % label)
        if detail:
            for line in str(detail).splitlines():
                print("         %s" % line)
        _failures.append(label)


def run(cmd, env=None, cwd=None, binary=False):
    e = os.environ.copy()
    if env:
        e.update(env)
    if binary:
        return subprocess.run(cmd, capture_output=True, env=e, cwd=cwd)
    return subprocess.run(cmd, capture_output=True, text=True, env=e, cwd=cwd)


# ---------------------------------------------------------------- copies


def make_tree_copy(dest):
    """A copy of the canonical tree, enough to parse and edit.

    `git archive` gives the tracked files; the libavr32 submodule is
    copied separately because it is not in the archive. The copy carries
    no .git, so git-state checks in the gates are skipped for it.
    """
    if os.path.exists(dest):
        shutil.rmtree(dest)
    os.makedirs(dest)
    # The archive is BINARY: the tree carries files that are not valid
    # UTF-8 (fonts, images, compressed blobs), and decoding them as text
    # raises before the copy is made.
    ar = run(["git", "-C", CANONICAL_REPO, "archive", "HEAD"], binary=True)
    if ar.returncode != 0:
        raise RuntimeError("git archive failed: %s" % ar.stderr)
    p = subprocess.run(["tar", "-x", "-C", dest], input=ar.stdout,
                       capture_output=True)
    if p.returncode != 0:
        raise RuntimeError("tar failed: %s" % p.stderr)
    sub = os.path.join(CANONICAL_REPO, "libavr32")
    if os.path.isdir(sub):
        shutil.copytree(sub, os.path.join(dest, "libavr32"),
                        dirs_exist_ok=True)
    return dest


# ------------------------------------------------------- 1. templates


def test_template_resolution(tmp):
    print("[1] gate_common.param() resolves {{...}} templates")
    ctx = os.path.join(tmp, "ctx.json")
    with open(ctx, "w") as f:
        json.dump({"params": {
            "build_dir": "/tmp/aleph-s5-baseline",
            "map": "{{build_dir}}/artifacts/aleph-bees.map",
            "manifest": "{{build_dir}}/objects.json",
            "plain": "/tmp/plain",
        }}, f)

    env = {"CONDUCTOR_GATE_CONTEXT_FILE": ctx}
    r = run([sys.executable, "-c",
             "import sys; sys.path.insert(0, %r);"
             "from gate_common import param;"
             "print(param('map'));"
             "print(param('manifest'));"
             "print(param('plain'))" % HELPERS], env=env)
    lines = r.stdout.strip().splitlines()
    check("a template resolves against the params block",
          lines[:1] == ["/tmp/aleph-s5-baseline/artifacts/aleph-bees.map"],
          r.stdout + r.stderr)
    check("a template with a path suffix resolves",
          lines[1:2] == ["/tmp/aleph-s5-baseline/objects.json"],
          r.stdout + r.stderr)
    check("a plain value is returned unchanged",
          lines[2:3] == ["/tmp/plain"], r.stdout + r.stderr)

    # The conductor delivers the params BOTH as env vars and in the
    # context file, and the env var carries the RAW template. The gate
    # must resolve it there too, or the template reaches the gate as a
    # literal and the gate looks for a file at a path that does not exist.
    env2 = dict(env)
    env2["GATE_PARAM_MAP"] = "{{build_dir}}/artifacts/aleph-bees.map"
    r = run([sys.executable, "-c",
             "import sys; sys.path.insert(0, %r);"
             "from gate_common import param;"
             "print(param('map'))" % HELPERS], env=env2)
    check("a RAW template in an env var still resolves",
          r.stdout.strip() == "/tmp/aleph-s5-baseline/artifacts/aleph-bees.map",
          r.stdout + r.stderr)

    # An unresolvable template must NOT silently become empty: a gate
    # that reads "" reports a missing file rather than a wiring defect.
    env3 = dict(env)
    env3["GATE_PARAM_MAP"] = "{{no_such_param}}/x.map"
    r = run([sys.executable, "-c",
             "import sys; sys.path.insert(0, %r);"
             "from gate_common import param;"
             "print(repr(param('map')))" % HELPERS], env=env3)
    check("an unresolvable template is returned as-is, not blanked",
          r.stdout.strip() != "''", r.stdout + r.stderr)


def test_gates_receive_resolved_params(tmp):
    print("[2] the gates read the RESOLVED path")
    build_dir = "/tmp/aleph-s5-baseline"
    map_path = os.path.join(build_dir, "artifacts", "aleph-bees.map")
    if not os.path.exists(map_path):
        print("  [SKIP] no captured BEES build at %s" % build_dir)
        return
    ctx = os.path.join(tmp, "ctx2.json")
    with open(ctx, "w") as f:
        json.dump({"params": {
            "repo": CANONICAL_REPO,
            "build_dir": build_dir,
            "map": "{{build_dir}}/artifacts/aleph-bees.map",
            "manifest": "{{build_dir}}/objects.json",
        }}, f)
    env = {
        "CONDUCTOR_GATE_CONTEXT_FILE": ctx,
        "GATE_PARAM_REPO": CANONICAL_REPO,
        "GATE_PARAM_MAP": "{{build_dir}}/artifacts/aleph-bees.map",
        "GATE_PARAM_MANIFEST": "{{build_dir}}/objects.json",
    }
    r = run([sys.executable, os.path.join(GATES, "c-link.py")], env=env)
    check("c-link passes when given a RESOLVED map",
          r.returncode == 0, r.stdout + r.stderr)
    check("c-link's output names the resolved map's figures",
          "flash:" in r.stdout, r.stdout + r.stderr)


# --------------------------------------------------- 2. module-compile


def test_module_compile(tmp):
    print("[3] the module-compile gate")
    build_dir = None
    for cand in ("/tmp/aleph-build/module-dacs", "/tmp/aleph-build/module"):
        if os.path.exists(os.path.join(cand, "meta.json")):
            build_dir = cand
            break
    if build_dir is None:
        print("  [SKIP] no captured module build available")
        return
    with open(os.path.join(build_dir, "meta.json")) as f:
        meta = json.load(f)
    module = meta.get("module") or "dacs"

    env = {
        "GATE_PARAM_BUILD_DIR": build_dir,
        "GATE_PARAM_REPO": CANONICAL_REPO,
        "GATE_PARAM_MODULE": module,
        "GATE_PARAM_KIND": "module",
    }
    r = run([sys.executable, os.path.join(GATES, "module-compile.py")], env=env)
    check("module-compile passes on a real module build",
          r.returncode == 0, r.stdout + r.stderr)
    check("module-compile does NOT require the BEES toolchain marker",
          "avr32-gcc" not in r.stderr, r.stdout + r.stderr)

    # A module build produces no AVR32 linker map, so the BEES-shaped
    # c-link gate has nothing to read. The module gate must not pretend
    # otherwise.
    r = run([sys.executable, os.path.join(GATES, "c-compile.py")], env=env)
    check("the BEES c-compile still REJECTS a module build",
          r.returncode != 0, r.stdout + r.stderr)

    # The wrong module must fail.
    env_bad = dict(env)
    env_bad["GATE_PARAM_MODULE"] = "nosuchmodule"
    r = run([sys.executable, os.path.join(GATES, "module-compile.py")],
            env=env_bad)
    check("module-compile rejects a report for a different module",
          r.returncode != 0, r.stdout + r.stderr)

    # A BEES report must not pass as a module report.
    bees_dir = "/tmp/aleph-s5-baseline"
    if os.path.exists(os.path.join(bees_dir, "meta.json")):
        env_bees = dict(env)
        env_bees["GATE_PARAM_BUILD_DIR"] = bees_dir
        r = run([sys.executable, os.path.join(GATES, "module-compile.py")],
                env=env_bees)
        check("module-compile rejects a BEES build report",
              r.returncode != 0, r.stdout + r.stderr)


def test_module_compile_stale(tmp):
    print("[4] module-compile refuses a STALE report")
    build_dir = None
    for cand in ("/tmp/aleph-build/module-dacs", "/tmp/aleph-build/module"):
        if os.path.exists(os.path.join(cand, "meta.json")):
            build_dir = cand
            break
    if build_dir is None:
        print("  [SKIP] no captured module build available")
        return
    # A tree at a DIFFERENT git HEAD: the report describes a tree that
    # no longer exists, which is exactly the failure the gate exists for.
    other = os.path.join(tmp, "other-tree")
    make_tree_copy(other)
    run(["git", "init", "-q", other])
    run(["git", "-C", other, "add", "-A"])
    run(["git", "-C", other, "-c", "user.email=s5@test",
         "-c", "user.name=s5", "commit", "-qm", "s5 copy"])
    head = run(["git", "-C", other, "rev-parse", "HEAD"]).stdout.strip()
    with open(os.path.join(build_dir, "meta.json")) as f:
        meta = json.load(f)
    if not head or meta.get("git_head") == head:
        print("  [SKIP] could not produce a differing HEAD")
        return
    env = {
        "GATE_PARAM_BUILD_DIR": build_dir,
        "GATE_PARAM_REPO": other,
        "GATE_PARAM_MODULE": meta.get("module") or "dacs",
    }
    r = run([sys.executable, os.path.join(GATES, "module-compile.py")], env=env)
    check("a report from another HEAD is refused",
          r.returncode != 0, r.stdout + r.stderr)
    check("the refusal names the staleness",
          "stale" in (r.stdout + r.stderr).lower(), r.stdout + r.stderr)


# ----------------------------------------------------- 3. add_operator


def test_add_operator_dry_run(tmp):
    print("[5] add_operator --dry-run changes nothing")
    tree = os.path.join(tmp, "tree-dry")
    make_tree_copy(tree)
    before = _tree_fingerprint(tree)
    r = run([sys.executable, os.path.join(HELPERS, "add_operator.py"),
             "--repo", tree, "--enum", "eOpZzz", "--name", "ZZZ",
             "--source", "op_zzz", "--dry-run", "true"])
    check("the dry run exits zero", r.returncode == 0, r.stdout + r.stderr)
    try:
        payload = json.loads(r.stdout)
    except json.JSONDecodeError:
        payload = {}
        check("the dry run emits JSON", False, r.stdout + r.stderr)
    else:
        check("the dry run emits JSON", True)
    check("the dry run reports dry_run=true", payload.get("dry_run") is True,
          r.stdout)
    check("the dry run changes NOTHING on disk",
          _tree_fingerprint(tree) == before)


def test_add_operator_writes_a_consistent_tree(tmp):
    print("[6] add_operator leaves the operator system consistent")
    tree = os.path.join(tmp, "tree-write")
    make_tree_copy(tree)
    r = run([sys.executable, os.path.join(HELPERS, "add_operator.py"),
             "--repo", tree, "--enum", "eOpZzz", "--name", "ZZZ",
             "--source", "op_zzz"])
    check("add_operator exits zero", r.returncode == 0, r.stdout + r.stderr)
    try:
        payload = json.loads(r.stdout)
    except json.JSONDecodeError:
        payload = {}
        check("add_operator emits JSON", False, r.stdout + r.stderr)
    else:
        check("add_operator emits JSON", True)

    model = aleph_source.parse_operator_model(tree)
    check("the enum grew by exactly one",
          model["enum_count"] == 67, model["enum_count"])
    check("the registry grew by exactly one",
          model["registry_count"] == 67, model["registry_count"])
    check("the enum and the registry stay the same length",
          model["enum_count"] == model["registry_count"])
    check("NUM_USER_OP_TYPES grew by exactly one",
          model["num_user_op_types"] == 63, model["num_user_op_types"])
    check("the new enum id is present", "eOpZzz" in model["enum_ids"])
    check("the new registry entry resolves to the new enum id",
          model["registry"][-1]["enum_id"] == "eOpZzz",
          model["registry"][-1])
    check("the new registry entry is at the right position",
          model["registry"][-1]["enum_id_positional"] == "eOpZzz",
          model["registry"][-1])
    check("no registry entry is unresolved",
          not model["registry_enum_id_unresolved"],
          model["registry_enum_id_unresolved"])
    check("no positional mismatch was introduced",
          not model["registry_enum_id_position_mismatches"],
          model["registry_enum_id_position_mismatches"])
    check("the new source is compiled", "op_zzz" in model["config_mk_sources"])
    check("the new header is included", "op_zzz" in model["op_derived_includes"])
    check("the new source is on disk", "op_zzz" in model["on_disk_sources"])
    check("nothing new is compiled-but-not-included",
          not model["compiled_not_included"], model["compiled_not_included"])

    # THE makefile-continuation DEFECT: a doubled backslash ends the
    # CSRCS block early, so make stops reading sources and the build
    # silently drops files. The symptom is an unresolved "\\" in the
    # parsed source set.
    resolved, unresolved = aleph_source.parse_compiled_sources(tree)
    check("the makefile continuation is intact (no unresolved '\\\\')",
          not unresolved, unresolved)
    check("the compiled source set grew by exactly one",
          len(resolved) == 179, len(resolved))

    # The EXISTING gate must catch the tree, and must name the cause.
    r = run([sys.executable, os.path.join(GATES, "symbol-registered.py")],
            env={"GATE_PARAM_REPO": tree})
    check("the symbol gate fails on the modified tree",
          r.returncode != 0, r.stdout + r.stderr)
    check("the symbol gate names the enum growth",
          "enum has 67 members" in (r.stdout + r.stderr), r.stdout + r.stderr)


def test_add_operator_refuses_a_duplicate(tmp):
    print("[7] add_operator refuses a duplicate")
    tree = os.path.join(tmp, "tree-dup")
    make_tree_copy(tree)
    r = run([sys.executable, os.path.join(HELPERS, "add_operator.py"),
             "--repo", tree, "--enum", "eOpAdd", "--name", "ADD",
             "--source", "op_add"])
    check("an enum id already in the tree is refused", r.returncode != 0,
          r.stdout + r.stderr)
    check("the refusal says why", "already" in (r.stdout + r.stderr).lower(),
          r.stdout + r.stderr)

    r = run([sys.executable, os.path.join(HELPERS, "add_operator.py"),
             "--repo", "/tmp/definitely-not-an-aleph-tree",
             "--enum", "eOpQ", "--name", "Q", "--source", "op_q"])
    check("a non-Aleph directory is refused", r.returncode != 0,
          r.stdout + r.stderr)


def test_add_operator_normalises_the_component(tmp):
    print("[8] add_operator normalises the component name")
    tree = os.path.join(tmp, "tree-norm")
    make_tree_copy(tree)
    r = run([sys.executable, os.path.join(HELPERS, "add_operator.py"),
             "--repo", tree, "--enum", "eOpNorm", "--name", "NRM",
             "--source", "op_norm"])
    check("add_operator exits zero", r.returncode == 0, r.stdout + r.stderr)
    check("the file is op_norm.c, not op_op_norm.c",
          os.path.exists(os.path.join(tree, "apps/bees/src/ops/op_norm.c")),
          sorted(os.listdir(os.path.join(tree, "apps/bees/src/ops"))))
    check("the include is ops/op_norm.h",
          os.path.exists(os.path.join(tree, "apps/bees/src/ops/op_norm.h")))


def test_readme_matches_the_manifest(tmp):
    print("[9] the README's action/gate table matches the manifest")
    import re

    with open(os.path.join(HERE, "manifest.json")) as f:
        manifest = json.load(f)
    with open(os.path.join(HERE, "README.md")) as f:
        readme = f.read()

    def split_items(cell):
        """Split a table cell on the commas that are OUTSIDE backticks."""
        if cell.strip() == "\u2014":
            return []
        items, buf, in_tick = [], "", False
        for ch in cell:
            if ch == "`":
                in_tick = not in_tick
                buf += ch
            elif ch == "," and not in_tick:
                items.append(buf.strip().strip("`").strip())
                buf = ""
            else:
                buf += ch
        if buf.strip():
            items.append(buf.strip().strip("`").strip())
        return [i for i in items if i]

    m = re.search(r"### 5\.1 Current mappings\n\n(\|.*?)\n\n", readme, re.DOTALL)
    if not m:
        check("the README has a current-mappings table", False)
        return
    rows = [r for r in m.group(1).splitlines() if r.startswith("| `")]
    table = {}
    for r in rows:
        cells = [c.strip() for c in r.strip("|").split("|")]
        table[cells[0].strip("`")] = (split_items(cells[1]),
                                     split_items(cells[2]))

    for action in manifest["actions"]:
        aid = action["id"]
        if aid not in table:
            check("the README table lists %s" % aid, False)
            continue
        gates, params = table[aid]
        check("%s: the README's gates match the manifest" % aid,
              gates == action["gates"], "readme=%s manifest=%s"
              % (gates, action["gates"]))
        check("%s: the README's parameters match the manifest" % aid,
              params == list(action["params"].keys()),
              "readme=%s manifest=%s"
              % (params, list(action["params"].keys())))

    # Every gate the manifest names must have a script, or the action
    # names a gate that does not exist.
    builtins = {"exit_zero", "valid_json_output"}
    for action in manifest["actions"]:
        for gate in action["gates"]:
            if gate in builtins:
                continue
            path = os.path.join(GATES, "%s.py" % gate)
            check("%s: the gate %s exists" % (action["id"], gate),
                  os.path.exists(path), path)


def _tree_fingerprint(root):
    """A stable digest of the files under a tree."""
    import hashlib
    h = hashlib.sha256()
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames.sort()
        for fn in sorted(filenames):
            path = os.path.join(dirpath, fn)
            rel = os.path.relpath(path, root)
            h.update(rel.encode())
            try:
                with open(path, "rb") as f:
                    h.update(f.read())
            except OSError:
                h.update(b"<unreadable>")
    return h.hexdigest()


def main():
    tmp = tempfile.mkdtemp(prefix="aleph-s5-test-")
    try:
        test_template_resolution(tmp)
        test_gates_receive_resolved_params(tmp)
        test_module_compile(tmp)
        test_module_compile_stale(tmp)
        test_add_operator_dry_run(tmp)
        test_add_operator_writes_a_consistent_tree(tmp)
        test_add_operator_refuses_a_duplicate(tmp)
        test_add_operator_normalises_the_component(tmp)
        test_readme_matches_the_manifest(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print()
    if _failures:
        print("%d S5 regression check(s) FAILED:" % len(_failures))
        for f in _failures:
            print("  - %s" % f)
        return 1
    print("All S5 regression checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
