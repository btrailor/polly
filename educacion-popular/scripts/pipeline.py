#!/usr/bin/env python3
"""educacion-popular Spanish -> English translation pipeline."""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
import unicodedata
import urllib.error
import urllib.request
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
GLOSSARY_PATH = PROJECT_ROOT / "glossary" / "glossary.json"

OLLAMA_BASE = "https://ollama.com/v1"
SPEED_MODEL = "minimax-m3.1-flash"
QUALITY_MODEL = "glm-5.2"
# Repair and other mechanical passes: gemma4:31b was the only model that
# reliably finished a full scanned page (3/3) without exhausting its
# token budget on reasoning and returning an empty response.
REPAIR_MODEL = "gemma4:31b"

SPANISH_STOPWORDS = {
    "de", "la", "el", "que", "en", "y", "los", "las", "un", "una",
    "para", "con", "por", "se", "su", "al", "es", "del", "son", "como",
    "mas", "pero",
}


def eprint(*args, **kwargs):
    print(*args, file=sys.stderr, **kwargs)


def strip_accents(text):
    """Remove diacritics so Spanish matching survives accent restoration.

    The glossary stores unaccented Spanish keys while repaired source text is
    fully accented, so a plain substring match silently misses most terms.
    """
    return "".join(
        ch for ch in unicodedata.normalize("NFD", text)
        if unicodedata.category(ch) != "Mn"
    )


def norm_match(needle, haystack, allow_plural=True):
    """Case- and accent-insensitive WHOLE-WORD match.

    A plain substring test makes "formacion" match inside "informacion",
    "participacion" inside "desparticipacion", and "grupo" inside
    "agrupacion". Those false hits produced QA violations on translations
    that were correct. Matching on word boundaries avoids them.

    Spanish plurals are allowed on the final word in EITHER side: the source
    says "grupos" while the glossary key is "grupo", and the English
    translation says "groups" while the locked rendering is "group".

    Multi-word renderings that end in a preposition ("in keeping with") do
    not take a plural suffix, so allow_plural is switched off for those.
    """
    n = strip_accents(needle).lower()
    h = strip_accents(haystack).lower()
    if not n:
        return False
    suffix = r"(?:s|es)?" if allow_plural else ""
    pattern = (
        r"(?<![\w])" + re.escape(n).replace(r"\ ", r"\s+") + suffix + r"(?![\w])"
    )
    return re.search(pattern, h) is not None


def acceptable_english(en, entry, translation):
    """Is the translation's rendering of this term acceptable?

    A locked term may list "alternates": other English renderings that are
    equally correct when the source used the word in a different grammatical
    form ("participacion" -> "participation" or "participating"). Without
    that, the QA gate flags correct translations as drift.
    """
    if isinstance(entry, dict):
        canonical = entry.get("canonical", "")
        alternates = list(entry.get("alternates", []) or [])
        # "any_of" renderings are acceptable in specific contexts, where the
        # locked noun does not carry its everyday sense.
        alternates += list(entry.get("any_of", []) or [])
    else:
        canonical = entry
        alternates = []

    for candidate in [canonical] + list(alternates):
        if not candidate:
            continue
        # A rendering ending in a preposition ("in keeping with") cannot
        # take a plural suffix, so try the exact form as well.
        if norm_match(candidate, translation):
            return True
        if candidate.lower().split()[-1] in ("with", "of", "in", "for", "to", "and"):
            if norm_match(candidate, translation, allow_plural=False):
                return True
        # A locked definite phrase need not keep its article: "the
        # organization" is satisfied by "organization".
        stripped = re.sub(r"^(the|a|an)\s+", "", candidate, flags=re.IGNORECASE)
        if stripped != candidate and norm_match(stripped, translation):
            return True
    return False


def glossary_terms_in(text, terms):
    """Return {es: en} for every glossary term present in text."""
    return {
        es: en
        for es, en in terms.items()
        if norm_match(es, text)
    }


def load_glossary():
    with open(GLOSSARY_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def api_call(base, key, model, messages, max_tokens=2000, temperature=0.1, json_mode=False, timeout=180):
    url = base.rstrip("/") + "/chat/completions"
    body = {
        "model": model,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
    }
    if json_mode:
        body["response_format"] = {"type": "json_object"}
    encoded = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=encoded,
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer " + key,
        },
    )
    last_err = None
    for attempt in range(2):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = json.loads(r.read())
            choice = data["choices"][0]
            finish = choice.get("finish_reason")
            content = (choice.get("message") or {}).get("content") or ""
            if finish == "length":
                # The model hit the token ceiling; the answer is incomplete.
                # Retry with the same budget, and surface it rather than
                # silently returning a truncated or empty result.
                last_err = RuntimeError(
                    f"response truncated at max_tokens={max_tokens} for {model}"
                )
                if attempt == 0:
                    eprint(f"API retry in {2 ** attempt}s: {last_err}")
                    time.sleep(2 ** attempt)
                    continue
                raise last_err
            if not content.strip():
                last_err = RuntimeError(f"empty response from {model} (finish_reason={finish})")
                if attempt == 0:
                    eprint(f"API retry in {2 ** attempt}s: {last_err}")
                    time.sleep(2 ** attempt)
                    continue
                raise last_err
            return content
        except urllib.error.HTTPError as e:
            if e.code in (401, 402, 429):
                raise RuntimeError(f"API {e.code} for {model} at {base}: {e.reason}") from e
            last_err = e
        except Exception as e:
            last_err = e
        if attempt == 0:
            wait = 2 ** attempt
            eprint(f"API retry in {wait}s: {last_err}")
            time.sleep(wait)
    raise RuntimeError(f"API call failed after retries: {last_err}")


