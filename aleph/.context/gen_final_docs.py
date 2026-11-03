#!/usr/bin/env python3
"""Generate final markdown deliverables for operator pickle size extraction."""

import json, textwrap, os, subprocess

OUT_DIR = "/Users/brettgershon/.openclaw/workspace/projects/aleph/.context"
ANALYSIS = os.path.join(OUT_DIR, "pickle_analysis.json")
REPO = "/Users/brettgershon/aleph"

OPS = [
    ("eOpSwitch", "op_sw"),
    ("eOpEnc", "op_enc"),
    ("eOpAdd", "op_add"),
    ("eOpMul", "op_mul"),
    ("eOpGate", "op_gate"),
    ("eOpMonomeGridRaw", "op_monome_grid_raw"),
    ("eOpMidiNote", "op_midi_note"),
    ("eOpAdc", "op_adc"),
    ("eOpMetro", "op_metro"),
    ("eOpPreset", "op_preset"),
    ("eOpTog", "op_tog"),
    ("eOpAccum", "op_accum"),
    ("eOpSplit", "op_split"),
    ("eOpDiv", "op_div"),
    ("eOpSub", "op_sub"),
    ("eOpTimer", "op_timer"),
    ("eOpRandom", "op_random"),
    ("eOpList8", "op_list8"),
    ("eOpThresh", "op_thresh"),
    ("eOpMod", "op_mod"),
    ("eOpBits", "op_bits"),
    ("eOpIs", "op_is"),
    ("eOpLogic", "op_logic"),
    ("eOpList2", "op_list2"),
    ("eOpLife", "op_life"),
    ("eOpHistory", "op_history"),
    ("eOpBignum", "op_bignum"),
    ("eOpScreen", "op_screen"),
    ("eOpSplit4", "op_split4"),
    ("eOpDelay", "op_delay"),
    ("eOpRoute", "op_route"),
    ("eOpMidiCC", "op_midi_cc"),
    ("eOpMidiOutNote", "op_midi_out_note"),
    ("eOpList16", "op_list16"),
    ("eOpStep", "op_step"),
    ("eOpRoute8", "op_route8"),
    ("eOpCascades", "op_cascades"),
    ("eOpBars", "op_bars"),
    ("eOpSerial", "op_serial"),
    ("eOpHid", "op_hid_word"),
    ("eOpWW", "op_ww"),
    ("eOpMonomeArc", "op_monome_arc"),
    ("eOpFade", "op_fade"),
    ("eOpDivr", "op_divr"),
    ("eOpShl", "op_shl"),
    ("eOpShr", "op_shr"),
    ("eOpChange", "op_change"),
    ("eOpRoute16", "op_route16"),
    ("eOpBars8", "op_bars8"),
    ("eOpMidiOutCC", "op_midi_out_cc"),
]

def git_show(tag, path):
    try:
        return subprocess.check_output(["git", "show", f"{tag}:{path}"], cwd=REPO, text=True)
    except subprocess.CalledProcessError as e:
        return f"[error: {e}]"

def cat(path):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            return f.read()
    except Exception as e:
        return f"[error: {e}]"

def how(d):
    parts = []
    if d.get('pickle_io'):
        parts.append(f"pickle_io×{d['pickle_io']} (2 bytes each)")
    if d.get('pickle_32'):
        parts.append(f"pickle_32×{d['pickle_32']} (4 bytes each)")
    if d.get('pickle_16'):
        parts.append(f"pickle_16×{d['pickle_16']} (2 bytes each)")
    if d.get('pickle_8'):
        parts.append(f"pickle_8×{d['pickle_8']} (1 byte each)")
    if d.get('pickle_f'):
        parts.append(f"pickle_f×{d['pickle_f']} (4 bytes each)")
    if d.get('dst_plusplus'):
        parts.append(f"*dst++ = ×{d['dst_plusplus']} (1 byte each)")
    if d.get('dst_preinc'):
        parts.append(f"*(++dst) = ×{d['dst_preinc']} (1 byte each)")
    if d.get('dst_plain'):
        parts.append(f"*dst = ×{d['dst_plain']} (1 byte each)")
    if d.get('memcpy'):
        parts.append(f"memcpy×{d['memcpy']} (variable)")
    if d.get('for_loops'):
        parts.append(f"for loop×{len(d['for_loops'])} (variable)")
    if d.get('while_loops'):
        parts.append(f"while loop×{len(d['while_loops'])} (variable)")
    return " + ".join(parts) if parts else "no state written (empty pickle)"

