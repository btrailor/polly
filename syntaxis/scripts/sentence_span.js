// Extract the sentence containing a match, for a correction to quote.
//
// WHY A SEPARATE FILE
//
// The plugin needs the offending sentence (the inbox format says "Quote
// the offending sentence"), and so does the test that exercises the
// delivery wire. Two copies would drift, and a drift here means the
// corrections the Lexicographer triages quote the wrong text.
//
// THE BUG THIS FIXES (measured 2026-11-04)
//
// The first version computed the sentence end as an offset INTO the
// text after the match, then used it as an offset FROM the match:
//
//   const endRel = after.search(/[.!?](\s|$|\n)/);   // 0 for "angrily."
//   text.slice(start, idx + endRel + 1)               // text[4..5] -> "She s"
//
// Two errors compounding. The offset was relative to `after` but used
// relative to `idx`. And the end search started at the match's END,
// which is often only a character or two before the sentence's period --
// so it found that period and stopped there, yielding a fragment.
//
// The end of the sentence must be searched from the match's END but
// measured in the ORIGINAL text's coordinates.
//
// Usage:
//   const { sentenceAround } = require('./sentence_span');
//   sentenceAround(text, matchIndex, matchLength) -> string | undefined

'use strict';

/**
 * The sentence containing text[idx .. idx+len).
 *
 * @param {string} text
 * @param {number} idx    index of the match start
 * @param {number} len    length of the match
 * @returns {string|undefined} the sentence, whitespace-normalised
 */
function sentenceAround(text, idx, len) {
  if (typeof text !== 'string' || !text) return undefined;
  if (typeof idx !== 'number' || idx < 0 || idx >= text.length) return undefined;

  // The sentence START: the last sentence terminator before the match.
  const before = text.slice(0, idx);
  const startRel = Math.max(
    before.lastIndexOf('. '), before.lastIndexOf('? '), before.lastIndexOf('! '),
    before.lastIndexOf('\n'));
  const start = startRel === -1 ? 0 : startRel + 1;

  // The sentence END: the first terminator AT OR AFTER the match ends.
  //
  // The search starts at idx+len (the match's end) so the match's own
  // trailing punctuation is not mistaken for the sentence's, and the
  // result is measured in the ORIGINAL text's coordinates -- not as an
  // offset into the remainder.
  const after = text.slice(idx + len);
  const endRel = after.search(/[.!?](\s|$|\n)/);
  const end = endRel === -1 ? text.length : idx + len + endRel + 1;

  const s = text.slice(start, end).replace(/\s+/g, ' ').trim();
  return s || undefined;
}

/**
 * The matched span plus the sentence it sits in.
 *
 * @param {any} check a declared check (needs .pattern and .flags)
 * @param {string} text
 * @returns {string|undefined}
 */
function quoteFor(check, text) {
  if (!check || !check.pattern || typeof text !== 'string') return undefined;
  let re;
  try {
    const flags = check.flags || 'g';
    re = new RegExp(check.pattern, flags.includes('g') ? flags : flags + 'g');
  } catch {
    return undefined;
  }
  const m = re.exec(text);
  if (!m || !m[0]) return undefined;
  const sentence = sentenceAround(text, m.index, m[0].length);
  // The sentence is preferred; the bare span is the fallback.
  return sentence || m[0];
}

module.exports = { sentenceAround, quoteFor };