def stage_summary(stage, ok, detail=""):
    status = "ok" if ok else "fail"
    line = f"{stage}: {status}"
    if detail:
        line += f" ({detail})"
    eprint(line)
    return line


def read_input_text(path):
    if path == "-":
        return sys.stdin.read()
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def write_file(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)


def cmd_repair(args):
    try:
        text = read_input_text(args.input)
        key = os.environ.get("OLLAMA_PRO_API_KEY")
        if not key:
            raise RuntimeError("OLLAMA_PRO_API_KEY not set")
        prompt = (
            "You are repairing Spanish text extracted by iPhone OCR. "
            "Restore dropped diacritics/accent marks, rejoin words split across line breaks "
            "(for example 'parci-\\npa' -> 'parcialpa'), fix obvious scan artifacts, "
            "and normalize whitespace. Drop stray text that belongs to an "
            "illustration (captions, lettering, fragments of artwork). "
            "Do NOT translate, summarize, or paraphrase. "
            "Do NOT add or remove sentences. Output ONLY the repaired Spanish text, nothing else.\n\n"
            + text
        )
        repaired = api_call(
            OLLAMA_BASE,
            key,
            REPAIR_MODEL,
            [
                {"role": "system", "content": "Output only repaired Spanish text."},
                {"role": "user", "content": prompt},
            ],
            max_tokens=12000,
            temperature=0.1,
        )
        repaired = repaired.strip()
        out_path = PROJECT_ROOT / "pages" / args.book / f"{args.page_id}.es.txt"
        write_file(out_path, repaired)
        print(repaired)
        stage_summary("repair", True, f"wrote {out_path}")
        return True
    except Exception as e:
        stage_summary("repair", False, str(e))
        return False


NUMBERED_HEADING_RE = re.compile(r"^(\d{1,3})[.)]\s+([A-ZÁÉÍÓÚÜÑ][A-ZÁÉÍÓÚÜÑ\s\'\-]{2,})$")
# "I. OBJETIVO:", "II MATERIAL:", "III. DESARROLLO:" - the book's own
# section markers. The repair pass may drop the period, so the separator is
# permissive.
ROMAN_SECTION_RE = re.compile(
    r"^(?:I{1,3}V?|IV|VI{0,3})[\s\.,;:\-–—\|]{0,3}\s*"
    r"(OBJETIVO|OBJETIVOS|DESARROLLO|MATERIAL(?:ES)?|RECOMENDACIONES|"
    r"VARIACIONES|CUANDO SE UTILIZA|UTILIZACI[ÓO]N|DISCUSI[ÓO]N|"
    r"EJEMPLO|NOTA|INTRODUCCI[ÓO]N|ANEXO|PARTICIPANTES)\b",
    re.IGNORECASE | re.UNICODE,
)
TECHNIQUE_HEADING_RE = re.compile(
    r"^(T[ÉE]CNICAS?|T[ÉE]CNICA)\s+(\d{1,3})\s*[:.-]?\s*(.*)$", re.IGNORECASE | re.UNICODE
)


def is_heading(line, standalone=False):
    """True only for explicit heading shapes.

    Deliberately strict: in scanned prose every soft-wrapped line lacks
    terminal punctuation, so a lenient rule would classify body text as
    headings and prevent paragraphs from being rejoined.

    `standalone` means the line is the only line of its paragraph, which is
    the only situation where "short line without terminal punctuation" is
    reasonable evidence of a heading.
    """
    stripped = line.strip()
    if not stripped or len(stripped) > 120:
        return False

    # "1. DINAMICA DE GRUPOS" / "2. TITLE CASE HEADING" - numbered, upper-case word
    if NUMBERED_HEADING_RE.match(stripped):
        return True

    # "TECNICA 3: Title" / "TÉCNICA 3"
    if TECHNIQUE_HEADING_RE.match(stripped):
        return True

    # ALL CAPS standalone label
    letters = [c for c in stripped if c.isalpha()]
    if letters and all(c.isupper() for c in letters):
        return True

    # Short line without terminal punctuation: a heading only when it stands
    # alone as its own paragraph.
    if standalone and len(stripped) <= 70 and not stripped.endswith(
        (".", "?", "!", ":", ",", ";")
    ):
        return True

    return False


