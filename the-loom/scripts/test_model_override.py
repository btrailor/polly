#!/usr/bin/env python3
"""Regression test for --model overrides in the Loom pipeline scripts.

Context: D16. A Syntaxis chain step declares a `tier`, but three of the four
generative scripts chose their model INTERNALLY, so a chain could not control
which model actually ran. This test covers the fix:

  - `worldbuild.py` accepts `--model` and it REACHES the request payload.
  - `idea-init.py` accepts `--model` and it REACHES the request payload.
    (Its flag previously existed but was only printed, never used — the
    request always sent the configured model. Verified 2026-10-29.)
  - Omitting the flag leaves the default path byte-identical in behaviour.

No network calls: `requests.post` is stubbed.

Run:  python3 test_model_override.py
Exits 0 on success, 1 on failure.
"""
import importlib.util
import inspect
import sys
from pathlib import Path

LOOM_SCRIPTS = Path.home() / ".openclaw/workspace/projects/the-loom/scripts"
FAILURES = []


def check(name: str, condition: bool, detail: str = "") -> None:
    status = "PASS" if condition else "FAIL"
    print(f"  [{status}] {name}" + (f" — {detail}" if detail and not condition else ""))
    if not condition:
        FAILURES.append(name)


def load_module(name: str):
    """Import a script as a module without executing its main()."""
    path = LOOM_SCRIPTS / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.argv = [f"{name}.py", "--help"]
    try:
        spec.loader.exec_module(mod)
    except SystemExit:
        pass  # argparse --help exits; module state is already loaded
    return mod


def capture_post(mod):
    """Stub requests.post and return the capture dict."""
    captured = {}

    class FakeResp:
        def raise_for_status(self):
            pass

        def json(self):
            return {"choices": [{"message": {"content": '{"ok": true}'}}]}

    def fake_post(url, json=None, timeout=None, **kw):
        captured["payload"] = json
        captured["url"] = url
        return FakeResp()

    mod.requests.post = fake_post
    return captured


def test_worldbuild_override() -> None:
    print("\n[1] worldbuild.py --model reaches the request payload")
    mod = load_module("worldbuild")

    sig = inspect.signature(mod.generate_content)
    check("generate_content accepts a model parameter", "model" in sig.parameters,
          str(sig))
    check("run_single_domain accepts gen_model",
          "gen_model" in inspect.signature(mod.run_single_domain).parameters)

    captured = capture_post(mod)
    mod.generate_content("test prompt", model="qwen2.5:7b")
    check("override is sent to the endpoint",
          captured.get("payload", {}).get("model") == "qwen2.5:7b",
          f"sent={captured.get('payload', {}).get('model')}")

    captured = capture_post(mod)
    mod.generate_content("test prompt")
    check("default path is unchanged",
          captured.get("payload", {}).get("model") == mod.GEN_MODEL,
          f"sent={captured.get('payload', {}).get('model')} expected={mod.GEN_MODEL}")


def test_idea_init_override() -> None:
    print("\n[2] idea-init.py --model reaches the request payload")
    print("      (its flag previously existed but was only PRINTED, never used)")
    mod = load_module("idea_init") if False else load_module("idea-init")

    sig = inspect.signature(mod.call_model)
    check("call_model accepts a model parameter", "model" in sig.parameters, str(sig))

    captured = capture_post(mod)
    try:
        mod.call_model("test prompt", model="qwen2.5:7b")
    except Exception:
        pass  # the stub returns non-JSON for this script's parser; payload is what matters
    check("override is sent to the endpoint",
          captured.get("payload", {}).get("model") == "qwen2.5:7b",
          f"sent={captured.get('payload', {}).get('model')}")

    captured = capture_post(mod)
    try:
        mod.call_model("test prompt")
    except Exception:
        pass
    check("default path is unchanged",
          captured.get("payload", {}).get("model") == mod.GEN_MODEL,
          f"sent={captured.get('payload', {}).get('model')} expected={mod.GEN_MODEL}")


def test_scene_dispatcher_override() -> None:
    print("\n[3] scene-dispatcher.py --model reaches the request payload")
    mod = load_module("scene-dispatcher")

    sig = inspect.signature(mod.generate_scene)
    check("generate_scene accepts a model parameter", "model" in sig.parameters, str(sig))

    sig = inspect.signature(mod.revise_scene)
    check("revise_scene accepts a model parameter", "model" in sig.parameters, str(sig))

    captured = capture_post(mod)
    try:
        mod.generate_scene("A scene prompt.", model="qwen2.5:7b")
    except Exception:
        pass  # stub response shape differs; the payload is what matters
    check("override is sent to the endpoint",
          captured.get("payload", {}).get("model") == "qwen2.5:7b",
          f"sent={captured.get('payload', {}).get('model')}")

    captured = capture_post(mod)
    try:
        mod.generate_scene("A scene prompt.")
    except Exception:
        pass
    check("default path is unchanged",
          captured.get("payload", {}).get("model") == mod.GEN_MODEL,
          f"sent={captured.get('payload', {}).get('model')} expected={mod.GEN_MODEL}")


def test_revision_pipeline_override() -> None:
    print("\n[4] revision-pipeline.py --analysis-model / --revision-model reach the payload")
    mod = load_module("revision-pipeline")

    sig = inspect.signature(mod.generate_general_notes)
    check("generate_general_notes accepts a model parameter",
          "model" in sig.parameters, str(sig))

    sig = inspect.signature(mod.revise_scene_pass1)
    check("revise_scene_pass1 accepts a model parameter",
          "model" in sig.parameters, str(sig))

    sig = inspect.signature(mod.revise_scene_pass2)
    check("revise_scene_pass2 accepts a model parameter",
          "model" in sig.parameters, str(sig))

    # call_model sends `model` straight into the payload, so assert the
    # override reaches the request when the caller supplies one.
    captured = capture_post(mod)
    try:
        mod.call_model("http://x/v1/chat/completions", "qwen2.5:7b", "sys", "user")
    except Exception:
        pass
    check("call_model sends the model into the payload",
          captured.get("payload", {}).get("model") == "qwen2.5:7b",
          f"sent={captured.get('payload', {}).get('model')}")


def test_cli_flag_exists() -> None:
    print("\n[5] all four scripts expose their model overrides on the CLI")
    import subprocess
    py = "/Library/Frameworks/Python.framework/Versions/3.11/bin/python3"
    for script in ("worldbuild.py", "idea-init.py", "scene-dispatcher.py"):
        proc = subprocess.run([py, str(LOOM_SCRIPTS / script), "--help"],
                              capture_output=True, text=True, timeout=120)
        check(f"{script} --help mentions --model", "--model" in proc.stdout,
              proc.stdout[:200])

    # revision-pipeline.py exposes two distinct model roles.
    proc = subprocess.run([py, str(LOOM_SCRIPTS / "revision-pipeline.py"), "--help"],
                          capture_output=True, text=True, timeout=120)
    check("revision-pipeline.py --help mentions --analysis-model",
          "--analysis-model" in proc.stdout, proc.stdout[:200])
    check("revision-pipeline.py --help mentions --revision-model",
          "--revision-model" in proc.stdout, proc.stdout[:200])


def main() -> int:
    print("Loom --model override regression test")
    print("=" * 62)

    test_worldbuild_override()
    test_idea_init_override()
    test_scene_dispatcher_override()
    test_revision_pipeline_override()
    test_cli_flag_exists()

    print("\n" + "=" * 62)
    if FAILURES:
        print(f"FAILED: {len(FAILURES)} check(s): {FAILURES}")
        return 1
    print("ALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
