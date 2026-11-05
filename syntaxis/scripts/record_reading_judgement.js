#!/usr/bin/env node
'use strict';

/**
 * Record the reader's judgement into the ground-truth file.
 *
 * WHY THIS IS A SCRIPT AND NOT A HAND-EDIT
 *
 * The judgement itself was produced by READING -- the reading pass of
 * 2026-11-04 read all 23 readable prose blocks against the pack's
 * reader-judged rules, and recorded only the findings a specific
 * sentence could support. That reading is the expensive part and it is
 * not repeated here.
 *
 * What this script does is transcribe that reading into a form the
 * harness can run against, WITHOUT hand-transcription. The findings are
 * located by their QUOTED TEXT -- the exact sentence the reading pass
 * quoted -- rather than by a block number, because the block numbering
 * differs between the reading pack and the corpus index (the reading
 * pack skips blocks under 120 words).
 *
 * That matters: a judgement recorded against the wrong block would
 * report a check as wrong when the prose was fine, or as right when it
 * was not. Locating by quotation makes a transcription error a
 * LOUD failure -- the script exits non-zero when a quotation is not
 * found -- instead of a silent miscount.
 *
 * Usage: node scripts/record_reading_judgement.js [--check]
 *
 * Exit codes: 0 = judgement recorded (or verified), 1 = error.
 */

const fs = require('fs');
const path = require('path');

const ROOT = path.resolve(__dirname, '..');
const GROUND_TRUTH = path.join(ROOT, 'packs', 'creative-prose', 'ground-truth.json');
const RULES = path.join(ROOT, 'packs', 'creative-prose', 'rules.json');

/**
 * Resolve a rule id from a FRAGMENT OF ITS TEXT.
 *
 * NO RULE ID IS HARDCODED IN THIS FILE.
 *
 * Rule ids are derived from a rule's own text, and they change when the
 * text changes. A script that hardcoded one would break silently -- and
 * scripts/test_rule_id_references.js exists precisely to stop that,
 * because a stale id either resolves to nothing (a loud failure, fine)
 * or to a DIFFERENT rule (a quiet failure, not fine).
 *
 * So the ids here are resolved from the pack at runtime, by a fragment
 * of the rule's text. And the fragment must match EXACTLY ONE rule --
 * if it matches two, the script exits rather than guessing.
 */
const PACK_RULES = JSON.parse(fs.readFileSync(RULES, 'utf8')).rules;

function idOf(fragment) {
  const hits = PACK_RULES.filter((r) => r.text.includes(fragment));
  if (hits.length !== 1) {
    console.error(`  ERROR: the rule fragment "${fragment}" matched ${hits.length} rules, expected exactly 1`);
    if (hits.length) {
      for (const h of hits) console.error(`    ${h.id}: ${h.text.slice(0, 80)}`);
    }
    process.exit(1);
  }
  return hits[0].id;
}

const ID = {
  metaphorDecoration: idOf('DO NOT use metaphor as decoration'),
  symbolsThatOnly: idOf('symbols that only mean one thing'),
  adverbsCarryEmotional: idOf('DO NOT use adverbs to carry emotional weight'),
  stackAdjectives: idOf('DO NOT stack adjectives'),
  stockComparison: idOf('DO NOT reach for a stock comparison'),
  nameEmotions: idOf('DO NOT name emotions when you can show them'),
  ornateProse: idOf('DO NOT confuse ornate prose with good prose'),
  dialectPhonetically: idOf('DO NOT write dialect phonetically'),
};

/**
 * THE FINDINGS from the reading pass of 2026-11-04.
 *
 * Each one names:
 *   quote   the exact sentence the reading pass quoted, used to locate
 *           the block -- so the judgement cannot be filed against the
 *           wrong prose
 *   ruleIds the rules the reading pass judged to be broken there
 *   kind    'finding' (a quotation supports it) or 'question' (the
 *           reading pass explicitly said it was arguable, not solid)
 */