def detect_kind(line, standalone=False):
    """Classify a logical unit as heading, list, or body."""
    stripped = line.strip()

    # Bullet markers are always list items. The book uses "-", "*", "•" and
    # the em dash "—".
    if re.match(r"^[-*•—–]\s", stripped):
        return "list"

    # Numbered marker: heading when the word after it is capitalised
    # ("1. DINAMICA DE GRUPOS"), list item when it is lower case ("1. first").
    m = re.match(r"^(\d{1,3})[.)]\s+(\S.*)$", stripped)
    if m:
        rest = m.group(2)
        if re.match(r"^[A-ZÁÉÍÓÚÜÑ][A-ZÁÉÍÓÚÜÑ\s\'\-]{2,}$", rest):
            return "heading"
        if rest[:1].isupper():
            return "heading"
        return "list"

    # "TECNICA 3" style is always a heading.
    if TECHNIQUE_HEADING_RE.match(stripped):
        return "heading"

    # The book's own section markers: "I. OBJETIVO:", "II MATERIAL:" ... The
    # repair pass can drop the period, so allow any separator.
    if ROMAN_SECTION_RE.match(stripped):
        return "heading"

    if re.match(r"^[a-z]\)\s", stripped, re.IGNORECASE):
        return "list"
    if re.match(r"^\(?[ivx]+\)?\s", stripped, re.IGNORECASE):
        return "list"

    if is_heading(stripped, standalone=standalone):
        return "heading"
    return "body"


def segment_text(text):
    paragraphs = text.split("\n\n")
    segments = []
    seg_num = 1
    current_group = None

    for para in paragraphs:
        para = para.strip()
        if not para:
            continue
        # split lines, keep within paragraph
        lines = [ln.strip() for ln in para.splitlines()]
        # de-hyphenate inside paragraph
        merged_lines = []
        for ln in lines:
            ln = ln.rstrip()
            if merged_lines and merged_lines[-1].endswith("-"):
                merged_lines[-1] = merged_lines[-1][:-1] + ln.lstrip()
            else:
                merged_lines.append(ln)

        # Rejoin soft-wrapped lines into whole paragraphs.
        #
        # A physical line is a hard boundary only when it is a list item or an
        # unambiguous heading (ALL CAPS, numbered heading, "TECNICA N"). Every
        # other line continues the previous one, so a paragraph never splits
        # mid-sentence. A line whose predecessor ends a sentence also starts a
        # new unit.
        logical_units = []
        for ln in merged_lines:
            if not ln:
                continue
            kind = detect_kind(ln, standalone=False)
            if kind in ("list", "heading") or not logical_units:
                logical_units.append(ln)
                continue
            prev = logical_units[-1]
            prev_kind = detect_kind(prev, standalone=False)
            ends_sentence = prev.rstrip().endswith((".", "!", "?"))
            if prev_kind == "body" and not ends_sentence:
                logical_units[-1] = prev.rstrip() + " " + ln.lstrip()
            else:
                logical_units.append(ln)

        for ln in logical_units:
            kind = detect_kind(ln, standalone=True)
            seg_id = f"seg-{seg_num:03d}"
            seg_num += 1
            title = None
            if kind == "heading":
                m = re.match(r"^(T[ÉE]CNICA|TECNICA)\s+(\d+):?\s*(.*)", ln, re.IGNORECASE | re.UNICODE)
                if m:
                    title = m.group(3).strip() or f"Technique {m.group(2)}"
                if TECHNIQUE_HEADING_RE.match(ln) or NUMBERED_HEADING_RE.match(ln):
                    current_group = seg_id
            entry = {
                "id": seg_id,
                "kind": kind,
                "title": title,
                "group": current_group,
                "source": ln,
            }
            segments.append(entry)
    return segments


def cmd_segment(args):
    try:
        text = read_input_text(args.input)
        segments = segment_text(text)
        out_path = PROJECT_ROOT / "pages" / args.book / f"{args.page_id}.segments.json"
        write_file(out_path, json.dumps(segments, ensure_ascii=False, indent=2))
        stage_summary("segment", True, f"{len(segments)} segments -> {out_path}")
        return True
    except Exception as e:
        stage_summary("segment", False, str(e))
        return False


def extract_json_array(text):
    """Extract the outermost JSON array from text using bracket matching."""
    text = text.strip()
    # strip markdown fences
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\n", "", text)
        text = re.sub(r"\n```\s*$", "", text)
        text = text.strip()
    # find outermost '[' ... ']'
    start = text.find("[")
    if start == -1:
        return None
    depth = 0
    for i in range(start, len(text)):
        if text[i] == "[" and (i == 0 or text[i - 1] != "\\"):
            depth += 1
        elif text[i] == "]" and (i == 0 or text[i - 1] != "\\"):
            depth -= 1
            if depth == 0:
                try:
                    return json.loads(text[start:i + 1])
                except json.JSONDecodeError:
                    return None
    return None


def extract_json_object(text):
    """Extract the outermost JSON object from text using brace matching."""
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\n", "", text)
        text = re.sub(r"\n```\s*$", "", text)
        text = text.strip()
    start = text.find("{")
    if start == -1:
        return None
    depth = 0
    for i in range(start, len(text)):
        if text[i] == "{" and (i == 0 or text[i - 1] != "\\"):
            depth += 1
        elif text[i] == "}" and (i == 0 or text[i - 1] != "\\"):
            depth -= 1
            if depth == 0:
                try:
                    return json.loads(text[start:i + 1])
                except json.JSONDecodeError:
                    return None
    return None


