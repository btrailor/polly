#!/usr/bin/env python3
"""Regression tests for the conductor's termination behaviour.

Defect (found 2026-11-02): the conductor could not terminate reliably. A
delegation whose goal was satisfied by ONE action ran the full 20-step budget
repeating the same action, because:

  1. `done` was described by DOMAIN-SPECIFIC preconditions ("when the idea is
     captured, the project is scaffolded...") rather than by the GOAL, so for
     many goals `done` was never applicable.
  2. `done` was missing entirely from the `loom` and `norns` domains.
  3. The model never saw action OUTPUT — history stored stdout[:2000] but
     rendered only "stdout=N chars" (D12).
  4. The prompt's RULES said "Select exactly ONE action per response", which
     contradicts choosing `done`, framed as a special case outside that set.
  5. There was no runtime repeat detection.

These tests pin the STRUCTURAL fixes, which are deterministic. The remaining
gap — whether a given local model can reliably recognise that the goal is met —
is a model-capability question, measured separately, not asserted here.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from conductor import (  # noqa: E402
    MAX_CONSECUTIVE_REPEATS,
    HISTORY_STDOUT_TAIL,
    PromptBuilder,
)

FAILURES: list[str] = []
DOMAINS_DIR = Path(__file__).resolve().parent / "domains"


def check(name: str, condition: bool, detail: str = "") -> None:
    status = "PASS" if condition else "FAIL"
    print(f"  [{status}] {name}" + (f" — {detail}" if detail and not condition else ""))
    if not condition:
        FAILURES.append(name)


def load_manifest(domain: str) -> dict:
    return json.loads((DOMAINS_DIR / domain / "manifest.json").read_text())


def test_every_domain_has_a_done_action() -> None:
    print("\n[1] every domain offers a `done` action")
    for domain_dir in sorted(DOMAINS_DIR.iterdir()):
        manifest_path = domain_dir / "manifest.json"
        if not manifest_path.exists():
            continue
        manifest = json.loads(manifest_path.read_text())
        ids = [a.get("id") for a in manifest.get("actions", [])]
        check(f"{domain_dir.name}: done present", "done" in ids, f"actions={ids}")


def test_done_is_goal_conditioned() -> None:
    print("\n[2] `done` is described by the GOAL, not by domain preconditions")
    for domain_dir in sorted(DOMAINS_DIR.iterdir()):
        manifest_path = domain_dir / "manifest.json"
        if not manifest_path.exists():
            continue
        manifest = json.loads(manifest_path.read_text())
        done = next((a for a in manifest.get("actions", []) if a.get("id") == "done"), None)
        if not done:
            continue
        desc = done.get("description", "")
        lowered = desc.lower()
        # It must reference the goal.
        check(f"{domain_dir.name}: done mentions the goal",
              "goal" in lowered, desc[:120])
        # It must NOT be gated on a specific pipeline end-state.
        bad_phrases = [
            "story idea has been captured",
            "project is scaffolded",
            "world bible is populated",
        ]
        for phrase in bad_phrases:
            check(f"{domain_dir.name}: done is not gated on '{phrase[:24]}'",
                  phrase not in lowered, desc[:120])


def test_history_renders_output_content() -> None:
    print("\n[3] history renders the action's OUTPUT, not just its length (D12)")
    history = [{
        "step": 1,
        "action": "list_ideas",
        "params": {},
        "exit_code": 0,
        "gates": [{"name": "exit_zero", "passed": True}],
        "stdout": "No captured story ideas found.",
        "stderr": "",
    }]
    rendered = PromptBuilder._format_history(history)
    check("the output content is rendered", "No captured story ideas found." in rendered,
          rendered[:200])
    check("the content is labelled as output", "output:" in rendered, rendered[:200])

    # A long stdout must be bounded, not dumped whole.
    long_history = [{
        "step": 1, "action": "x", "params": {}, "exit_code": 0, "gates": [],
        "stdout": "Z" * 5000, "stderr": "",
    }]
    rendered_long = PromptBuilder._format_history(long_history)
    check("a long stdout is truncated", len(rendered_long) < 1000, f"len={len(rendered_long)}")
    check("truncation is marked", "truncated" in rendered_long.lower(), rendered_long[:200])


def test_rules_do_not_contradict_done() -> None:
    print("\n[4] the RULES do not contradict choosing `done`")
    source = (Path(__file__).resolve().parent / "conductor.py").read_text()
    check("no bare 'Select exactly ONE action' rule",
          "1. Select exactly ONE action per response." not in source)
    check("the rules say `done` counts as the one action",
          "counts as the one" in source)


def test_repeat_guard_exists() -> None:
    print("\n[5] the repeat guard is configured")
    check("MAX_CONSECUTIVE_REPEATS is a small positive int",
          isinstance(MAX_CONSECUTIVE_REPEATS, int) and 0 < MAX_CONSECUTIVE_REPEATS <= 5,
          str(MAX_CONSECUTIVE_REPEATS))
    source = (Path(__file__).resolve().parent / "conductor.py").read_text()
    check("the guard compares against the last action", "_last_action_id" in source)
    check("the guard reports non-convergence", "NON_CONVERGENT" in source)


def test_repeat_guard_stops_a_stuck_loop() -> None:
    print("\n[6] a model that repeats the same action is stopped, not run to max_steps")
    from conductor import Conductor, Domain, ModelInterface

    class RepeatingModel(ModelInterface):
        """Always picks the same action — the stuck-model case."""

        def __init__(self):
            self.model = "repeating"
            self.calls = 0

        def chat(self, system_prompt, user_message):
            self.calls += 1
            return '{"action":"list_ideas","params":{},"reasoning":"again"}'

    domain = Domain(DOMAINS_DIR / "story-idea").load()
    model = RepeatingModel()
    conductor = Conductor(domain, Path("."), model, "do something", max_steps=20)
    summary = conductor.run()

    check("the loop stopped early", model.calls < 20, f"model called {model.calls} times")
    check("the loop stopped at the repeat limit",
          model.calls <= MAX_CONSECUTIVE_REPEATS, f"calls={model.calls}")
    check("the summary reports an error", summary.get("error") is not None,
          str(summary.get("error"))[:120])
    check("the error explains non-convergence",
          "NON_CONVERGENT" in str(summary.get("error")) or "repeat" in str(summary.get("error")).lower(),
          str(summary.get("error"))[:160])



def test_completion_conditions_evaluate_correctly() -> None:
    print("\n[7] completion conditions evaluate deterministically")
    from conductor import evaluate_completion as ev

    check("output_nonempty true for content", ev("output_nonempty", "a", "hi", 0, True))
    check("output_nonempty false for empty", not ev("output_nonempty", "a", "", 0, True))
    check("output_contains matches", ev("output_contains:Found", "a", "x Found y", 0, True))
    check("output_contains rejects", not ev("output_contains:Absent", "a", "x", 0, True))
    check("exit_zero true on 0", ev("exit_zero", "a", "x", 0, True))
    check("exit_zero false on 1", not ev("exit_zero", "a", "x", 1, True))
    check("gates_passed reflects gates", ev("gates_passed", "a", "x", 0, True))
    check("gates_passed false when gates fail", not ev("gates_passed", "a", "x", 0, False))
    check("and requires both", ev("output_nonempty and exit_zero", "a", "x", 0, True))
    check("and fails if one fails",
          not ev("output_nonempty and exit_zero", "a", "x", 1, True))
    check("or needs only one", ev("output_nonempty or exit_zero", "a", "", 0, True))
    check("or false only when both fail",
          not ev("output_nonempty or exit_zero", "a", "", 1, True))
    check("unknown term never claims completion", not ev("bogus_term", "a", "x", 0, True))
    check("empty condition never claims completion", not ev("", "a", "x", 0, True))


def test_conductor_ends_the_run_itself_when_the_condition_is_met() -> None:
    print("\n[8] the conductor ends the run WITHOUT asking the model")
    from conductor import Conductor, Domain, ModelInterface

    class NeverDoneModel(ModelInterface):
        """A model that NEVER chooses done -- the case the conductor must handle."""

        def __init__(self):
            self.model = 'never-done'
            self.calls = 0

        def chat(self, system_prompt, user_message):
            self.calls += 1
            return '{"action":"list_ideas","params":{},"reasoning":"keep going"}'

    domain = Domain(DOMAINS_DIR / "story-idea").load()
    model = NeverDoneModel()
    conductor = Conductor(
        domain, Path("."), model, "list the captured story ideas",
        max_steps=20, completion="output_nonempty and exit_zero",
    )
    summary = conductor.run()

    check("the run completed", summary.get("completed") is True, str(summary)[:160])
    check("the run took ONE step", summary.get("steps_taken") == 1,
          f"steps={summary.get('steps_taken')}")
    check("the model was asked only once", model.calls == 1, f"calls={model.calls}")
    check("the summary reports the condition",
          summary.get("completion_condition") == "output_nonempty and exit_zero",
          str(summary.get("completion_condition")))


def test_conductor_does_not_end_early_when_the_condition_fails() -> None:
    print("\n[9] an unmet condition does NOT end the run")
    from conductor import Conductor, Domain, ModelInterface

    class NeverDoneModel(ModelInterface):
        def __init__(self):
            self.model = 'never-done'
            self.calls = 0

        def chat(self, system_prompt, user_message):
            self.calls += 1
            return '{"action":"list_ideas","params":{},"reasoning":"keep going"}'

    domain = Domain(DOMAINS_DIR / "story-idea").load()
    model = NeverDoneModel()
    conductor = Conductor(
        domain, Path("."), model, "list the captured story ideas",
        max_steps=20, completion="output_contains:NEVER_PRESENT",
    )
    summary = conductor.run()

    check("the run did NOT complete", not summary.get("completed"), str(summary)[:160])
    check("the repeat guard stopped it", summary.get("steps_taken") <= MAX_CONSECUTIVE_REPEATS,
          f"steps={summary.get('steps_taken')}")
    check("the model was asked more than once", model.calls > 1, f"calls={model.calls}")

def main() -> int:
    print("Conductor termination regression test")
    print("=" * 62)

    test_every_domain_has_a_done_action()
    test_done_is_goal_conditioned()
    test_history_renders_output_content()
    test_rules_do_not_contradict_done()
    test_repeat_guard_exists()
    test_repeat_guard_stops_a_stuck_loop()
    test_completion_conditions_evaluate_correctly()
    test_conductor_ends_the_run_itself_when_the_condition_is_met()
    test_conductor_does_not_end_early_when_the_condition_fails()

    print("\n" + "=" * 62)
    if FAILURES:
        print(f"FAILED: {len(FAILURES)} check(s): {FAILURES}")
        return 1
    print("ALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