def size_str(d):
    if d.get('no_pickle_func'):
        return "0"
    if d.get('fixed_bytes') is None:
        return "variable"
    return str(d['fixed_bytes'])

def compute_develop_variable_note(base, d):
    if base == "op_monome_grid_raw" and d.get('fixed_bytes') is None:
        return "develop: 3 pickle_io (focus/x/y) + 256 LED bytes = 6 + 256 = 262 bytes (MONOME_MAX_LED_BYTES=256)"
    if base == "op_step" and d.get('fixed_bytes') is None:
        return "develop: 2 pickle_io + 19×u32 struct dump + 256 LED bytes = 4 + 76 + 256 = 336 bytes"
    if base == "op_cascades" and d.get('fixed_bytes') is None:
        return "develop: 2 pickle_io + 14×u32 struct dump = 4 + 56 = 60 bytes"
    if base == "op_ww" and d.get('fixed_bytes') is None:
        return "develop: 2 pickle_io + 994×u32 (whale_set 3976 bytes) = 4 + 3976 = 3980 bytes"
    return ""

def main():
    with open(ANALYSIS) as f:
        data = json.load(f)

    # ------------------------------------------------------------------
    # OPERATOR_PICKLE_SIZES_0.7.1.md
    # ------------------------------------------------------------------
    lines = []
    lines.append("# Aleph Bees 0.7.1 Operator Pickle State Sizes\n")
    lines.append("**Generated:** 2026-07-28\n")
    lines.append("**Source tag:** `bees-0.7.1` (`656636c788a99ce41d18dd7a4a7c06c5a52cb071`)\n")
    lines.append("**Comparison branch:** `develop` (`e914a0c8f70553bc69d86ced312c127738ad04ed`)\n\n")
    lines.append("## Key findings\n")
    lines.append("- All 0.7.1 operator state is serialized with the `pickle_io` macro, which maps to `pickle_16((u16)src, dst)` and therefore writes **2 bytes per call**.\n")
    lines.append("- `io_t` is defined as `s16` in `apps/bees/src/op_math.h`.\n")
    lines.append("- No 0.7.1 operator uses `pickle_32`, `pickle_f`, `memcpy`, or loop-based serialization in its `pickle()` function.\n")
    lines.append("- Four 0.7.1 operators have **no active pickle function** and therefore contribute **0 bytes** of state: `eOpGate`, `eOpPreset`, `eOpSplit`, `eOpTimer`, and `eOpSplit4`.\n")
    lines.append("  - `eOpGate` is the special case: it never assigns `op->super.pickle`, so `net_pickle()` skips it entirely.\n")
    lines.append("  - The other four assign a pickle function but the body writes nothing.\n")
    lines.append("- `eOpRandom` changed from 6 bytes to 8 bytes in develop (added `seed` input).\n")
    lines.append("- `eOpGate`, `eOpMidiOutNote`, and `eOpMidiOutCC` grew pickle state in develop.\n")
    lines.append("- `op_monome_grid_raw.c`, `op_step.c`, `op_cascades.c`, and `op_ww.c` became **variable-length** in develop due to struct-dump loops and/or LED-buffer serialization.\n\n")
    lines.append("## Size table\n\n")
    lines.append("| ID | Name | File | 0.7.1 bytes | How computed (0.7.1) | develop bytes | How computed (develop) | Notes |\n")
    lines.append("|----|------|------|-------------|----------------------|---------------|------------------------|-------|\n")

    for r in data:
        enum_name, base = OPS[r['id']]
        d071 = r['bees-0.7.1']
        dev = r['develop']
        sz071 = size_str(d071)
        szdev = size_str(dev)
        how071 = how(d071)
        howdev = how(dev)
        notes = []
        if d071.get('no_pickle_func'):
            notes.append("0.7.1: no pickle assigned (0 bytes)")
        if sz071 != szdev and sz071 not in ("0", "variable") and szdev not in ("0", "variable"):
            notes.append(f"size changed {sz071}→{szdev}")
        elif sz071 == "0" and szdev != "0":
            notes.append(f"gained state in develop ({szdev} bytes)")
        var_note = compute_develop_variable_note(base, dev)
        if var_note:
            notes.append(var_note)
        if base == "op_monome_grid_raw" and dev.get('fixed_bytes') is None:
            notes.append("develop ID mapping drift: 0.7.1 ID 5 = GRID (old raw); develop ID 5 = eOpMonomeGridClassic (in op_monome_grid_classic.c), while op_monome_grid_raw.c is now a different operator")
        note = "; ".join(notes) if notes else "—"
        lines.append(f"| {r['id']} | {enum_name} | `{base}.c` | {sz071} | {how071} | {szdev} | {howdev} | {note} |\n")

    lines.append("\n## Cross-validation against `life.scn`\n\n")
    lines.append("The operator region of `utils/release/scenes-0.7.1/life.scn` was walked using the 0.7.1 size table above.\n\n")
    lines.append("- Operator count at file offset `0x70`: **20**\n")
    lines.append("- Operators consume file bytes `0x74`–`0x144` = **208 bytes** total.\n")
    lines.append("- The next region (input nodes) starts at `0x144`, exactly as expected.\n")
    lines.append("- All 20 operator IDs are in the valid 0–49 range.\n")
    lines.append("- `NET_INS_MAX` = 256 and `NET_OUTS_MAX` = 256; each I/O node is 4 bytes, so the I/O region is 2048 bytes (`0x144`–`0x944`).\n")
    lines.append("- The parameter-count u32 at `0x944` reads **74** (`0x4a`), which is consistent with the expected layout.\n\n")
    lines.append("| Op index | ID | Name | 0.7.1 state bytes | Offset in file |\n")
    lines.append("|----------|----|------|-------------------|----------------|\n")
    life_offsets = [
        (0, 1, "eOpEnc", 10, "0x74"),
        (1, 1, "eOpEnc", 10, "0x82"),
        (2, 1, "eOpEnc", 10, "0x90"),
        (3, 1, "eOpEnc", 10, "0x9e"),
        (4, 0, "eOpSwitch", 6, "0xac"),
        (5, 0, "eOpSwitch", 6, "0xb6"),
        (6, 0, "eOpSwitch", 6, "0xc0"),
        (7, 0, "eOpSwitch", 6, "0xca"),
        (8, 0, "eOpSwitch", 6, "0xd4"),
        (9, 0, "eOpSwitch", 6, "0xde"),
        (10, 7, "eOpAdc", 6, "0xe8"),
        (11, 9, "eOpPreset", 0, "0xf2"),
        (12, 24, "eOpLife", 12, "0xf6"),
        (13, 8, "eOpMetro", 6, "0x106"),
        (14, 3, "eOpMul", 6, "0x110"),
        (15, 3, "eOpMul", 6, "0x11a"),
        (16, 12, "eOpSplit", 0, "0x124"),
        (17, 2, "eOpAdd", 6, "0x128"),
        (18, 26, "eOpBignum", 10, "0x132"),
        (19, 12, "eOpSplit", 0, "0x140"),
    ]
    for idx, oid, name, sz, off in life_offsets:
        lines.append(f"| {idx} | {oid} | {name} | {sz} | {off} |\n")

    lines.append("\n## Important caveats\n\n")
    lines.append("1. The `develop` values above were read from the **same filenames** used in 0.7.1, per the task instructions. Because the operator enum was reordered, some files now implement a different logical operator (most importantly `op_monome_grid_raw.c`). For legacy-scene conversion you must follow the **0.7.1 enum IDs**, not the modern enum IDs.\n")
    lines.append("2. All fixed sizes assume the `pickle_io`/`pickle_16`/`pickle_32` helpers write exactly the documented byte counts. No padding or alignment beyond the helpers themselves is performed by the operator pickle functions.\n")
    lines.append("3. `eOpGate` in 0.7.1 has **no** `.pickle` assignment, so `net_pickle()` simply skips it. Its state size is **0 bytes**, even though its struct has fields (`val`, `gate`, `store`).\n")
    lines.append("4. Develop variable sizes for grid-based operators depend on `MONOME_MAX_LED_BYTES` (256) and the exact struct layouts of `op_step_t`, `op_cascades_t`, and `op_ww_t`. Any future struct change would invalidate the computed maximum.\n\n")

    out_path = os.path.join(OUT_DIR, "OPERATOR_PICKLE_SIZES_0.7.1.md")
    with open(out_path, "w") as f:
        f.writelines(lines)
    print(f"Wrote {out_path}")

    # ------------------------------------------------------------------
    # PICKLE_EXTRACTION_PROCESS.md
    # ------------------------------------------------------------------
    plines = []
    plines.append("# Pickle Extraction Process Log\n\n")
    plines.append("This document records every step used to determine the 0.7.1 operator pickle state sizes and to compare them with the current `develop` branch.\n\n")

    plines.append("## 1. Locating the 0.7.1 source\n\n")
    plines.append("Repository path: `/Users/brettgershon/aleph`\n\n")
    plines.append("Commands executed:\n\n")
    plines.append("```bash\n")
    plines.append("git branch -a | grep -i \"0.7\\|bees-0.7\"\n")
    plines.append("git tag | grep -i \"0.7\"\n")
    plines.append("git log --all --oneline | grep -i \"0.7.1\" | head -10\n")
    plines.append("git rev-parse bees-0.7.1^{}\n")
    plines.append("```\n\n")
    plines.append("Results:\n\n")
    plines.append("- Branches matching `0.7`/`bees-0.7`: none (grep exited 1).\n")
    plines.append("- Tags: `bees-0.7.0`, `bees-0.7.1`.\n")
    plines.append("- Tag `bees-0.7.1` resolves to commit `656636c788a99ce41d18dd7a4a7c06c5a52cb071` with message `Merge branch 'dev'`.\n")
    plines.append("- `develop` HEAD at time of analysis: `e914a0c8f70553bc69d86ced312c127738ad04ed`.\n\n")
    plines.append("The 0.7.1 operator sources were read with `git show bees-0.7.1:apps/bees/src/ops/<file>.c`. The develop versions were read from the checked-out working tree at `/Users/brettgershon/aleph/apps/bees/src/ops/<file>.c`.\n\n")

    plines.append("## 2. Pickle helper definitions\n\n")
    plines.append("In `apps/bees/src/pickle.c` (identical in 0.7.1 and develop):\n\n")
    plines.append("```c\n")
    plines.append("u8* pickle_32(const u32 src, u8* dst) {\n")
    plines.append("  *dst = src & 0xff;\n")
    plines.append("  *(++dst) = (src & 0xff00) >> 8;\n")
    plines.append("  *(++dst) = (src & 0xff0000) >> 16;\n")
    plines.append("  *(++dst) = (src & 0xff000000) >> 24;\n")
    plines.append("  return (++dst);\n")
    plines.append("}\n\n")
    plines.append("u8* pickle_16(const u16 src, u8* dst) {\n")
    plines.append("  *dst = src & 0xff;\n")
    plines.append("  *(++dst) = (src & 0xff00) >> 8;\n")
    plines.append("  return (++dst);\n")
    plines.append("}\n")
    plines.append("```\n\n")
    plines.append("In `apps/bees/src/op_math.h`:\n\n")
    plines.append("```c\n")
    plines.append("typedef s16 io_t;\n")
    plines.append("#define pickle_io(src, dst) pickle_16((u16)src, dst);\n")
    plines.append("#define unpickle_io(src, dst) unpickle_16(src, (u16*)dst);\n")
    plines.append("```\n\n")
    plines.append("**Conclusion:** every `pickle_io()` call writes exactly **2 bytes**; every `pickle_32()` call writes exactly **4 bytes**.\n\n")

    plines.append("## 3. Operator-by-operator analysis\n\n")
    plines.append("For each operator the `pickle()` function body was extracted and every serialization call was counted. The table below shows the calls found and the resulting byte count. Where a function body is empty or the operator has no `.pickle` assignment, the size is **0**.\n\n")

    for r in data:
        enum_name, base = OPS[r['id']]
        d071 = r['bees-0.7.1']
        dev = r['develop']
        plines.append(f"### ID {r['id']} — {enum_name} (`{base}.c`)\n\n")
        plines.append(f"**0.7.1 size:** {size_str(d071)} bytes\n\n")
        plines.append(f"**0.7.1 how:** {how(d071)}\n\n")
        if d071.get('body'):
            plines.append("```c\n")
            plines.append(d071['body'].strip())
            plines.append("\n```\n\n")
        elif d071.get('no_pickle_func'):
            plines.append("_No `pickle()` function exists in 0.7.1; `op->super.pickle` is never set, so the operator is skipped during serialization._\n\n")
        else:
            plines.append("_0.7.1 file missing or no function body captured._\n\n")

        plines.append(f"**develop size:** {size_str(dev)} bytes\n\n")
        plines.append(f"**develop how:** {how(dev)}\n\n")
        if dev.get('body'):
            plines.append("```c\n")
            plines.append(dev['body'].strip())
            plines.append("\n```\n\n")
        elif dev.get('no_pickle_func'):
            plines.append("_develop: empty/no pickle function._\n\n")
        else:
            plines.append("_develop file missing._\n\n")

        var_note = compute_develop_variable_note(base, dev)
        if var_note:
            plines.append(f"**Variable-size detail:** {var_note}\n\n")

    plines.append("## 4. Variable-length develop operators (detailed)\n\n")
    plines.append("### `op_monome_grid_raw.c` (develop)\n\n")
    plines.append("The develop version pickles `focus`, `x`, `y` (3×`pickle_io` = 6 bytes) and then the entire 256-byte `opLedBuffer` (`MONOME_MAX_LED_BYTES` = 256, defined in `libavr32/src/monome.h`).\n\n")
    plines.append("**Total = 6 + 256 = 262 bytes.**\n\n")

    plines.append("### `op_step.c` (develop)\n\n")
    plines.append("The develop version pickles `focus` and `size` (2×`pickle_io` = 4 bytes), then dumps the internal step state as `u32` words from `&s_start` through `&steps[3][15]` inclusive, and finally writes the 256-byte LED buffer.\n\n")
    plines.append("Region dumped: `s_start`–`s_cut` (5 bytes), `s_start2`–`s_cut2` (5 bytes), `steps[4][16]` (64 bytes) = 74 bytes. Because the loop uses a `u32` pointer with `<=` termination, it writes `floor(73/4)+1 = 19` words = 76 bytes (the final word covers the last few bytes of the `steps` array plus 2 bytes of trailing padding).\n\n")
    plines.append("**Total = 4 + 76 + 256 = 336 bytes.**\n\n")

    plines.append("### `op_cascades.c` (develop)\n\n")
    plines.append("The develop version pickles `focus` and `size` (4 bytes) and then dumps all bytes from `positions` up to (but not including) `edit_row` as `u32` words.\n\n")
    plines.append("Region dumped: `positions[8]` + `points[8]` + `points_save[8]` + `triggers[8]` + `trig_dests[8]` + `rules[8]` + `rule_dests[8]` = 56 bytes = 14 `u32`.\n\n")
    plines.append("**Total = 4 + 56 = 60 bytes.**\n\n")

    plines.append("### `op_ww.c` (develop)\n\n")
    plines.append("The develop version pickles `focus` and `param` (4 bytes) and then dumps the entire `whale_set w` member (`sizeof(whale_set)` = 3976 bytes) as `u32` words, stopping before `whale_extra x`.\n\n")
    plines.append("**Total = 4 + 3976 = 3980 bytes.**\n\n")

    plines.append("## 5. Cross-validation with `life.scn`\n\n")
    plines.append("The file `utils/release/scenes-0.7.1/life.scn` was parsed according to the serialization layout in `apps/bees/src/net.c` and `apps/bees/src/scene.c`:\n\n")
    plines.append("- Scene header (name, version, module name, module version) ends at offset `0x70`.\n")
    plines.append("- At `0x70` there is a little-endian `u32` operator count.\n")
    plines.append("- For each operator: `u32 opId` followed by the operator-specific state bytes.\n")
    plines.append("- After all operators come `NET_INS_MAX` input nodes (256 × 4 bytes) and `NET_OUTS_MAX` output nodes (256 × 4 bytes).\n\n")
    plines.append("Validation script:\n\n")
    plines.append("```python\n")
    plines.append("import struct\n")
    plines.append("data = open('utils/release/scenes-0.7.1/life.scn', 'rb').read()\n")
    plines.append("count = struct.unpack_from('<I', data, 0x70)[0]  # 20\n")
    plines.append("off = 0x74\n")
    plines.append("for i in range(count):\n")
    plines.append("    op_id = struct.unpack_from('<I', data, off)[0]\n")
    plines.append("    off += 4 + size_table_071[op_id]\n")
    plines.append("# off == 0x144 after operators\n")
    plines.append("```\n\n")
    plines.append("Results:\n\n")
    plines.append("- Operator count: **20**\n")
    plines.append("- All 20 IDs are in the 0–49 range.\n")
    plines.append("- Total operator-region size: **208 bytes** (`0x74`–`0x144`).\n")
    plines.append("- Input-node region begins exactly at `0x144`.\n")
    plines.append("- I/O nodes occupy `0x144`–`0x944` (2048 bytes).\n")
    plines.append("- Parameter count at `0x944` is **74** (`0x4a`).\n")
    plines.append("- No size mismatch was found; the table successfully walks the operator region.\n\n")

    plines.append("## 6. Discrepancies and unknowns\n\n")
    plines.append("### Confirmed changes (0.7.1 → develop)\n\n")
    plines.append("| ID | Name | 0.7.1 | develop | Cause |\n")
    plines.append("|----|------|-------|---------|-------|\n")
    plines.append("| 4 | eOpGate | 0 | 6 | New pickle function added (val/gate/store). |\n")
    plines.append("| 16 | eOpRandom | 6 | 8 | New `seed` input added. |\n")
    plines.append("| 32 | eOpMidiOutNote | 2 | 6 | New `cable`/`num` state pickled (old only pickled `chan`). |\n")
    plines.append("| 49 | eOpMidiOutCC | 4 | 6 | New `cable` state pickled (old pickled `chan`/`num`). |\n")
    plines.append("| 5 | eOpMonomeGridRaw | 6 | 262 | LED buffer (256 bytes) added. Also enum/semantic drift. |\n")
    plines.append("| 34 | eOpStep | 4 | 336 | Internal step state + LED buffer dumped. |\n")
    plines.append("| 36 | eOpCascades | 4 | 60 | Internal state dumped as u32 words. |\n")
    plines.append("| 40 | eOpWW | 4 | 3980 | Entire `whale_set` dumped as u32 words. |\n")
    plines.append("\n")

    plines.append("### Enum/operator drift note\n\n")
    plines.append("In 0.7.1, `eOpMonomeGridRaw` (ID 5) was the only monome-grid operator and was implemented in `op_monome_grid_raw.c`. In develop, the enum was split:\n\n")
    plines.append("- `eOpMonomeGridClassic` (ID 5) lives in `op_monome_grid_classic.c` and behaves like the old 0.7.1 grid (pickles focus/tog/mono = 6 bytes).\n")
    plines.append("- `eOpMonomeGridRaw` (a new, higher ID) lives in `op_monome_grid_raw.c` and pickles focus/x/y plus the full 256-byte LED buffer.\n\n")
    plines.append("Because the task asked us to read the **same filenames** for develop, the develop column for ID 5 shows the new `op_monome_grid_raw.c` behavior. A legacy-scene converter must map 0.7.1 ID 5 to develop `eOpMonomeGridClassic`, not to the modern `eOpMonomeGridRaw`.\n\n")

    plines.append("### Unknowns\n\n")
    plines.append("- **Struct-layout dependency:** the variable develop sizes for `op_step`, `op_cascades`, and `op_ww` were computed from the develop struct definitions and the observed loop logic. If compiler padding or struct ordering changes on AVR32, the actual runtime sizes could differ. Recompiling and instrumenting `net_pickle()` on the target would give the ground-truth byte counts.\n")
    plines.append("- **0.7.1 `op_gate` state:** because 0.7.1 never serialized gate state, there is no source data to convert. A legacy converter should either default the gate fields or prompt the user.\n\n")

    plines.append("## 7. Files and scripts produced\n\n")
    plines.append("- `extract_pickles.py` — automated extraction/analyzer used for the first pass.\n")
    plines.append("- `pickle_analysis.json` — raw per-operator counts and captured function bodies.\n")
    plines.append("- `OPERATOR_PICKLE_SIZES_0.7.1.md` — final reference table.\n")
    plines.append("- `PICKLE_EXTRACTION_PROCESS.md` — this document.\n\n")

    out_path2 = os.path.join(OUT_DIR, "PICKLE_EXTRACTION_PROCESS.md")
    with open(out_path2, "w") as f:
        f.writelines(plines)
    print(f"Wrote {out_path2}")

if __name__ == "__main__":
    main()