def translate_batch(base, key, model, segments, glossary_terms, fast=False, dry_run=False):
    """Translate a batch of segments using glossary lock. Returns list of dicts."""
    if dry_run:
        return [{"id": s["id"], "translation": "DRY-RUN", "glossary_hits": []} for s in segments]

    # build prompt
    lock_lines = []
    for es, en in sorted(glossary_terms.items()):
        if isinstance(en, dict):
            canonical = en.get("canonical", "")
            alternates = ", ".join(en.get("alternates", []) or [])
            line = f"- {es} -> {canonical}"
            if alternates:
                line += f" (also acceptable: {alternates})"
        else:
            line = f"- {es} -> {en}"
        lock_lines.append(line)
    lock_block = "\n".join(lock_lines)
    system = (
        "You are a professional translator of Spanish pedagogical literature "
        "(Latin American popular education / participatory methods) into natural English. "
        "Do not calque Spanish syntax. Use precise participatory-education terminology. "
        "Output only the translations in the requested JSON format, with no commentary.\n\n"
        "Use these canonical renderings verbatim; do not re-translate them differently:\n"
        + lock_block
    )
    items = []
    for s in segments:
        items.append({"id": s["id"], "text": s["source"]})
    user = (
        "Translate each of the following Spanish segments into English. "
        "Return a JSON array of objects with keys 'id' and 'translation'. "
        "Preserve the exact ids and order. Do not include any other text.\n\n"
        + json.dumps(items, ensure_ascii=False, indent=2)
    )
    try:
        content = api_call(
            base,
            key,
            model,
            [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            max_tokens=4000,
            temperature=0.1,
            json_mode=True,
        )
    except Exception as e:
        raise RuntimeError(f"Batch API failed: {e}") from e

    arr = extract_json_array(content)
    if arr is None:
        # Retry once with stricter instruction
        user2 = user + "\n\nCRITICAL: Return ONLY a valid JSON array. No markdown, no prose."
        try:
            content2 = api_call(
                base, key, model,
                [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user2},
                ],
                max_tokens=4000, temperature=0.1, json_mode=True,
            )
        except Exception as e:
            raise RuntimeError(f"Batch retry API failed: {e}") from e
        arr = extract_json_array(content2)
    if arr is None:
        # fall back to individual translation
        eprint("Batch JSON parse failed; falling back to individual segment translation.")
        arr = []
        for s in segments:
            try:
                seg_terms = glossary_terms_in(s["source"], glossary_terms)
                lock_lines2 = []
                for es, en in sorted(seg_terms.items()):
                    if isinstance(en, dict):
                        canonical = en.get("canonical", "")
                        alternates = ", ".join(en.get("alternates", []) or [])
                        line = f"- {es} -> {canonical}"
                        if alternates:
                            line += f" (also acceptable: {alternates})"
                    else:
                        line = f"- {es} -> {en}"
                    lock_lines2.append(line)
                system2 = (
                    "You are a professional translator of Spanish pedagogical literature "
                    "into natural English. Use precise participatory-education terminology. "
                    "Output only the translation.\n\n"
                    "Use these canonical renderings verbatim:\n" + "\n".join(lock_lines2)
                    if lock_lines2 else
                    "You are a professional translator of Spanish pedagogical literature "
                    "into natural English. Use precise participatory-education terminology. "
                    "Output only the translation."
                )
                t = api_call(
                    base, key, model,
                    [
                        {"role": "system", "content": system2},
                        {"role": "user", "content": f"Translate this Spanish text to English:\n\n{s['source']}"},
                    ],
                    max_tokens=2000, temperature=0.1,
                )
                arr.append({"id": s["id"], "translation": t.strip()})
            except Exception as e2:
                eprint(f"Individual translation failed for {s['id']}: {e2}")
                arr.append({"id": s["id"], "translation": "", "error": str(e2)})
    return arr


def cmd_translate(args):
    try:
        glossary = load_glossary()
        all_terms = {}
        all_terms.update(glossary.get("core_terms", {}))
        all_terms.update(glossary.get("proper_nouns", {}))

        if args.input == "-":
            segments = json.load(sys.stdin)
        else:
            with open(args.input, "r", encoding="utf-8") as f:
                segments = json.load(f)

        out_path = PROJECT_ROOT / "output" / args.book / f"{args.page_id}.en.json"
        existing = {}
        if args.resume and out_path.exists():
            with open(out_path, "r", encoding="utf-8") as f:
                existing = {s["id"]: s for s in json.load(f)}

        base = OLLAMA_BASE
        key = os.environ.get("OLLAMA_PRO_API_KEY")
        if not key:
            raise RuntimeError("OLLAMA_PRO_API_KEY not set")
        model = SPEED_MODEL if args.fast else QUALITY_MODEL

        results = []
        # batch 3-6 segments
        batch_size = 4
        i = 0
        while i < len(segments):
            batch = []
            while len(batch) < batch_size and i + len(batch) < len(segments):
                s = segments[i + len(batch)]
                if args.resume and s["id"] in existing and existing[s["id"]].get("translation"):
                    results.append(existing[s["id"]])
                else:
                    batch.append(s)
            i += batch_size
            if not batch:
                continue

            # determine glossary terms present in this batch
            batch_text = "\n".join(s["source"] for s in batch)
            present_terms = glossary_terms_in(batch_text, all_terms)

            if args.dry_run:
                eprint(f"[dry-run] batch ids: {[s['id'] for s in batch]}")
                eprint(f"[dry-run] glossary lock terms: {len(present_terms)}")
                for s in batch:
                    results.append({
                        "id": s["id"],
                        "kind": s.get("kind"),
                        "title": s.get("title"),
                        "source": s["source"],
                        "translation": "DRY-RUN",
                        "glossary_hits": sorted(glossary_terms_in(s["source"], present_terms)),
                    })
                continue

            try:
                translations = translate_batch(base, key, model, batch, present_terms, fast=args.fast)
            except Exception as e:
                eprint(f"Batch translation failed: {e}; falling back to individual.")
                translations = translate_batch(base, key, model, batch, present_terms, fast=args.fast, dry_run=False)
                # If still failed, mark errors
                if not translations:
                    translations = [{"id": s["id"], "translation": "", "error": str(e)} for s in batch]

            # merge with source metadata and glossary hits
            trans_by_id = {t["id"]: t for t in translations}
            for s in batch:
                t = trans_by_id.get(s["id"], {"translation": "", "error": "missing from batch response"})
                hits = sorted(glossary_terms_in(s["source"], present_terms))
                results.append({
                    "id": s["id"],
                    "kind": s.get("kind"),
                    "title": s.get("title"),
                    "source": s["source"],
                    "translation": t.get("translation", ""),
                    "error": t.get("error"),
                    "glossary_hits": hits,
                })

        # sort results by id to preserve order
        results.sort(key=lambda x: x["id"])
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        stage_summary("translate", True, f"wrote {out_path}")
        return True
    except Exception as e:
        stage_summary("translate", False, str(e))
        return False


