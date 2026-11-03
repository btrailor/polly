"""Duplication checker for the Loom scene dispatcher.

Checks generated scene text for:
1. Exact sentence duplication across scenes (normalised for character name swaps)
2. Near-duplicate openings across scenes (first 100 chars, normalised)
3. Intra-scene self-repetition (paragraph and sentence level)
"""

import re


def check_for_duplication(new_text: str, prior_scenes: list) -> tuple:
    """Check for duplicated sentences and near-duplicate openings against prior scenes.

    Normalises character names and pronouns so that name-swapped duplicates
    (e.g. "Cael's throat" vs "Sestet's throat") are detected.

    Returns (exact_duplicates, near_duplicate_openings).
    """
    # Strip frontmatter from new text
    body = re.sub(r'^---\n.*?\n---\n', '', new_text, flags=re.DOTALL)

    # Extract and normalise sentences from the new scene
    new_sentences = set()
    for sent in re.findall(r'[A-Z][^.!?\n]{10,}[.!?]', body):
        # Strip trailing punctuation so normalisation matches the split-based
        # approach used for prior scenes (which also strips punctuation).
        normalized = re.sub(r'[.!?]+$', '', sent.strip().lower())
        normalized = re.sub(r'\s+', ' ', normalized).strip()
        normalized = re.sub(r'\b(her|his|she|he|sestet|cael|vera)\b', 'PRONOUN', normalized)
        new_sentences.add((normalized, sent))

    exact_duplicates = []
    for scene in prior_scenes:
        prior_body = re.sub(r'^---\n.*?\n---\n', '', scene.get("body", ""), flags=re.DOTALL)
        prior_sentences = set()
        for sent in re.split(r'[.!?]', prior_body):
            sent = sent.strip()
            if len(sent) > 15:
                normalized = re.sub(r'\s+', ' ', sent.lower()).strip()
                normalized = re.sub(r'\b(her|his|she|he|sestet|cael|vera)\b', 'PRONOUN', normalized)
                prior_sentences.add(normalized)

        for norm, original in new_sentences:
            if norm in prior_sentences:
                exact_duplicates.append(original)

    # Check opening near-duplicates (first 100 chars, normalised)
    near_duplicate_openings = []
    new_paras = [p.strip() for p in body.split("\n\n") if p.strip()]
    new_opening = new_paras[0][:100] if new_paras else ""
    new_opening_norm = re.sub(r'\b(her|his|she|he|sestet|cael|vera)\b', 'PRONOUN',
                              re.sub(r'[^\w\s]', '', new_opening.lower()).strip())
    for scene in prior_scenes:
        prior_body = re.sub(r'^---\n.*?\n---\n', '', scene.get("body", ""), flags=re.DOTALL)
        prior_paras = [p.strip() for p in prior_body.split("\n\n") if p.strip()]
        prior_opening = prior_paras[0][:100] if prior_paras else ""
        prior_opening_norm = re.sub(r'\b(her|his|she|he|sestet|cael|vera)\b', 'PRONOUN',
                                    re.sub(r'[^\w\s]', '', prior_opening.lower()).strip())
        if new_opening_norm and prior_opening_norm and new_opening_norm == prior_opening_norm:
            near_duplicate_openings.append(f"Opening matches Scene {scene.get('scene_num', '?')}")

    return exact_duplicates, near_duplicate_openings


def check_intra_scene_repetition(text: str) -> list[str]:
    """Detect self-repetition within a single scene.

    Catches the failure mode where the generation model loops: repeating
    paragraphs, rearranging the same sentences, or reusing distinctive
    phrases multiple times within one scene.

    Returns a list of issue descriptions. Empty list = clean.
    """
    body = re.sub(r'^---\n.*?\n---\n', '', text, flags=re.DOTALL).strip()
    issues = []

    # 1. Paragraph-level repetition: split into paragraphs, normalise, find duplicates.
    paragraphs = [p.strip() for p in body.split("\n\n") if p.strip() and len(p.strip()) > 40]
    seen_paras: dict[str, int] = {}  # normalised -> first index
    for i, para in enumerate(paragraphs):
        # Normalise: lowercase, collapse whitespace, strip punctuation.
        norm = re.sub(r'[^a-z0-9\s]', '', para.lower())
        norm = re.sub(r'\s+', ' ', norm).strip()
        # Truncate to first 150 chars for robustness (paragraphs may vary slightly at end).
        norm_key = norm[:150]
        if norm_key in seen_paras:
            issues.append(
                f"Paragraph {i+1} is a near-duplicate of paragraph {seen_paras[norm_key]+1}: \"{para[:80]}...\""
            )
        else:
            seen_paras[norm_key] = i

    # 2. Sentence-level repetition: find sentences that appear 3+ times.
    sentences = []
    for sent in re.findall(r'[A-Z][^.!?\n]{15,}[.!?]', body):
        norm = re.sub(r'[.!?]+$', '', sent.strip().lower())
        norm = re.sub(r'\s+', ' ', norm).strip()
        sentences.append((norm, sent))
    sentence_counts: dict[str, list[int]] = {}  # normalised -> list of indices
    for i, (norm, _) in enumerate(sentences):
        if norm not in sentence_counts:
            sentence_counts[norm] = []
        sentence_counts[norm].append(i)
    for norm, indices in sentence_counts.items():
        if len(indices) >= 3:
            original = sentences[indices[0]][1]
            issues.append(
                f"Sentence repeated {len(indices)} times: \"{original[:80]}...\""
            )
        elif len(indices) == 2:
            # Only flag exact sentence duplicates if they're long enough to be distinctive.
            original = sentences[indices[0]][1]
            if len(original.split()) >= 12:
                issues.append(
                    f"Duplicate sentence: \"{original[:80]}...\""
                )

    # 3. Distinctive phrase repetition: find 6+ word phrases that appear 3+ times.
    words = re.findall(r'\b\w+\b', body.lower())
    phrase_counts: dict[str, int] = {}
    for i in range(len(words) - 6):
        phrase = ' '.join(words[i:i+6])
        phrase_counts[phrase] = phrase_counts.get(phrase, 0) + 1
    repeated_phrases = [(p, c) for p, c in phrase_counts.items() if c >= 3]
    # Sort by count descending, report top 5.
    repeated_phrases.sort(key=lambda x: -x[1])
    for phrase, count in repeated_phrases[:5]:
        issues.append(
            f"Phrase repeated {count} times: \"{phrase}\""
        )

    return issues