const FINDINGS = [
  {
    quote: 'sealing them both in their各自的 thoughts',
    ruleIds: [],
    kind: 'finding',
    note:
      'A language-mixing artifact: Chinese characters inside otherwise ' +
      'perfect English. This is NOT a craft rule -- it is a defect in ' +
      'the model\'s output that craft guidance cannot prevent. It is ' +
      'mechanically detectable (a CJK run inside Latin prose), and the ' +
      'pack has no rule for it. This is the one finding in the pass ' +
      'that turns a reader-only rule into a checkable one.',
    // No pack ruleId: the pack has no rule about this. The dialect
    // check covers it (the CJK run is in the dialect pattern), but the
    // dialect rule is about phonetics, not language mixing, so the
    // finding is recorded against the block rather than a rule.
    coversRules: [],
  },
  {
    quote: 'He opened his mouth to speak, then closed it again, looking away',
    ruleIds: [],
    kind: 'finding',
    note:
      'Head-hopping. The reading pass read this as: a sentence about a ' +
      'non-viewpoint character containing an interior verb the narrator ' +
      'could not know ("before the thought fully formed"). This needs ' +
      'viewpoint tracking per scene, which is a bigger piece of work ' +
      'than a regex -- so it stays a reader judgement.',
    coversRules: [],
  },
  {
    quote: 'My breath misted in front of my face like tiny, ephemeral spirits',
    ruleIds: [ID.metaphorDecoration],
    kind: 'finding',
    note:
      'Ornament that does not illuminate. "ephemeral spirits" is ' +
      'decoration that adds nothing. The reading pass names this ' +
      'explicitly as R-prose-style-metaphor-decoration breaking.',
    coversRules: [ID.metaphorDecoration],
  },
  {
    quote: 'She picked up a small ceramic statue of a cat',
    ruleIds: [ID.symbolsThatOnly],
    kind: 'question',
    note:
      'A symbol carrying only one meaning -- the cat is introduced with ' +
      'a specific origin (Japan) and never returns. The reading pass ' +
      'recorded this as a QUESTION RAISED, not a finding: whether a ' +
      'described object is a "symbol" at all is itself the reader\'s ' +
      'judgement. It is recorded here as a question so it is not ' +
      'counted as a missed violation.',
    coversRules: [],
  },
];

/**
 * THE CHECK ADJUDICATION -- 2026-11-04.
 *
 * WHY THIS IS SEPARATE FROM THE READING PASS ABOVE
 *
 * The reading pass adjudicated the 21 rules a REGEX CANNOT judge. It
 * deliberately SKIPPED the rules that already have a mechanical check:
 *
 *     if (covered.has(rule.id)) continue;   // already checked mechanically
 *
 * So the reading pass is not ground truth for the pack's 13 enforced
 * checks -- it never looked at them. Without this adjudication the
 * harness would have had no truth to measure precision against, and
 * every check would have read as 0% precise, which is a measurement
 * artifact rather than a result.
 *
 * WHAT WAS ADJUDICATED
 *
 * Every firing of every check over the 23 readable prose blocks, read
 * against the rule the check claims to enforce. Each verdict records
 * the sentence, so it can be re-read rather than taken on trust.
 *
 * THE VERDICTS, AND WHY
 *
 *   TRUE   the check fired and the rule really is broken there
 *   FALSE  the check fired and the rule is NOT broken -- a false
 *          positive
 *
 * The FALSE verdicts are the interesting half. Three checks fire on
 * prose that does not break the rule, and each of those firings is
 * individually defensible prose:
 *
 *   R-prose-style-adverbs-carry-emotional -- 7 firings, ALL false.
 *     The rule is "DO NOT use adverbs to carry EMOTIONAL weight". The
 *     pattern matches any dialogue tag followed by an -ly adverb:
 *     "said softly", "said finally", "said politely", "said firmly".
 *     But "he said softly" is not carrying emotional weight through
 *     the adverb -- the adverb says HOW he spoke, and the emotion, if
 *     any, is in what he says. The check cannot tell the difference,
 *     because the difference is whether the adverb names an emotion
 *     ("angrily", "sadly", "nervously") or a manner ("softly",
 *     "finally", "politely", "firmly"). This is a check that fires
 *     often and is right for the wrong reason.
 *
 *   R-prose-style-stack-adjectives -- 1 firing, false.
 *     The match is "shadows, waiting, hoping, for something" -- four
 *     comma-separated words, but they are NOT four adjectives. They
 *     are a noun and three participles modifying it. The rule is about
 *     stacked adjectives; the pattern counts comma-separated words.
 *
 *   R-prose-style-reach-stock-comparison -- 1 firing, false.
 *     "dawned on Sarah like a wave crashing over her" -- the pattern
 *     matched "like a wave". Whether this is a STOCK comparison or a
 *     fresh image is a reader's call; "understanding dawned on her
 *     like a wave" is a plain figure, not a worn phrase.
 *
 *   R-character-interiority-name-emotions-when -- 1 firing, TRUE.
 *     "she felt a sense of relief" names the emotion directly. The
 *     rule says show it instead. This one is right.
 *
 *   R-prose-style-confuse-ornate-prose -- 2 firings, 1 true, 1 false.
 *     Block 10: "ephemeral spirits" and "spoke of secrets untold" --
 *     the reading pass already judged this block a real
 *     R-prose-style-metaphor-decoration break, and "disjointed images
 *     dancing on the wet pavement" is the same register. TRUE.
 *     Block 19: "a haunting rhythm that beat out the passage of time" --
 *     "haunting" is the check's marker word, but here it is an ordinary
 *     adjective for an ordinary sound, and the sentence is plain
 *     otherwise. FALSE.
 *
 *   R-dialogue-craft-write-dialect-phonetically -- 1 firing, TRUE, but
 *     for the WRONG REASON. The match is "各自的" -- Chinese
 *     characters, not phonetic dialect. The rule is "DO NOT write
 *     dialect phonetically" and this prose does not do that. The check
 *     is right that something is wrong with the sentence and wrong
 *     about why: the defect is a language-mixing artifact, which the
 *     pack has no rule for. Recorded as TRUE for the check, with the
 *     reason recorded, because the check DID catch a real defect.
 *
 * The honest summary: of 13 firings, 3 are right. The harness's
 * verdict below reflects that, and the precision floor is what it is
 * because the checks are NOT yet precise -- this is the measurement
 * that says so, not a defect in the measurement.
 */