def cmd_qa(args):
    try:
        glossary = load_glossary()
        core = glossary.get("core_terms", {})

        with open(args.input, "r", encoding="utf-8") as f:
            segments = json.load(f)

        violations = []
        residue_flags = []
        empty_flags = []
        length_flags = []

        for seg in segments:
            sid = seg["id"]
            kind = seg.get("kind", "body")
            source = seg.get("source", "")
            translation = seg.get("translation", "")
            if not translation or not translation.strip():
                empty_flags.append(sid)
                continue

            # glossary adherence (accent-insensitive: glossary keys are unaccented,
            # repaired source text is fully accented)
            for es, en in core.items():
                if norm_match(es, source):
                    # Whole-word match on the English side too: a plain
                    # substring test would accept "group" inside "gatherings".
                    # A term may list acceptable alternates.
                    if not acceptable_english(en, en, translation):
                        label = en if isinstance(en, str) else en.get("canonical", "")
                        violations.append((sid, es, label, translation))

            # spanish residue
            words = set(re.findall(r"[a-zA-ZáéíóúüñÁÉÍÓÚÜÑ]+", translation.lower()))
            hits = words & SPANISH_STOPWORDS
            if len(hits) >= 3:
                residue_flags.append((sid, sorted(hits)))

            # Length sanity, for prose only. A heading is legitimately
            # shorter than its Spanish original - "UTILIZACION:" (12) becomes
            # "USE:" (4) - so the ratio test would flag correct output.
            src_len = len(source)
            tr_len = len(translation)
            if src_len > 0 and kind in ("body", "list") and src_len >= 40:
                ratio = tr_len / src_len
                if ratio < 0.4 or ratio > 2.0:
                    length_flags.append((sid, f"{ratio:.2f}"))

        # Structure parity: the translated output must contain the same
        # segments, in the same order, as the source segmentation. Look for
        # the sibling segments file next to the translated output.
        struct_ok = True
        struct_detail = "not checked (no source segments file found)"
        src_ids = []
        m = re.search(r"/([^/]+)\.en\.json$", args.input)
        if m:
            page_id_guess = m.group(1)
            cand = PROJECT_ROOT / "pages" / args.book / f"{page_id_guess}.segments.json"
            if cand.exists():
                try:
                    with open(cand, "r", encoding="utf-8") as f:
                        src_ids = [s["id"] for s in json.load(f)]
                except Exception:
                    src_ids = []
        out_ids = [s.get("id") for s in segments]
        if src_ids:
            if src_ids == out_ids:
                struct_detail = f"ok ({len(out_ids)} segments, ids and order match)"
            else:
                struct_ok = False
                missing = [i for i in src_ids if i not in out_ids]
                extra = [i for i in out_ids if i not in src_ids]
                struct_detail = (
                    f"mismatch: {len(out_ids)} translated vs {len(src_ids)} source; "
                    f"missing={missing} extra={extra}"
                )
        elif out_ids and out_ids != sorted(out_ids):
            struct_ok = False
            struct_detail = "mismatch: translated segment ids are out of order"

        overall = not (violations or residue_flags or empty_flags or length_flags or not struct_ok)

        lines = ["# QA Report", ""]
        lines.append(f"Overall: {'PASS' if overall else 'FAIL'}")
        lines.append("")
        lines.append(f"- Glossary adherence violations: {len(violations)}")
        for sid, es, en, tr in violations:
            lines.append(f"  - {sid}: expected '{en}' for '{es}' in translation: \"{tr[:100]}\"")
        lines.append(f"- Untranslated residue flags: {len(residue_flags)}")
        for sid, hits in residue_flags:
            lines.append(f"  - {sid}: Spanish stopwords {hits}")
        lines.append(f"- Empty/missing translations: {len(empty_flags)}")
        for sid in empty_flags:
            lines.append(f"  - {sid}")
        lines.append(f"- Length sanity flags: {len(length_flags)}")
        for sid, ratio in length_flags:
            lines.append(f"  - {sid}: ratio {ratio}")
        lines.append(f"- Structure parity: {struct_detail if struct_ok else 'MISMATCH - ' + struct_detail}")
        lines.append("")

        report = "\n".join(lines)
        # derive page_id and book from input path if not provided
        page_id = args.page_id
        book = args.book
        if not page_id:
            m = re.search(r"/([^/]+)\.en\.json$", args.input)
            if m:
                page_id = m.group(1)
        out_path = PROJECT_ROOT / "notes" / book / f"{page_id}.qa.md"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        write_file(out_path, report)
        print(report)
        stage_summary("qa", overall, f"wrote {out_path}")
        return overall
    except Exception as e:
        stage_summary("qa", False, str(e))
        return False


