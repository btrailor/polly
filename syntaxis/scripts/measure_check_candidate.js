#!/usr/bin/env node
'use strict';

/**
 * Measure a candidate pattern for an enforced check, against the real
 * corpus and the recorded ground truth.
 *
 * WHY THIS EXISTS
 *
 * The ground-truth harness found that
 * R-prose-style-adverbs-carry-emotional fires 7 times on the corpus and
 * is WRONG every time -- pooled precision 23% across the pack's
 * checks. The plugin ENFORCES these checks at runtime, so a false
 * positive makes the model rewrite good prose.
 *
 * Before changing an enforced check, the candidate has to be measured
 * the same way the current one was, so the comparison is like for like:
 *
 *   - how often does it fire on the corpus?
 *   - of the blocks it fires on, how many are real breaks?
 *   - does it still catch the breaks it is supposed to catch?
 *
 * THE MEASURED PROBLEM
 *
 * The rule is "DO NOT use adverbs to carry EMOTIONAL weight". The
 * pattern matched any dialogue tag followed by an -ly adverb:
 *
 *     \b(said|replied|asked|answered|shouted|whispered|murmured|added|continued)\s+\w+ly\b
 *
 * Every one of the corpus's 7 dialogue-tag adverbs is a MANNER or a
 * TIMING -- "softly" (x4), "finally", "politely", "firmly". None of
 * them names an emotion. "He said softly" says how he spoke; the
 * emotion, if any, is in what he says or in the action beat beside it.
 *
 * So the check fires on prose that does not break the rule.
 *
 * Usage:
 *   node scripts/measure_check_candidate.js --pack <dir> --rule <fragment>
 *     [--current <pattern>] [--candidate <pattern>]
 *
 * With no --candidate, it reports the CURRENT check's behaviour, so
 * the problem can be reproduced.
 */

const fs = require('fs');
const path = require('path');

const ROOT = path.resolve(__dirname, '..');

function parseArgs(argv) {
  const out = { pack: path.join(ROOT, 'packs', 'creative-prose') };
  for (let i = 2; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--pack') out.pack = argv[++i];
    else if (a === '--rule') out.ruleFragment = argv[++i];
    else if (a === '--current') out.current = argv[++i];
    else if (a === '--candidate') out.candidate = argv[++i];
  }
  return out;
}

/**
 * The adverbs that NAME an emotion, as opposed to naming a manner or a
 * timing.
 *
 * The distinction is the rule's own: "use adverbs to carry EMOTIONAL
 * weight". "said angrily" carries emotion. "said softly" carries
 * volume, "said finally" carries timing, "said politely" carries
 * manner.
 *
 * This list is the heart of the fix, and it is a JUDGEMENT, not a
 * measurement. It is the thing a human has to agree with -- which is
 * why the pack's governance is human-gated and why this script only
 * MEASURES a candidate rather than installing one.
 */
const EMOTION_ADVERBS = [
  // anger / frustration
  'angrily', 'fiercely', 'furiously', 'irritably', 'crossly', 'harshly', 'heatedly', 'sharply',
  // sadness / grief
  'sadly', 'mournfully', 'griefily', 'wistfully', 'bitterly', 'forlornly', 'plaintively',
  // fear / anxiety
  'nervously', 'anxiously', 'fearfully', 'timidly', 'apprehensively', 'uneasily', 'jitterily',
  // happiness / joy
  'happily', 'joyfully', 'cheerfully', 'gleefully', 'delightedly', 'merrily', 'brightly',
  // surprise / confusion
  'surprisedly', 'bewilderedly', 'perplexedly', 'confusedly', 'astonishedly',
  // love / tenderness / longing
  'tenderly', 'lovingly', 'fondly', 'wistfully', 'longingly', 'earnestly', 'affectionately',
  // disgust / contempt
  'disgustedly', 'contemptuously', 'scornfully', 'distastefully',
  // shame / guilt / embarrassment
  'sheepishly', 'guiltily', 'ashamedly', 'embarrassedly', 'apologetically', 'ruefully',
  // hope / relief / determination
  'hopefully', 'earnestly', 'resolutely', 'determinedly', 'hopelessly', 'despairingly',
  // impatience / urgency
  'impatiently', 'urgently', 'hastily', 'breathlessly', 'desperately',
];

