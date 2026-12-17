#!/usr/bin/env node
'use strict';

/**
 * Generate a candidate check for a rule that needs one, and validate it.
 *
 * WHY THIS EXISTS
 *
 * The fold-back flow's triage produces four verdicts, and one of them is
 * `fix-detection`: the pack ALREADY states the rule, but nothing caught
 * it. The flow's proposal says "a CHECK is needed" -- and then stops.
 * That is a dead end: the person reading the proposal has to invent the
 * check from nothing, and 23 of the pack's 38 rules have no check and
 * no `notCheckable` note (measured 2026-11-05), so this is the common
 * case, not an edge case.
 *
 * What it does:
 *
 *   1. Derive CANDIDATE patterns for a rule from the rule's own text.
 *      A rule's text usually names the thing that must not appear --
 *      "DO NOT use thought tags", "DO NOT stack adjectives", "DO NOT
 *      open a scene with exposition". The literal noun phrase in the
 *      rule is the most direct candidate pattern.
 *
 *   2. VALIDATE each candidate against the real corpus: does it fire
 *      at all, and does every hit read as a real violation?
 *
 *   3. Report honestly. A candidate that never fires is DEAD, and a
 *      dead check is worse than no check -- it implies coverage that is
 *      not there. A candidate that fires wrongly is a FALSE POSITIVE,
 *      and the plugin enforces these at runtime, so a false positive
 *      makes the model rewrite good prose.
 *
 * WHAT IT DOES NOT DO
 *
 * It does not install a check. The pack's governance is human-gated,
 * and the judgement "is this hit a real violation?" is the whole
 * difficulty. So this produces a REVIEWABLE proposal, with the hits
 * quoted in context, and a person decides.
 *
 * Usage:
 *   node scripts/generate_check.js --pack <pack-dir> --rule <fragment>
 *     [--corpus <path>] [--json]
 *
 * Exit codes: 0 = candidates generated, 1 = error.
 */

const fs = require('fs');
const path = require('path');

const ROOT = path.resolve(__dirname, '..');

function parseArgs(argv) {
  const out = {};
  for (let i = 2; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--pack') out.pack = argv[++i];
    else if (a === '--rule') out.ruleFragment = argv[++i];
    else if (a === '--corpus') out.corpus = argv[++i];
    else if (a === '--json') out.json = true;
  }
  return out;
}

/**
 * Derive candidate patterns from a rule's text.
 *
 * THE IDEA: a rule names the thing that must not appear, and the thing
 * is usually a literal noun phrase. "DO NOT use thought tags" names
 * "thought tags". "DO NOT stack adjectives" names "adjectives" -- which
 * is a category, not a literal, and cannot be matched by a regex.
 *
 * So a candidate comes from the rule's own quoted or named terms, in
 * order of directness:
 *
 *   1. A QUOTED phrase -- the rule often shows the offending text:
 *      'DO NOT use adverbs to carry emotional weight ("she said angrily")'
 *      -> the quoted phrase is the most precise candidate there is.
 *
 *   2. A BACKTICKED identifier -- code, an API name:
 *      'DO NOT call `screen.*` outside `redraw()`'
 *      -> the identifier is the candidate.
 *
 *   3. A NAMED NOUN PHRASE after "use" / "reach for" / "stack" /
 *      "open" -- the thing being forbidden:
 *      'DO NOT stack adjectives' -> 'adjectives'
 *
 * The third is a CATEGORY, and a category cannot be matched by a
 * regex without a word list. So the candidate is marked as needing a
 * word list, and the script says so rather than pretending it has a
 * pattern.
 */