def cmd_emit(args):
    try:
        with open(args.input, "r", encoding="utf-8") as f:
            segments = json.load(f)

        # determine heading depth: first heading is top-level (#), subsequent headings ## etc
        heading_seen = False
        lines = []
        for seg in segments:
            kind = seg.get("kind", "body")
            translation = seg.get("translation", "").strip()
            title = seg.get("title", "")
            if kind == "heading":
                if not heading_seen:
                    prefix = "#"
                    heading_seen = True
                else:
                    prefix = "##"
                head = translation
                # The repair pass lower-cases the technique's own title.
                # Present a heading in title case rather than all lower case.
                if head and head == head.lower() and len(head) > 1:
                    head = head[0].upper() + head[1:]
                if title:
                    lines.append(f"{prefix} {head} — {title}")
                else:
                    lines.append(f"{prefix} {head}")
                lines.append("")
            elif kind == "list":
                # normalize marker to '-'
                text = re.sub(r"^[-*•]\s*", "", translation)
                text = re.sub(r"^\d+[.)]\s*", "", text)
                lines.append(f"- {text}")
            else:
                lines.append(translation)
                lines.append("")

        # remove trailing blank lines
        while lines and lines[-1] == "":
            lines.pop()
        if args.note:
            lines.append("")
            lines.append("> **Translator's note**")
            for note_line in args.note.splitlines():
                lines.append(f"> {note_line}")

        md = "\n".join(lines) + "\n"
        out_path = PROJECT_ROOT / "output" / args.book / f"{args.page_id}.en.md"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        write_file(out_path, md)
        stage_summary("emit", True, f"wrote {out_path}")
        return True
    except Exception as e:
        stage_summary("emit", False, str(e))
        return False


MAX_GLOSSARY_PROPOSALS = 25

# Words that mark a phrase as a clause fragment rather than a term.
_NOT_TERM_WORDS = {
    "se", "que", "y", "o", "pero", "como", "cuando", "donde", "porque",
    "para", "por", "con", "sin", "sobre", "entre", "desde", "hasta",
    "este", "esta", "esto", "ese", "esa", "eso", "aqui", "alli",
    "no", "si", "ya", "mas", "menos", "muy", "todo", "toda", "todos",
    "todas", "otro", "otra", "mismo", "misma", "siguiente", "anterior",
}


def is_term_like(phrase):
    """Is this Spanish phrase plausibly a term rather than a clause fragment?

    A term is a short noun phrase. Clauses contain verbs, pronouns, and
    prepositions - "origen se remonta", "los trabajos de kurt lewin en la
    década de" - which are not reusable terminology.
    """
    words = [w for w in phrase.lower().split() if w]
    if not (2 <= len(words) <= 4):
        return False
    for w in words:
        bare = w.strip(",.;:()")
        if bare in _NOT_TERM_WORDS:
            return False
        # A word ending in -ando/-iendo/-ar/-er/-ir/-ió is a verb form.
        if re.search(r"(ando|iendo|aron|ieron|aron|ió|ieron|ía|aban)$", bare):
            return False
    return True


def translate_term_batch(key, phrases, batch_size=8):
    """Translate several Spanish terms in ONE API call per batch.

    Returns {spanish: english}. Any term a batch did not answer gets its own
    call, so nothing is silently dropped.
    """
    if not phrases:
        return {}
    out = {}
    for start_i in range(0, len(phrases), batch_size):
        chunk = phrases[start_i:start_i + batch_size]
        listing = "\n".join(f"- {p}" for p in chunk)
        prompt = (
            "Translate each Spanish term from popular-education literature "
            "into its canonical English term.\n\n"
            + listing
            + "\n\nReturn a JSON object mapping each Spanish term to its "
            "English term. Output only the JSON object."
        )
        try:
            content = api_call(
                OLLAMA_BASE, key, SPEED_MODEL,
                [
                    {"role": "system", "content": "Output only a JSON object."},
                    {"role": "user", "content": prompt},
                ],
                # The model reasons before answering; give it room or it
                # truncates into an empty response.
                max_tokens=12000, temperature=0.1, json_mode=True,
            )
            obj = extract_json_object(content)
            if obj:
                for k, v in obj.items():
                    out[str(k).lower().strip()] = str(v).strip()
        except Exception as exc:  # noqa: BLE001
            eprint(f"glossary-diff: batch term lookup failed: {exc}")

    missing = [p for p in phrases if p.lower().strip() not in out]
    for phrase in missing:
        try:
            en = api_call(
                OLLAMA_BASE, key, SPEED_MODEL,
                [
                    {
                        "role": "system",
                        "content": (
                            "Translate a single Spanish term from popular-education "
                            "literature into its canonical English term. "
                            "Output only the English term, no quotes, no explanation."
                        ),
                    },
                    {"role": "user", "content": phrase},
                ],
                max_tokens=1000, temperature=0.1,
            ).strip().strip('"').strip("'")
            out[phrase.lower().strip()] = en
        except Exception as exc:  # noqa: BLE001
            eprint(f"glossary-diff: term lookup failed for {phrase!r}: {exc}")
            out[phrase.lower().strip()] = ""
    return out


