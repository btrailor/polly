#!/usr/bin/env python3
"""Gate: event-contract

`app_event_handlers[]` is declared in libavr32/src/events.c as

    void (*app_event_handlers[kNumEventTypes])(s32 data) = { handler_Ignore };

which initialises element 0 and leaves every other element NULL. The table
is indexed by the event enum, so a posted event whose slot is still NULL
is a null-pointer call at dispatch time. Upstream Aleph PR #83 exists
because that contract was not respected.

This gate checks:

  * the handler table still exists and is still sized by the event enum
  * every event type actually posted from the *compiled* source set has a
    handler assigned
  * the three copies of the event enum (canonical, simulator, bootloader)
    still differ in exactly the ways the baseline records

Scope matters here. A whole-tree scan reports events with no handler that
are only ever posted by code the firmware never links -- `init_teletype.c`
posts `kEventFront`, `usb/msc/msc.c` posts `kEventMscConnect`, and
neither file is in the BEES build. Restricting the scan to the compiled
translation units is what makes this gate actionable instead of noisy.

Exit 0 = pass, Exit 1 = fail.
"""
import os
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "helpers"))

import aleph_source  # noqa: E402
from gate_common import (fail, load_baseline, pass_, param, repo_path,  # noqa: E402
                          require_baseline, require_repo, set_delta)


def main():
    repo = repo_path()
    require_repo(repo)
    baseline = require_baseline(load_baseline())

    sources, unresolved = aleph_source.parse_compiled_sources(repo)
    if unresolved:
        fail("could not resolve the compiled source set",
             "\n".join(unresolved[:10]))
    if not sources:
        fail("compiled source set is empty", "repo=%s" % repo)

    events = aleph_source.parse_event_model(repo, compiled_sources=sources)
    base = baseline["events"]
    problems = []

    # -- the handler table must still exist. A table that vanished or lost
    #    its declaration is the loudest version of this failure.
    table = events["table"]
    if not table["declaration_found"]:
        problems.append(
            "app_event_handlers[] declaration not found in libavr32/src/events.c")
    elif table["declared_size"] != base["table_declared_size"]:
        problems.append(
            "app_event_handlers[] is sized %s, baseline %s"
            % (table["declared_size"], base["table_declared_size"]))

    # -- every posted event needs a handler. This is the contract itself.
    unhandled = set_delta(events["posted_without_handler"],
                          base.get("posted_without_handler", []))
    if unhandled:
        problems.append(
            "events posted with no handler assigned: %s" % ", ".join(unhandled))

    # -- the enum counts must not drift silently. A new event type with
    #    no handler is exactly how the NULL-dispatch bug gets introduced.
    for key, label in (("canonical_count", "canonical event enum"),
                       ("sim_count", "simulator event enum"),
                       ("boot_count", "bootloader event enum")):
        if events[key] != base[key]:
            problems.append("%s has %d members, baseline has %d"
                            % (label, events[key], base[key]))

    # -- the *known* differences between the three enums must stay
    #    exactly as recorded. A new divergence means one of the three
    #    copies was edited without the others.
    for key, label in (("sim_only", "simulator-only events"),
                       ("canonical_only", "canonical-only events"),
                       ("boot_only", "bootloader-only events"),
                       ("boot_missing", "events missing from the bootloader enum")):
        new = set_delta(events[key], base.get(key, []))
        if new:
            problems.append("new %s: %s" % (label, ", ".join(new)))

    if problems:
        fail("event handler contract is broken", "\n".join(problems))

    detail = [
        "compiled TUs scanned: %d" % events["scanned_file_count"],
        "canonical=%d sim=%d boot=%d"
        % (events["canonical_count"], events["sim_count"], events["boot_count"]),
        "posted=%d assigned=%d unhandled=%d"
        % (events["posted_count"], events["assigned_count"],
           len(events["posted_without_handler"])),
        "table size=%s initializers=%d"
        % (table["declared_size"], table["initializer_count"]),
    ]
    pass_("event handler contract holds", "\n".join(detail))


if __name__ == "__main__":
    main()