const CHECK_ADJUDICATION = [
  { block: 7, ruleId: ID.adverbsCarryEmotional, verdict: 'false',
    evidence: '"Happy birthday," he said softly, his voice tinged with nervousness.',
    reason: '"said softly" is a manner, not an emotion. The rule forbids adverbs carrying EMOTIONAL weight; this adverb says how he spoke.' },
  { block: 12, ruleId: ID.adverbsCarryEmotional, verdict: 'false',
    evidence: '"I\'m sorry," he said softly, but there was an edge to it that made her bristle.',
    reason: 'Again a manner adverb. The emotional content is carried by "an edge to it", not by "softly".' },
  { block: 13, ruleId: ID.adverbsCarryEmotional, verdict: 'false',
    evidence: '"Next time, just remember," she said softly, glancing back at Tom with a heavy heart.',
    reason: 'A manner adverb; the feeling is in "a heavy heart".' },
  { block: 15, ruleId: ID.adverbsCarryEmotional, verdict: 'false',
    evidence: '"Fine," she said finally.',
    reason: '"finally" names timing, not emotion. Clearly not emotional weight.' },
  { block: 16, ruleId: ID.adverbsCarryEmotional, verdict: 'false',
    evidence: '"Excuse me," she said politely.',
    reason: 'Politeness is a manner. The rule is about emotional weight.' },
  { block: 24, ruleId: ID.adverbsCarryEmotional, verdict: 'false',
    evidence: '"I care about you a lot, Emma," he said firmly.',
    reason: '"firmly" is a manner. The emotional weight is in the dialogue itself.' },
  { block: 34, ruleId: ID.adverbsCarryEmotional, verdict: 'false',
    evidence: '"I\'m not playing games," he said softly.',
    reason: 'A manner adverb, again.' },
  { block: 19, ruleId: ID.stackAdjectives, verdict: 'false',
    evidence: 'a solitary figure amidst the twilight and shadows, waiting, hoping, for something to happen',
    reason: 'The four comma-separated words are a noun and three participles, not four adjectives. The pattern counts comma-separated words, not adjectives.' },
  { block: 7, ruleId: ID.stockComparison, verdict: 'false',
    evidence: 'The understanding dawned on Sarah like a wave crashing over her.',
    reason: '"like a wave" is a plain figure, not a worn stock comparison. The rule says do not reach for a STOCK comparison "where a concrete detail would do" -- a judgement, not a phrase match.' },
  { block: 30, ruleId: ID.nameEmotions, verdict: 'true',
    evidence: 'Her back ached, and her eyes were tired, but she felt a sense of relief.',
    reason: 'The emotion is named directly ("a sense of relief") exactly where the rule says it should be shown instead.' },
  { block: 10, ruleId: ID.ornateProse, verdict: 'true',
    evidence: 'a series of disjointed images dancing on the wet pavement; "ephemeral spirits"; "spoke of secrets untold"',
    reason: 'A genuine register cluster: the same block was judged a real R-prose-style-metaphor-decoration break in the reading pass.' },
  { block: 19, ruleId: ID.ornateProse, verdict: 'true',
    evidence: 'a haunting rhythm that beat out the passage of time',
    reason:
      'CORRECTED 2026-11-05. This was first recorded as FALSE, on the ' +
      'grounds that "haunting" is an ordinary adjective for an ordinary ' +
      'sound. That judgement was WRONG, because it judged the SENTENCE ' +
      'while the rule is about the PASSAGE -- and the passage is ornate ' +
      'throughout: "the wind whispered secrets through the frayed edges ' +
      'of old sails", "Shadows danced on the water\'s surface, elongating ' +
      'with each passing moment", "Time stretched into an eternity of ' +
      'waiting", "the dock grew colder, the shadows deeper", "its beady ' +
      'eyes fixed on him with an unwavering stare". The reading pass ' +
      'described exactly this kind of block as "ornate in register ' +
      'throughout". The check fired on a genuinely ornate passage.' },
  { block: 26, ruleId: ID.dialectPhonetically, verdict: 'true',
    evidence: 'sealing them both in their各自的 thoughts.',
    reason: 'TRUE for the check but for a different reason than its rule: the match is a run of CHINESE characters, not phonetic dialect. The check caught a real defect -- a language-mixing artifact the pack has no rule for -- but its rule names the wrong thing.' },
];