def cmd_glossary_diff(args):
    try:
        glossary = load_glossary()
        locked = set(glossary.get("core_terms", {}).keys())
        locked.update(glossary.get("proper_nouns", {}).keys())

        with open(args.input, "r", encoding="utf-8") as f:
            segments = json.load(f)

        # Translate each candidate Spanish phrase on its own so the proposed
        # English rendering is a real term, not the surrounding sentence.
        candidates = {}
        for seg in segments:
            source = seg.get("source", "")
            for phrase in re.findall(r"\b([a-zA-ZáéíóúüñÁÉÍÓÚÜÑ]{3,}(?:\s+[a-zA-ZáéíóúüñÁÉÍÓÚÜÑ]{2,})+)\b", source):
                phrase = phrase.lower().strip()
                words = phrase.split()
                if not (2 <= len(words) <= 4):
                    continue
                if not is_term_like(phrase):
                    continue
                if any(norm_match(phrase, t) or norm_match(t, phrase) for t in locked):
                    continue
                candidates.setdefault(phrase, 0)
                candidates[phrase] += 1

        # Keep the most frequent candidates only: this stage is advisory.
        top = sorted(candidates.items(), key=lambda x: (-x[1], x[0]))[:MAX_GLOSSARY_PROPOSALS]

        proposals = {}
        if top:
            key = os.environ.get("OLLAMA_PRO_API_KEY")
            if key:
                translated = translate_term_batch(key, [p for p, _ in top])
                for phrase, count in top:
                    proposals[phrase] = {"count": count, "translation": translated.get(phrase, "")}
            else:
                eprint("glossary-diff: OLLAMA_PRO_API_KEY not set; emitting terms without renderings.")
                for phrase, count in top:
                    proposals[phrase] = {"count": count, "translation": ""}

        lines = ["# Glossary diff", ""]
        if proposals:
            lines.append("Proposed Spanish -> English pairs not yet in glossary.json:")
            for phrase, info in sorted(proposals.items(), key=lambda x: -x[1]["count"]):
                if info["translation"]:
                    lines.append(f"- `{phrase}` -> `{info['translation']}` (count: {info['count']})")
                else:
                    lines.append(f"- `{phrase}` -> _(untranslated)_ (count: {info['count']})")
        else:
            lines.append("No new multi-word Spanish terms detected.")
        lines.append("")
        report = "\n".join(lines)

        page_id = args.page_id
        book = args.book
        if not page_id:
            m = re.search(r"/([^/]+)\.en\.json$", args.input)
            if m:
                page_id = m.group(1)
        out_path = PROJECT_ROOT / "notes" / book / f"{page_id}.glossary-diff.md"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        write_file(out_path, report)
        print(report)
        stage_summary("glossary-diff", True, f"wrote {out_path}")
        return True
    except Exception as e:
        stage_summary("glossary-diff", False, str(e))
        return False


def cmd_ocr(args):
    """OCR a scanned PDF into per-page Spanish text.

    Uses pdftoppm to rasterise pages and tesseract with the 'spa' language
    pack to read them. Writes pages/<book>/ocr/<stem>/p-NN.txt and a
    combined .txt alongside it.
    """
    try:
        pdf_path = Path(args.input).expanduser().resolve()
        if not pdf_path.exists():
            raise RuntimeError(f"input not found: {pdf_path}")

        for tool in ("pdftoppm", "tesseract"):
            if not shutil.which(tool):
                raise RuntimeError(f"required tool missing: {tool}")

        # Verify the Spanish language pack is actually installed, otherwise
        # tesseract fails per page and leaves empty output.
        try:
            langs = subprocess.run(
                ["tesseract", "--list-langs"],
                capture_output=True, text=True, timeout=60,
            ).stdout.lower()
        except Exception as exc:  # noqa: BLE001
            raise RuntimeError(f"could not list tesseract languages: {exc}") from exc
        if "spa" not in langs:
            raise RuntimeError(
                "tesseract Spanish pack (spa) not installed; "
                "fetch spa.traineddata into the tessdata dir"
            )

        out_dir = PROJECT_ROOT / "pages" / args.book / "ocr" / pdf_path.stem
        out_dir.mkdir(parents=True, exist_ok=True)

        first = args.first or 1
        last = args.last
        pdftoppm = [
            "pdftoppm", "-r", str(args.dpi), "-jpeg",
            "-f", str(first),
        ]
        if last:
            pdftoppm += ["-l", str(last)]
        pdftoppm += [str(pdf_path), str(out_dir / "p")]

        eprint(f"rasterising {pdf_path.name} (dpi={args.dpi}) ...")
        proc = subprocess.run(pdftoppm, capture_output=True, text=True, timeout=1800)
        if proc.returncode != 0:
            raise RuntimeError(f"pdftoppm failed: {proc.stderr[:400]}")

        images = sorted(out_dir.glob("p-*.jpg"))
        if not images:
            raise RuntimeError("pdftoppm produced no images")

        done = 0
        for img in images:
            txt = img.with_suffix(".txt")
            if txt.exists() and txt.stat().st_size > 0:
                done += 1
                continue
            subprocess.run(
                ["tesseract", str(img), str(txt.with_suffix("")), "-l", "spa"],
                capture_output=True, timeout=600,
            )
            done += 1
            eprint(f"  ocr {done}/{len(images)} {img.name}")

        combined = out_dir / f"{pdf_path.stem}.txt"
        parts = []
        for txt in sorted(out_dir.glob("p-*.txt")):
            parts.append(txt.read_text(encoding="utf-8", errors="replace"))
        combined.write_text("\n\n".join(parts), encoding="utf-8")

        total_chars = len(combined.read_text(encoding="utf-8"))
        stage_summary("ocr", True, f"{done} pages -> {out_dir} ({total_chars} chars)")
        return True
    except Exception as e:
        stage_summary("ocr", False, str(e))
        return False


