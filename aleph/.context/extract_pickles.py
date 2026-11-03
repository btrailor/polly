#!/usr/bin/env python3
"""Extract and analyze pickle() functions from Aleph Bees operator sources.

Key findings about the Bees pickle macros:
- pickle_io(src, dst)  -> pickle_16((u16)src, dst)   => 2 bytes per call
- unpickle_io(src, dst) -> unpickle_16(src, (u16*)dst) => 2 bytes per call
- pickle_32(src, dst)  => 4 bytes
- pickle_16(src, dst)  => 2 bytes
- pickle_8(src, dst)   => 1 byte (not observed yet)
- pickle_f(val, dst)   => likely 4 bytes (float) if used
- Direct *dst++ = ... => 1 byte
- memcpy(...)         => variable, inspect by hand
"""

import re, subprocess, os, json

REPO = "/Users/brettgershon/aleph"
OUT_DIR = "/Users/brettgershon/.openclaw/workspace/projects/aleph/.context"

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


def read_source(version, filename):
    path = f"apps/bees/src/ops/{filename}.c"
    if version == "develop":
        full = os.path.join(REPO, path)
        if not os.path.exists(full):
            return None
        with open(full, "r", encoding="utf-8", errors="replace") as f:
            return f.read()
    else:
        try:
            return subprocess.check_output(
                ["git", "show", f"{version}:{path}"], cwd=REPO, text=True
            )
        except subprocess.CalledProcessError:
            return None


def extract_balanced_braces(text, start):
    depth = 0
    i = start
    while i < len(text):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return text[start + 1 : i], i
        i += 1
    return None, -1


def extract_pickle(text):
    m = re.search(r"(?:static\s+)?u8\*\s+op_\w+_pickle\s*\([^)]*\)\s*\{", text)
    if not m:
        return None
    body, end = extract_balanced_braces(text, m.end() - 1)
    if body is None:
        return None
    return body


def count_calls(body, name):
    return len(re.findall(r"\b" + name + r"\s*\(", body))


def analyze_pickle(body, text):
    info = {
        "body": body,
        "pickle_io": count_calls(body, "pickle_io"),
        "pickle_32": count_calls(body, "pickle_32"),
        "pickle_16": count_calls(body, "pickle_16"),
        "pickle_8": count_calls(body, "pickle_8"),
        "pickle_f": count_calls(body, "pickle_f"),
        "dst_plusplus": len(re.findall(r"\*dst\+\+\s*[=\|]=", body)),
        "dst_preinc": len(re.findall(r"\*\(\+\+dst\)\s*[=\|]=", body)),
        "dst_plain": len(re.findall(r"(?<!\+)\*dst(?!\+)\s*[=\|]=", body)),
        "for_loops": re.findall(r"\bfor\s*\(([^;]+;[^;]+;[^)]+)\)", body),
        "while_loops": re.findall(r"\bwhile\s*\(([^)]+)\)", body),
        "memcpy": count_calls(body, "memcpy"),
        "memset": count_calls(body, "memset"),
    }
    info["pickle_null"] = bool(re.search(r"\.pickle\s*=\s*NULL", text))
    # Note: pickle_io = pickle_16 => 2 bytes each
    fixed = (
        info["pickle_io"] * 2
        + info["pickle_32"] * 4
        + info["pickle_16"] * 2
        + info["pickle_8"] * 1
        + info["pickle_f"] * 4  # float = 4 bytes, verify if ever used
        + info["dst_plusplus"] * 1
        + info["dst_preinc"] * 1
        + info["dst_plain"] * 1
    )
    if info["memcpy"] or info["memset"] or info["for_loops"] or info["while_loops"]:
        fixed = None
    info["fixed_bytes"] = fixed
    return info


def format_how(d):
    parts = []
    if d["pickle_io"]:
        parts.append(f"pickle_io × {d['pickle_io']} (=pickle_16, 2 bytes)")
    if d["pickle_32"]:
        parts.append(f"pickle_32 × {d['pickle_32']} (4 bytes)")
    if d["pickle_16"]:
        parts.append(f"pickle_16 × {d['pickle_16']} (2 bytes)")
    if d["pickle_8"]:
        parts.append(f"pickle_8 × {d['pickle_8']} (1 byte)")
    if d["pickle_f"]:
        parts.append(f"pickle_f × {d['pickle_f']} (assumed 4 bytes)")
    if d["dst_plusplus"]:
        parts.append(f"*dst++ = × {d['dst_plusplus']} (1 byte)")
    if d["dst_preinc"]:
        parts.append(f"*(++dst) = × {d['dst_preinc']} (1 byte)")
    if d["dst_plain"]:
        parts.append(f"*dst = × {d['dst_plain']} (1 byte)")
    if d["memcpy"]:
        parts.append(f"memcpy × {d['memcpy']} (variable)")
    if d["for_loops"]:
        parts.append(f"for loops × {len(d['for_loops'])} (variable)")
    if d["while_loops"]:
        parts.append(f"while loops × {len(d['while_loops'])} (variable)")
    return " + ".join(parts) if parts else "no pickle calls"


def main():
    results = []
    for op_id, (enum_name, base) in enumerate(OPS):
        row = {"id": op_id, "enum": enum_name, "base": base}
        for version in ("bees-0.7.1", "develop"):
            text = read_source(version, base)
            if text is None:
                row[version] = {"missing": True}
                continue
            body = extract_pickle(text)
            if body is None:
                d = analyze_pickle("", text)
                d["no_pickle_func"] = True
                row[version] = d
                continue
            row[version] = analyze_pickle(body, text)
        results.append(row)

    os.makedirs(OUT_DIR, exist_ok=True)
    with open(os.path.join(OUT_DIR, "pickle_analysis.json"), "w") as f:
        json.dump(results, f, indent=2)

    for r in results:
        print(f"\n=== ID {r['id']:2d} {r['enum']} ({r['base']}) ===")
        for v in ("bees-0.7.1", "develop"):
            d = r.get(v, {})
            if d.get("missing"):
                print(f"  {v}: FILE MISSING")
            elif d.get("no_pickle_func"):
                print(
                    f"  {v}: NO_PICKLE_FUNC  pickle_null={d.get('pickle_null')} "
                    f"bytes=0"
                )
            else:
                how = format_how(d)
                print(f"  {v}: {d['fixed_bytes']} bytes ({how})")


if __name__ == "__main__":
    main()