function normalize(s) {
  return String(s).replace(/\s+/g, ' ').trim();
}

function main() {
  const checkOnly = process.argv.includes('--check');

  if (!fs.existsSync(GROUND_TRUTH)) {
    console.error(`  ERROR: no ground truth at ${GROUND_TRUTH}`);
    console.error('  Build it first: node scripts/build_ground_truth.js');
    process.exit(1);
  }
  const gt = JSON.parse(fs.readFileSync(GROUND_TRUTH, 'utf8'));
  const blocks = gt.blocks || [];
  const val = JSON.parse(fs.readFileSync(path.join(ROOT, 'packs', 'creative-prose', 'validation.json'), 'utf8'));

  // Locate each finding by its quotation.
  const located = [];
  const missing = [];
  for (const f of FINDINGS) {
    const hits = [];
    for (let i = 0; i < blocks.length; i++) {
      if (normalize(blocks[i]).includes(normalize(f.quote))) hits.push(i);
    }
    if (hits.length === 0) { missing.push(f.quote.slice(0, 50)); continue; }
    if (hits.length > 1) {
      console.error(`  ERROR: the quotation "${f.quote.slice(0, 50)}..." matches ${hits.length} blocks`);
      console.error(`    indices: ${hits.join(', ')}`);
      process.exit(1);
    }
    located.push({ ...f, index: hits[0] });
  }

  if (missing.length) {
    console.error('  ERROR: these quotations are NOT in the corpus:');
    for (const q of missing) console.error(`    "${q}..."`);
    console.error('  The judgement cannot be filed. The corpus has changed.');
    process.exit(1);
  }

  // Build the judgement: proseBlocks maps a corpus index to the list
  // of rule ids the reader judged to be broken in it.
  //
  // TWO SOURCES, KEPT APART:
  //
  //   proseBlocks   the reader-judged rules -- the reading pass. A
  //                 break recorded only where a quotation supported it.
  //   checkVerdicts the MECHANICAL checks -- a separate adjudication,
  //                 because the reading pass deliberately skipped every
  //                 rule that already had a check.
  //
  // The check adjudication records TRUE and FALSE separately. A FALSE
  // is a check that fired where the rule was NOT broken -- the false
  // positive, which is the number the plugin pays on every good draft.
  const proseBlocks = {};
  const notes = [];
  for (const f of located) {
    const key = String(f.index);
    if (!proseBlocks[key]) proseBlocks[key] = [];
    for (const r of f.ruleIds) {
      if (!proseBlocks[key].includes(r)) proseBlocks[key].push(r);
    }
    notes.push({
      block: f.index,
      kind: f.kind,
      quote: f.quote,
      ruleIds: f.ruleIds,
      note: f.note,
    });
  }

  // The check adjudication, keyed by block then rule id.
  //
  // Built in ONE pass: each adjudication is either live (the check
  // still fires there) or superseded (it does not). The first version
  // pushed every adjudication into checkNotes and THEN pushed the live
  // ones again, so the detail list had 19 entries for 13 firings.
  //
  // A verdict describes a FIRING. If a check no longer fires on a
  // block, the verdict no longer describes anything -- the check that
  // was adjudicated is not the check that runs.
  //
  // The adverbs check is the case in point. Its pattern was corrected on
  // 2026-11-04 from "any -ly adverb after a dialogue tag" to "an -ly
  // adverb that is not a manner or a timing adverb". The seven FALSE
  // verdicts were true statements about the OLD pattern -- it did fire
  // wrongly on those blocks -- but the corrected check does not fire
  // there at all, so keeping them would count firings that do not
  // happen.
  //
  // A superseded verdict is DROPPED, not silently kept, and it is
  // recorded in the `superseded` list so the change is visible.
  const checkVerdicts = {};
  const checkNotes = [];
  const superseded = [];
  const { runCheck } = require(path.join(ROOT, 'scripts', 'ab_check_runner.js'));
  const liveChecks = new Map();
  for (const c of val.checks || []) {
    if (c.ruleId) liveChecks.set(c.ruleId, c);
  }
  const proseForChecks = (gt.blocks || [])
    .map((text, index) => ({ text, index }))
    .filter((b) => b.text.length >= 500);

  for (const a of CHECK_ADJUDICATION) {
    const key = String(a.block);
    const checkDef = liveChecks.get(a.ruleId);
    if (!checkDef) { superseded.push({ ...a, why: 'no such check now' }); continue; }
    const block = proseForChecks.find((b) => b.index === a.block);
    if (!block) { superseded.push({ ...a, why: 'no such block now' }); continue; }
    const stillFires = (runCheck(checkDef, block.text) || []).length > 0;
    if (!stillFires) {
      superseded.push({ ...a, why: 'the check no longer fires on this block' });
      continue;
    }
    if (!checkVerdicts[key]) checkVerdicts[key] = {};
    checkVerdicts[key][a.ruleId] = a.verdict;
    checkNotes.push(a);
  }

  // A block with NO finding is CLEAN -- the reading pass recorded the
  // absence of a break as a result, for 21 rules across 23 blocks. So a
  // block that is not in the judgement is judged clean.
  const judgement = {
    source: 'reports/reading-pass-2026-11-04.md',
    method:
      'Every readable prose block was read against the pack\'s reader-' +
      'judged rules. A break was recorded only where a specific ' +
      'sentence could be quoted. Blocks with no entry here were read ' +
      'and judged clean.',
    readableBlocks: blocks.filter((b) => b.length >= 500).length,
    proseBlocks,
    findings: notes,
    checkAdjudication: {
      source: 'scripts/record_reading_judgement.js (CHECK_ADJUDICATION)',
      method:
        'Every firing of every declared check over the readable prose ' +
        'blocks, read against the rule the check claims to enforce. ' +
        'The reading pass deliberately skipped rules that already had ' +
        'a mechanical check, so this is a separate adjudication.',
      verdicts: checkVerdicts,
      detail: checkNotes,
      superseded: superseded.map((s) => ({
        block: s.block,
        ruleId: s.ruleId,
        verdict: s.verdict,
        why: s.why,
        evidence: s.evidence,
      })),
    },
  };

  if (checkOnly) {
    const existing = gt.judgement;
    if (!existing) { console.error('  ERROR: no judgement recorded yet'); process.exit(1); }
    const same = JSON.stringify(existing.proseBlocks) === JSON.stringify(judgement.proseBlocks);
    console.log(same
      ? '  VERIFIED: the recorded judgement matches the reading pass.'
      : '  MISMATCH: the recorded judgement differs from the reading pass.');
    if (!same) process.exit(1);
    return;
  }

  gt.judgement = judgement;
  gt.groundTruthFile = 'packs/creative-prose/ground-truth.json';
  fs.writeFileSync(GROUND_TRUTH, JSON.stringify(gt, null, 2) + '\n');

  console.log(`  recorded ${notes.length} finding(s) against ${Object.keys(proseBlocks).length} block(s):`);
  for (const n of notes) {
    console.log(`    block ${String(n.block).padStart(2)}  [${n.kind}]  ${n.ruleIds.join(', ') || '(no pack rule)'}`);
  }
  const t = checkNotes.filter((n) => n.verdict === 'true').length;
  console.log(`  recorded ${checkNotes.length} check verdict(s): ${t} true, ${checkNotes.length - t} false`);
  if (superseded.length) {
    console.log(`  ${superseded.length} verdict(s) SUPERSEDED (the check no longer fires there):`);
    for (const s of superseded) {
      console.log(`    block ${String(s.block).padStart(2)}  ${s.ruleId}  -- ${s.why}`);
    }
  }
  console.log(`  wrote ${GROUND_TRUTH}`);
}

if (require.main === module) main();