def cmd_render(args):
    """Run repair -> segment -> translate -> qa -> emit -> glossary-diff.

    Every inner stage reads flags from the same namespace, so fill in the ones
    a given stage may expect but the wrapper does not define.
    """
    for attr, default in (("resume", False), ("fast", False), ("dry_run", False), ("note", None)):
        if not hasattr(args, attr):
            setattr(args, attr, default)

    ok = True
    # repair
    if not cmd_repair(args):
        return False
    args.input = str(PROJECT_ROOT / "pages" / args.book / f"{args.page_id}.es.txt")
    if not cmd_segment(args):
        return False
    args.input = str(PROJECT_ROOT / "pages" / args.book / f"{args.page_id}.segments.json")
    if not cmd_translate(args):
        return False
    args.input = str(PROJECT_ROOT / "output" / args.book / f"{args.page_id}.en.json")
    if not cmd_qa(args):
        ok = False
    if not cmd_emit(args):
        return False
    if not cmd_glossary_diff(args):
        ok = False
    return ok


def build_parser():
    parser = argparse.ArgumentParser(prog="pipeline.py", description="educacion-popular translation pipeline")
    parser.add_argument("--book", default="tecnicas-participativas")
    subparsers = parser.add_subparsers(dest="command", required=True)

    p_ocr = subparsers.add_parser("ocr", help="OCR a scanned PDF into page text")
    p_ocr.add_argument("--input", required=True)
    p_ocr.add_argument("--dpi", type=int, default=200)
    p_ocr.add_argument("--first", type=int)
    p_ocr.add_argument("--last", type=int)

    p_repair = subparsers.add_parser("repair", help="OCR repair")
    p_repair.add_argument("--input", required=True)
    p_repair.add_argument("--page-id", required=True)

    p_segment = subparsers.add_parser("segment", help="segment text")
    p_segment.add_argument("--input", required=True)
    p_segment.add_argument("--page-id", required=True)

    p_translate = subparsers.add_parser("translate", help="translate segments")
    p_translate.add_argument("--input", required=True)
    p_translate.add_argument("--page-id", required=True)
    p_translate.add_argument("--fast", action="store_true")
    p_translate.add_argument("--resume", action="store_true")
    p_translate.add_argument("--dry-run", action="store_true")

    p_qa = subparsers.add_parser("qa", help="quality gate")
    p_qa.add_argument("--input", required=True)
    p_qa.add_argument("--page-id")

    p_emit = subparsers.add_parser("emit", help="assemble markdown")
    p_emit.add_argument("--input", required=True)
    p_emit.add_argument("--page-id", required=True)
    p_emit.add_argument("--note")

    p_diff = subparsers.add_parser("glossary-diff", help="propose glossary terms")
    p_diff.add_argument("--input", required=True)
    p_diff.add_argument("--page-id")

    p_render = subparsers.add_parser("render", help="run full pipeline")
    p_render.add_argument("--input", required=True)
    p_render.add_argument("--page-id", required=True)
    p_render.add_argument("--fast", action="store_true")
    p_render.add_argument("--resume", action="store_true")
    p_render.add_argument("--note")

    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "ocr":
        return 0 if cmd_ocr(args) else 1
    if args.command == "repair":
        return 0 if cmd_repair(args) else 1
    if args.command == "segment":
        return 0 if cmd_segment(args) else 1
    if args.command == "translate":
        return 0 if cmd_translate(args) else 1
    if args.command == "qa":
        return 0 if cmd_qa(args) else 1
    if args.command == "emit":
        return 0 if cmd_emit(args) else 1
    if args.command == "glossary-diff":
        return 0 if cmd_glossary_diff(args) else 1
    if args.command == "render":
        return 0 if cmd_render(args) else 1
    return 1


if __name__ == "__main__":
    sys.exit(main())