function buildPattern(adverbs) {
  const group = adverbs.map((a) => a.replace(/\./g, '\\.')).join('|');
  return `\\b(?:said|replied|asked|answered|shouted|whispered|murmured|added|continued|cried|muttered|exclaimed)\\s+(?:${group})\\b`;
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
  const gtPath = path.join(args.pack, 'ground-truth.json');
  if (!fs.existsSync(gtPath)) {
    console.error(`  ERROR: no ground truth at ${gtPath}`);
    process.exit(1);
  }
  const gt = JSON.parse(fs.readFileSync(gtPath, 'utf8'));
  const blocks = gt.blocks || [];
  const prose = blocks
    .map((text, index) => ({ text, index }))
    .filter((b) => b.text.length >= 500);

  const val = JSON.parse(fs.readFileSync(path.join(args.pack, 'validation.json'), 'utf8'));
  const check = val.checks.find((c) => c.ruleId === args.ruleFragment)
    || val.checks.find((c) => (c.rule || '').includes(args.ruleFragment));
  if (!check) {
    console.error(`  ERROR: no check for "${args.ruleFragment}"`);
    process.exit(1);
  }

  const verdicts = (gt.judgement && gt.judgement.checkAdjudication && gt.judgement.checkAdjudication.verdicts) || {};

  console.log('=== THE RULE ===');
  console.log(`  ${check.rule}`);
  console.log('');
  console.log('=== THE CURRENT CHECK ===');
  console.log(`  pattern: ${check.pattern}`);
  const currentPattern = check.pattern;

  const candidate = args.candidate || buildPattern(EMOTION_ADVERBS);
  if (!args.candidate) {
    console.log('');
    console.log('=== THE CANDIDATE (built from the emotion-adverb list) ===');
  } else {
    console.log('');
    console.log('=== THE CANDIDATE (supplied) ===');
  }
  console.log(`  pattern: ${candidate}`);

  const measure = (pattern, label) => {
    const re = new RegExp(pattern, 'gi');
    const fired = [];
    for (const b of prose) {
      const m = b.text.match(re);
      if (m) fired.push({ index: b.index, match: m[0] });
    }
    let truePos = 0;
    let falsePos = 0;
    let unadj = 0;
    const fpSentences = [];
    for (const f of fired) {
      const v = (verdicts[String(f.index)] || {})[check.ruleId];
      if (v === 'true') truePos++;
      else if (v === 'false') {
        falsePos++;
        const at = f.index !== undefined ? prose.find((x) => x.index === f.index).text.indexOf(f.match) : -1;
        if (at >= 0) fpSentences.push(sentenceAround(prose.find((x) => x.index === f.index).text, at));
      } else unadj++;
    }
    const adjudicated = truePos + falsePos;
    return {
      label,
      fired,
      truePos,
      falsePos,
      unadj,
      precision: adjudicated ? truePos / adjudicated : null,
      fpSentences,
    };
  };

  const cur = measure(currentPattern, 'current');
  const cand = measure(candidate, 'candidate');

  const row = (m) => {
    const p = m.precision === null ? 'n/a' : `${(m.precision * 100).toFixed(0)}%`;
    return `  ${m.label.padEnd(10)} fires on ${String(m.fired.length).padStart(2)} block(s)  precision ${p.padStart(5)}  ` +
      `(${m.truePos} true, ${m.falsePos} false, ${m.unadj} unadjudicated)`;
  };
  console.log('');
  console.log('=== MEASURED ===');
  console.log(row(cur));
  console.log(row(cand));

  if (cand.fired.length) {
    console.log('');
    console.log('  the candidate fires on:');
    for (const f of cand.fired) {
      const v = (verdicts[String(f.index)] || {})[check.ruleId];
      console.log(`    block ${String(f.index).padStart(2)}  ${JSON.stringify(f.match).padEnd(26)} ${v === 'true' ? 'TRUE' : v === 'false' ? 'false' : 'unadjudicated'}`);
    }
  }
  if (cur.fpSentences.length) {
    console.log('');
    console.log('  the current check\'s false positives:');
    for (const s of cur.fpSentences.slice(0, 4)) {
      console.log(`    "${s.slice(0, 100)}"`);
    }
  }

  console.log('');
  console.log('=== NOTE ===');
  console.log('  The emotion-adverb list is a JUDGEMENT, not a measurement. It is');
  console.log('  the part a human has to agree with -- which is why this script');
  console.log('  MEASURES a candidate and does not install one. The pack\'s');
  console.log('  governance is human-gated.');
}

if (require.main === module) main();