function deriveCandidates(rule) {
  const candidates = [];
  const text = rule.text;

  // 1. Quoted phrases.
  //
  // A quoted phrase is the rule showing the offending text, and it is
  // the most direct thing the rule gives. But matching it LITERALLY is
  // almost always wrong: the rule quotes "she said angrily", and a
  // literal match for that string never fires on real output -- the
  // model says "he muttered bitterly", not "she said angrily".
  //
  // So the quoted phrase is turned into a SHAPE: the dialogue verb
  // becomes a class of dialogue verbs, and the adverb becomes any
  // adverb. That is the generalization the rule actually means.
  const quoted = [...text.matchAll(/["'`]([^"'`]{4,60})["'`]/g)].map((m) => m[1]);
  for (const q of quoted) {
    if (!/\s/.test(q)) continue;  // a single word is covered by 3
    const shape = phraseToShape(q);
    candidates.push({
      kind: 'quoted-phrase',
      pattern: shape.pattern,
      measures: `the shape of "${q}"`,
      rationale: shape.rationale,
      needsWordList: false,
      literal: q,
    });
  }

  // 2. Backticked identifiers with a wildcard.
  for (const m of text.matchAll(/`([a-z_]+(?:\.\*)?)`/gi)) {
    const ident = m[1];
    candidates.push({
      kind: 'identifier',
      pattern: ident.endsWith('.*')
        ? ident.replace(/[.*+?^${}()|[\]\\]/g, '\\$&').replace(/\\\.\*/g, '[a-z_]+(?:\\.[a-z_]+)*')
        : ident.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'),
      measures: `the identifier \`${ident}\``,
      rationale: `The rule names a specific identifier. It appears in the rule because it must not be used there.`,
      needsWordList: false,
    });
  }

  // 3. The named thing, after a forbidding verb.
  const named = /\b(?:use|reach for|stack|open|write|state|end with|begin with|describe)\s+(?:a\s+|an\s+|the\s+)?([a-z][a-z -]{3,40}?)(?=[.,;:]|\s+(?:in|when|where|that|which|if|as)\b|\s*\()/i.exec(text);
  if (named) {
    const thing = named[1].trim();
    candidates.push({
      kind: 'named-thing',
      pattern: null,
      measures: `the category "${thing}"`,
      rationale: `The rule forbids a CATEGORY, not a string. A regex cannot match a category without a word list, so this needs one before it can become a check.`,
      needsWordList: true,
      category: thing,
    });
  }

  return candidates;
}

/**
 * Turn a quoted phrase into a MATCHABLE SHAPE.
 *
 * A rule that quotes "she said angrily" means "a dialogue tag whose
 * adverb carries emotion", not "those six words". So:
 *
 *   - a dialogue VERB becomes the class of dialogue verbs
 *   - an ADVERB becomes any adverb
 *   - anything else is kept literally
 *
 * When the phrase has no shape to generalize, it is kept literal and
 * marked as such -- a literal candidate is still worth testing, because
 * its firing on NOTHING is itself the finding.
 */
function phraseToShape(phrase) {
  const DIALOGUE_VERBS = ['said', 'replied', 'asked', 'answered', 'shouted', 'whispered',
    'murmured', 'added', 'continued', 'cried', 'muttered', 'exclaimed'];
  const tokens = phrase.split(/\s+/);
  const out = tokens.map((tok) => {
    const bare = tok.replace(/[^a-z']/gi, '').toLowerCase();
    if (DIALOGUE_VERBS.includes(bare)) {
      return `(?:${DIALOGUE_VERBS.join('|')})`;
    }
    if (/^\w+ly$/i.test(bare)) return '\\w+ly';
    return tok.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  });
  const shaped = out.join('\\s+');
  const generalized = shaped !== phrase;
  return {
    pattern: shaped,
    rationale: generalized
      ? 'The rule shows the offending text. It is generalised into a SHAPE -- a dialogue verb plus an adverb -- because a literal match for the quoted words never fires: the model says "he muttered bitterly", not the exact quote.'
      : 'The rule shows the offending text, matched literally. A literal candidate is worth testing anyway: its firing on nothing is itself the finding.',
  };
}

/** The sentence a match sits in -- the context that decides. */
function sentenceAround(text, idx) {
  const before = text.slice(0, idx);
  const after = text.slice(idx);
  const sStart = Math.max(
    before.lastIndexOf('. '), before.lastIndexOf('? '), before.lastIndexOf('! '),
    before.lastIndexOf('.\n'), before.lastIndexOf('?\n'), before.lastIndexOf('!\n'), -1) + 1;
  const endRel = Math.min(
    ...['. ', '? ', '! ', '.\n', '?\n', '!\n']
      .map((d) => { const i = after.indexOf(d); return i === -1 ? Infinity : i; }));
  const sEnd = Number.isFinite(endRel) ? idx + endRel + 1 : text.length;
  return text.slice(sStart, sEnd).trim();
}

function main() {
  const args = parseArgs(process.argv);
  if (!args.pack || !args.ruleFragment) {
    console.error('usage: --pack <pack-dir> --rule <fragment> [--corpus <path>] [--json]');
    process.exit(1);
  }

  const rulesFile = path.join(args.pack, 'rules.json');
  if (!fs.existsSync(rulesFile)) {
    console.error(`  ERROR: no rules.json at ${rulesFile}`);
    process.exit(1);
  }
  const rules = JSON.parse(fs.readFileSync(rulesFile, 'utf8')).rules || [];
  const matches = rules.filter((r) => r.text.includes(args.ruleFragment));
  if (matches.length === 0) {
    console.error(`  ERROR: no rule whose text contains "${args.ruleFragment}"`);
    process.exit(1);
  }
  if (matches.length > 1) {
    console.error(`  ERROR: "${args.ruleFragment}" matches ${matches.length} rules; be more specific:`);
    for (const m of matches) console.error(`    ${m.id}`);
    process.exit(1);
  }
  const rule = matches[0];

  // The corpus: the tracked ground truth if there is one, else the /tmp
  // copy the older scripts read.
  const gtPath = path.join(args.pack, 'ground-truth.json');
  let blocks = [];
  if (args.corpus && fs.existsSync(args.corpus)) {
    blocks = JSON.parse(fs.readFileSync(args.corpus, 'utf8'));
  } else if (fs.existsSync(gtPath)) {
    const gt = JSON.parse(fs.readFileSync(gtPath, 'utf8'));
    blocks = gt.blocks || [];
  } else if (fs.existsSync('/tmp/corpus.json')) {
    blocks = JSON.parse(fs.readFileSync('/tmp/corpus.json', 'utf8'));
  } else {
    console.error('  ERROR: no corpus. Build one: node scripts/build_ground_truth.js');
    process.exit(1);
  }
  const prose = blocks.filter((b) => b.length >= 500);

  const candidates = deriveCandidates(rule);

  if (!args.json) {
    console.log('=== THE RULE ===');
    console.log(`  ${rule.id}`);
    console.log(`  ${rule.text}`);
    console.log('');
    console.log(`=== ${candidates.length} CANDIDATE(S) FROM THE RULE'S OWN TEXT ===`);
    console.log('');
  }

  const results = [];
  for (const c of candidates) {
    if (c.needsWordList) {
      results.push({ ...c, verdict: 'needs-word-list', hits: [] });
      if (!args.json) {
        console.log(`  [${c.kind}] ${c.measures}`);
        console.log(`      ${c.rationale}`);
        console.log('      VERDICT: needs a word list -- no pattern can be derived from the rule alone.');
        console.log('');
      }
      continue;
    }
    const re = new RegExp(c.pattern, 'gi');
    const hits = [];
    for (const b of prose) {
      const m = b.match(re);
      if (m) {
        const at = b.indexOf(m[0]);
        hits.push({ match: m[0], sentence: sentenceAround(b, at) });
      }
    }
    // DEAD: never fires. A dead check is worse than no check -- it
    // implies coverage that is not there.
    const verdict = hits.length === 0 ? 'dead' : 'fires-needs-review';
    results.push({ ...c, verdict, hits });
    if (!args.json) {
      console.log(`  [${c.kind}] ${c.measures}`);
      console.log(`      pattern: ${c.pattern}`);
      console.log(`      ${c.rationale}`);
      console.log(`      fires on ${hits.length} block(s)`);
      for (const h of hits.slice(0, 5)) {
        console.log(`        "${h.sentence.slice(0, 100)}"`);
      }
      if (hits.length === 0) {
        console.log('      VERDICT: DEAD -- never fires on real output. A dead check is');
        console.log('      worse than no check, because it implies coverage that is not there.');
      } else {
        console.log('      VERDICT: fires. Every hit above needs a human read -- a hit is');
        console.log('      not a violation until someone says so.');
      }
      console.log('');
    }
  }

  const actionable = results.filter((r) => r.verdict === 'fires-needs-review');
  const summary = {
    ruleId: rule.id,
    rule: rule.text,
    corpusBlocks: prose.length,
    candidates: results.map((r) => ({
      kind: r.kind,
      pattern: r.pattern || null,
      measures: r.measures,
      verdict: r.verdict,
      firedOn: r.hits.length,
      hits: r.hits.slice(0, 5).map((h) => h.sentence),
      rationale: r.rationale,
      needsWordList: !!r.needsWordList,
    })),
    actionableCount: actionable.length,
  };

  if (args.json) {
    console.log(JSON.stringify(summary, null, 2));
    return;
  }

  console.log('=== WHAT TO DO ===');
  if (actionable.length === 0) {
    console.log('  NO CANDIDATE FIRES on the real corpus.');
    console.log('  That is the honest answer for this rule: it either cannot be');
    console.log('  checked mechanically, or the corpus does not exercise it.');
    console.log('  Either way, it should be marked notCheckable -- with the reason --');
    console.log('  so the coverage number stops implying coverage that is not there.');
  } else {
    console.log(`  ${actionable.length} candidate(s) fire. Read the hits above.`);
    console.log('  A hit is NOT a violation until someone says so -- the reading pass');
    console.log('  is what decides, and it is cheap once the hits are quoted.');
  }
}

if (require.main === module) main();
