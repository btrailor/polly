#!/usr/bin/env python3
"""Gate: link-budget

Checks the linked firmware against the AVR32 memory budget.

The Aleph's memory map is fixed by the linker script: FLASH holds the
image, INTRAM holds data and the stack, SDRAM is the allocator's arena.
A change that grows the image can silently eat the space the stack needs.

Three details the naive version gets wrong, and that this gate gets right:

  * Sections with a *load* address (`.data`, `.bss`) are initialised from
    FLASH. Their flash footprint is [load, load+size), not
    [addr, addr+size), so the flash figure must account for both.

  * The linker script reserves the top of INTRAM for the stack
    (`.stack ORIGIN(INTRAM) + LENGTH(INTRAM) - __stack_size__`). The stack
    is not data, so it must be excluded from the data high-water mark.

  * "Data overlaps the stack" and "the region is full" are different
    failure modes. The first is a link-time overlap -- the image is
    already wrong. The second is ordinary exhaustion of the free space
    below the stack, which is a budget regression rather than a broken
    build. The gate reports them separately.

The gate compares against the baseline so that a *new* regression fails
while the tree's existing headroom does not.

Params:
  map      path to the linker .map file
  headroom optional minimum free bytes required below the stack

Exit 0 = pass, Exit 1 = fail.
"""
import os
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "helpers"))

import aleph_source  # noqa: E402
from gate_common import (fail, load_baseline, param, pass_,  # noqa: E402
                          require_baseline)

DEFAULT_HEADROOM = 4096


def main():
    map_path = param("map")
    if not map_path:
        fail("no map param", "pass map=<path to aleph-bees.map>")
    if not os.path.exists(map_path):
        fail("map file not found", "path=%s" % map_path)

    baseline = require_baseline(load_baseline())
    base_budget = baseline.get("budget")
    if not base_budget:
        fail("baseline has no budget section",
             "regenerate with --map <linker map>")

    mapdata = aleph_source.parse_map(map_path)
    if not mapdata:
        fail("could not parse the linker map", "path=%s" % map_path)
    budget = aleph_source.budget_from_map(mapdata)
    if not budget or not budget.get("flash"):
        fail("no memory configuration found in the linker map",
             "path=%s" % map_path)

    flash = budget["flash"]
    sdram = budget.get("sdram")
    intram = budget.get("intrams")
    problems = []

    # -- flash must fit, and must not have grown past the recorded headroom.
    if flash["used"] > flash["length"]:
        problems.append(
            "flash image is %d bytes, region is only %d bytes"
            % (flash["used"], flash["length"]))
    base_flash = base_budget.get("flash") or {}
    if base_flash.get("used") is not None:
        base_free = base_flash.get("free")
        if base_free is not None:
            # The gate fails when the *remaining* free flash drops below
            # the headroom the baseline had, or below the required
            # minimum -- whichever is stricter.
            required = max(base_free, DEFAULT_HEADROOM)
            if flash["free"] < required:
                problems.append(
                    "free flash is %d bytes, baseline had %d, minimum %d"
                    % (flash["free"], base_free, required))

    # -- INTRAM: the data must not overlap the stack.
    if intram:
        if intram.get("overlaps_stack"):
            problems.append(
                "INTRAM data reaches 0x%x, stack starts at 0x%x -- overlap"
                % (intram["data_top"], intram["stack_base"]))
        headroom = param("headroom", None)
        required_headroom = int(headroom) if headroom else DEFAULT_HEADROOM
        base_intram = base_budget.get("intram") or {}
        base_headroom = base_intram.get("headroom_to_stack")
        if base_headroom is not None:
            required_headroom = max(required_headroom, base_headroom)
        if intram.get("headroom_to_stack") is not None:
            if intram["headroom_to_stack"] < required_headroom:
                problems.append(
                    "only %d bytes between the INTRAM data top and the "
                    "stack, required %d"
                    % (intram["headroom_to_stack"], required_headroom))

    if problems:
        fail("linked image violates the memory budget", "\n".join(problems))

    detail = [
        "flash: %d / %d used, %d free"
        % (flash["used"], flash["length"], flash["free"]),
    ]
    if sdram:
        detail.append("sdram: %d / %d used"
                      % (sdram.get("data_used", 0), sdram["length"]))
    if intram:
        # "free below the stack" must be the headroom to the stack base,
        # not data_free. data_free measures to the INTRAM region limit,
        # which includes the stack reservation -- reporting it here
        # overstates the room by exactly the stack size.
        detail.append(
            "intram data: %d used, %d free below the stack (%d byte stack)"
            % (intram.get("data_used", 0),
               intram.get("headroom_to_stack") or 0,
               intram.get("stack_size") or 0))
    pass_("linked image is within the memory budget", "\n".join(detail))


if __name__ == "__main__":
    main()
