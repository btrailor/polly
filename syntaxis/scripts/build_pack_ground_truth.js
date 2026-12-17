#!/usr/bin/env node
'use strict';

/**
 * build_pack_ground_truth.js — build a LABELLED ground truth for any pack.
 *
 * WHY THIS FILE EXISTS
 *
 * The creative-prose ground truth was built by a script that hardcoded
 * `packs/creative-prose` and recovered prose blocks from fenced blocks
 * longer than 400 characters. That works for PROSE and for nothing else.
 * The aleph-bees pack's ground truth is CODE: an answer that is 300
 * characters of correct C is more valuable than 3000 characters of
 * confident prose, and the "longer than 400 chars" rule would throw away
 * exactly the short answers where a rule was broken.
 *
 * So the corpus identity here is not "a long fenced block". It is
 * "one RUN of one PROMPT", taken from the structured A/B report that
 * scripts/run-ab-validation.js writes:
 *
 *     ## Prompt 3: Complex: Aleph Bees Event System
 *     ### Run A (with pack)  ...  ### Run B (bare)
 *
 * Each prompt contributes exactly two blocks: the with-pack arm and the
 * bare arm. That is the unit the verdict is computed over, so it is the
 * unit the ground truth must be built from.
 *
 * WHY THE PARSER IS LINE-BASED
 *
 * The first version of this file parsed the report with regexes that
 * spanned whole prompt sections. It HUNG -- catastrophic backtracking on
 * a 62 KB report -- and had to be killed. The regexes also had
 * ambiguous quantifiers (`\s*\n+`), which is exactly the shape that
 * backtracks.
 *
 * The report has a fixed line structure, so a line scanner is both
 * faster and easier to verify: it reads the file once, and the
 * extraction is a state machine over lines rather than a search.
 *
 * WHY THE LABELS ARE SEPARATE FROM THE BLOCKS
 *
 * The blocks are cheap: they come from a tracked report and are
 * recoverable verbatim. The LABELS are the expensive part: they are the
 * independent reading of each block against the pack's rules, saying
 * which rules the output REALLY broke.
 *
 * Without them the harness can only report a firing rate, and a firing
 * rate is not a measurement of anything -- it is the count the check
 * produced, restated. Precision and false negatives are only defined
 * against an independent judgement, so the labels live in their own
 * section and are PRESERVED across a rebuild. Rebuilding the cheap part
 * must not cost the expensive part.
 *
 * Usage:
 *   node scripts/build_pack_ground_truth.js --pack aleph-bees \
 *        --report reports/snapshots/aleph-bees-ab-run1-complete.md
 *   node scripts/build_pack_ground_truth.js --pack aleph-bees --check
 *
 * Exit codes: 0 = built or verified, 1 = error.
 */

const fs = require('fs');
const path = require('path');
const { resolvePackArg } = require('./pack_resolver.js');

const ROOT = path.resolve(__dirname, '..');

function parseArgs(argv) {
  const out = { pack: null, report: null, out: null, baseline: null, check: false };
  for (let i = 2; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--pack') out.pack = argv[++i];
    else if (a === '--report') out.report = argv[++i];
    else if (a === '--out') out.out = argv[++i];
    else if (a === '--baseline') out.baseline = argv[++i];
    else if (a === '--check') out.check = true;
  }
  return out;
}

/**
 * A sentence count, used by the verdict metric (violations per 100
 * sentences).
 *
 * The count has to be the SAME one the A/B report used, or the two
 * numbers are not comparable. The report counts sentences by splitting
 * on terminal punctuation; this mirrors that exactly.
 */
function countSentences(text) {
  const t = (text || '').trim();
  if (!t) return 0;
  const parts = t.split(/[.!?]+(?:\s|$)/).map((s) => s.trim()).filter(Boolean);
  return parts.length;
}

function countWords(text) {
  return (text || '').split(/\s+/).filter(Boolean).length;
}

/**
 * Recover the model output from a <details> region.
 *
 * The region is written by the runner as: fence marker, the answer,
 * fence marker. The ANSWER ITSELF may contain fence markers -- models
 * routinely emit ```c inside a code answer.
 *
 * So strip exactly ONE leading marker and exactly ONE trailing marker
 * and keep everything in between verbatim, inner markers included.
 * Pairing "first marker opens, next marker closes" instead truncates
 * the answer at the model's inner marker and silently drops the tail.
 */
function extractFromRegion(lines, fence) {
  const body = lines.slice();
  while (body.length && body[0].trim() === '') body.shift();
  while (body.length && body[body.length - 1].trim() === '') body.pop();
  if (body.length && body[0].trimEnd() === fence) body.shift();
  while (body.length && body[body.length - 1].trim() === '') body.pop();
  if (body.length && body[body.length - 1].trimEnd() === fence) body.pop();
  return body.join('\n');
}

/**
 * Turn a labels file into the judgement section of the ground truth.
 *
 * The labels file is keyed by BLOCK INDEX -- the index the block has in
 * the corpus array, not a position in some filtered list. That
 * distinction is not pedantry: the creative-prose harness once keyed
 * every judgement by the block's position among the PROSE blocks while
 * the judgements had been recorded against the corpus index, and every
 * verdict landed against the wrong block.
 *
 * Shape of labels.json:
 *
 *   {
 *     "source": "reading pass, 2026-11-06",
 *     "method": "one sentence per line about how the reading was done",
 *     "blocks": {
 *       "0": {
 *         "violations": ["R-rule-id"],
 *         "checkVerdicts": { "R-rule-id": "true" },
 *         "note": "why the rule was judged broken"
 *       }
 *     }
 *   }
 *
 * `violations` is the reader's judgement: which rules the block REALLY
 * breaks, whether or not any check fired. `checkVerdicts` is the
 * per-check adjudication: for a check that fired, whether it fired on a
 * REAL break ("true") or on text where the rule was not broken
 * ("false"). A check that fired but has no verdict is UNADJUDICATED and
 * is excluded from the precision figure rather than assumed either way.
 */
function buildJudgement(labels, blockCount) {
  const src = labels.blocks || {};
  const candidateBlocks = {};
  const verdicts = {};
  const detail = [];
  let dropped = 0;

  for (const key of Object.keys(src)) {
    const idx = Number(key);
    if (!Number.isInteger(idx) || idx < 0 || idx >= blockCount) { dropped++; continue; }
    const entry = src[key] || {};
    const violations = Array.isArray(entry.violations) ? entry.violations : [];
    candidateBlocks[String(idx)] = violations;
    if (entry.checkVerdicts && Object.keys(entry.checkVerdicts).length) {
      verdicts[String(idx)] = entry.checkVerdicts;
    }
    if (entry.note) detail.push({ block: idx, note: entry.note });
  }

  if (dropped) {
    console.log(`  DROPPED ${dropped} label(s) whose block index no longer exists`);
  }

  return {
    source: labels.source || 'independent reading pass',
    method: labels.method || 'Each block was read against the pack\'s rules.',
    candidateBlocks,
    checkAdjudication: {
      source: labels.source || 'independent reading pass',
      method:
        'Per check that fired, whether it fired on a REAL rule break ("true") ' +
        'or on text where the rule was not broken ("false"). Checks that fired ' +
        'with no verdict are left unadjudicated and excluded from precision.',
      verdicts,
      detail,
    },
  };
}

/**
 * Parse the structured A/B report into prompt sections.
 *
 * The section shape is fixed by scripts/run-ab-validation.js:
 *
 *   ## Prompt N: <label>
 *   ### Prompt
 *   ### Run A (with pack)
 *   ### Run B (bare)
 *
 * Each run carries a `<details>` element holding the raw model output in
 * a fenced block labelled with the pack's `codeFenceLabel`.
 *
 * The scan is line-based and single-pass. It tracks which run it is
 * inside and collects the fence body verbatim.
 */
function parseReport(reportText, fenceLabel) {
  const lines = reportText.split('\n');
  const fence = '```' + (fenceLabel || '');
  const sections = [];

  let cur = null;        // the section being built
  let state = 'none';    // 'none' | 'prompt' | 'arm'
  let arm = null;        // 'A' | 'B' | null
  let expectingRules = false;

  let promptLines = [];
  let inPromptFence = false;

  let inDetails = false;
  let detailsArm = null;
  let detailsBuffer = [];
  let promptFenceMark = '```';

  const flushDetails = () => {
    if (!cur || !detailsArm) return;
    const text = extractFromRegion(detailsBuffer, fence);
    if (cur.outputs[detailsArm] === undefined) cur.outputs[detailsArm] = text;
  };

  for (const line of lines) {
    // --- section boundary ---
    if (line.startsWith('## Prompt ')) {
      if (cur) sections.push(cur);
      const rest = line.slice('## Prompt '.length);
      const sp = rest.indexOf(':');
      cur = {
        promptIndex: Number(rest.slice(0, sp).trim()),
        label: rest.slice(sp + 1).trim(),
        prompt: '',
        outputs: { A: undefined, B: undefined },
        reportedViolationCounts: { A: null, B: null },
        reportedViolationRules: { A: [], B: [] },
        tokenLines: { A: null, B: null },
      };
      state = 'prompt';
      arm = null;
      expectingRules = false;
      inDetails = false;
      detailsArm = null;
      detailsBuffer = [];
      promptLines = [];
      inPromptFence = false;
      continue;
    }

    if (!cur) continue;

    // --- arm and prompt headers ---
    if (line.startsWith('### Run A')) { state = 'arm'; arm = 'A'; expectingRules = false; continue; }
    if (line.startsWith('### Run B')) { state = 'arm'; arm = 'B'; expectingRules = false; continue; }
    if (line.startsWith('### Prompt')) { state = 'prompt'; arm = null; continue; }

    // --- any other heading ends the current sub-state ---
    //
    // The report ends with a verdict and a summary table. Without this
    // guard their bullet lines leak into the LAST prompt's arm and
    // corrupt its recorded rule list.
    if (/^#{1,6} /.test(line)) {
      state = 'none';
      arm = null;
      expectingRules = false;
      continue;
    }

    // --- the prompt text ---
    if (state === 'prompt') {
      if (!inPromptFence) {
        if (line.trimEnd().startsWith('```')) {
          inPromptFence = true;
          promptFenceMark = line.trimEnd();
          promptLines = [];
        }
        continue;
      }
      if (line.trimEnd() === promptFenceMark) {
        inPromptFence = false;
        cur.prompt = promptLines.join('\n');
      } else {
        promptLines.push(line);
      }
      continue;
    }

    // --- the output block ---
    //
    // The block lives inside <details>, so its lines must never be
    // read as metadata: a line of C can start with '- ', and the
    // report's own metadata lines are all OUTSIDE the details element.
    //
    // EXTRACTION IS REGION-BASED, NOT FENCE-PAIR-BASED.
    //
    // The model frequently emits its own ```c fences INSIDE the
    // answer. Pairing "first fence opens, next fence closes" then
    // truncates the answer at the model's inner fence and silently
    // drops the tail -- which is exactly where the interesting
    // content often is, and why the first cross-check reported five
    // blocks short by exactly one violation.
    if (line.startsWith('<details>')) {
      inDetails = true;
      const m = line.match(/Output ([AB])/);
      detailsArm = m ? m[1] : arm;
      detailsBuffer = [];
      continue;
    }
    if (line.startsWith('</details>')) {
      flushDetails();
      inDetails = false;
      detailsArm = null;
      detailsBuffer = [];
      continue;
    }
    if (inDetails) {
      detailsBuffer.push(line);
      continue;
    }

    // --- arm metadata ---
    if (state === 'arm' && arm) {
      const tok = line.match(/\*\*Tokens:\*\* prompt=(\d+), gen=(\d+), total=(\d+)/);
      if (tok) {
        cur.tokenLines[arm] = { prompt: Number(tok[1]), gen: Number(tok[2]), total: Number(tok[3]) };
        continue;
      }
      // The label itself contains a colon, so split(':').pop() yields
      // '** 3' and Number() gives NaN. Match the digits directly.
      const cnt = line.match(/\*\*DO NOT violations:\*\* (\d+)/);
      if (cnt) {
        cur.reportedViolationCounts[arm] = Number(cnt[1]);
        expectingRules = Number(cnt[1]) > 0;
        continue;
      }
      if (expectingRules && line.startsWith('- ')) {
        cur.reportedViolationRules[arm].push(line.slice(2));
        continue;
      }
      expectingRules = false;
    }
  }

  if (cur) sections.push(cur);
  return sections;
}

/**
 * Flatten the parsed sections into the corpus.
 *
 * The corpus order is stable and is the block identity:
 *   prompt 1 arm A, prompt 1 arm B, prompt 2 arm A, prompt 2 arm B, ...
 *
 * Block index is the identity that the labels are keyed by, so it must
 * not depend on any filter. The creative-prose ground truth made this
 * mistake once -- it keyed labels by the block's position among the
 * PROSE blocks, while the labels had been recorded against the CORPUS
 * index -- and every verdict landed against the wrong block.
 */
function buildCorpus(sections) {
  const blocks = [];
  const blockMeta = [];
  for (const s of sections) {
    for (const arm of ['A', 'B']) {
      const text = s.outputs[arm];
      if (text === undefined) continue;
      const index = blocks.length;
      blocks.push(text);
      blockMeta.push({
        index,
        arm,
        promptIndex: s.promptIndex,
        promptLabel: s.label,
        prompt: s.prompt,
        sentences: countSentences(text),
        words: countWords(text),
        charLength: text.length,
        reportedViolations: s.reportedViolationCounts[arm],
        reportedViolationRules: s.reportedViolationRules[arm],
        tokens: s.tokenLines[arm],
      });
    }
  }
  return { blocks, blockMeta };
}

/**
 * Re-run the pack's declared checks over the extracted blocks and
 * compare with the counts the report recorded.
 *
 * This is the cross-check that makes the extraction trustworthy: if the
 * parse dropped or mangled a block, the re-run will not reproduce the
 * report's own number, and the labels would be keyed against the wrong
 * text.
 *
 * The unit must match the report's unit. The report prints
 * `runDeclaredChecks(text).length`, which is the TOTAL NUMBER OF HIT
 * ENTRIES, not the number of checks that fired. That distinction is
 * real: a `scope` check emits one entry per offending scope, and a
 * `pattern` check emits one entry per check no matter how many times it
 * matched. Counting "checks that fired" instead would silently
 * disagree with the report on every scope check.
 */
function crossCheck(blockMeta, checks) {
  const counts = recomputeCounts(blockMeta, checks);
  const mismatches = [];
  for (const m of blockMeta) {
    if (typeof m.reportedViolations !== 'number') continue;
    const n = counts[m.index];
    if (n !== m.reportedViolations) {
      mismatches.push({
        index: m.index,
        arm: m.arm,
        promptIndex: m.promptIndex,
        reported: m.reportedViolations,
        recomputed: n,
      });
    }
  }
  return mismatches;
}

/**
 * Recompute each block's hit count under a given check set.
 *
 * Kept separate from crossCheck because the SAME blocks are evaluated
 * under TWO different check sets -- the frozen baseline that produced
 * the historical report, and the current live set -- and the two
 * answers are not expected to agree.
 */
function recomputeCounts(blockMeta, checks) {
  const { runCheck } = require(path.join(ROOT, 'scripts', 'ab_check_runner.js'));
  const counts = [];
  for (const m of blockMeta) {
    let n = 0;
    for (const c of checks) {
      n += (runCheck(c, m.blockText || '') || []).length;
    }
    counts.push(n);
  }
  return counts;
}

function main() {
  const args = parseArgs(process.argv);

  if (!args.pack) {
    console.error('  ERROR: --pack is required (e.g. --pack aleph-bees).');
    process.exit(1);
  }

  const resolved = resolvePackArg(args.pack);
  if (!resolved.exists) {
    console.error(`  ERROR: pack not found: ${args.pack} (looked in ${resolved.dir})`);
    process.exit(1);
  }
  const packDir = resolved.dir;
  const packId = path.basename(packDir);

  const validationPath = path.join(packDir, 'validation.json');
  let validation = {};
  if (fs.existsSync(validationPath)) {
    validation = JSON.parse(fs.readFileSync(validationPath, 'utf8'));
  }
  const fenceLabel = validation.codeFenceLabel || '';
  const checks = validation.checks || [];

  // --- THE FROZEN BASELINE ---
  //
  // The historical report was produced by ONE set of checks. If those
  // checks are later corrected, the report's recorded counts no longer
  // describe what the CURRENT checks produce -- and the builder would
  // report a false extraction failure, or worse, pass for the wrong
  // reason.
  //
  // So the report is reproduced against the BASELINE (the check set
  // frozen at report time), and the CURRENT checks are evaluated
  // SEPARATELY. The two results are reported side by side and are
  // expected to differ; the baseline match is the extraction
  // guarantee, the current result is the measurement.
  const baselinePath = args.baseline || path.join(packDir, 'validation-baseline.json');
  let baseline = null;
  if (fs.existsSync(baselinePath)) {
    baseline = JSON.parse(fs.readFileSync(baselinePath, 'utf8'));
  }
  const baselineChecks = baseline ? (baseline.checks || []) : null;

  const outPath = args.out || path.join(packDir, 'ground-truth.json');

  // The report to read. Default: the pack's own A/B report if one
  // exists, else the newest report naming the pack.
  let reportPath = args.report;
  if (!reportPath) {
    const reportsDir = path.join(ROOT, 'reports');
    const candidates = fs.existsSync(reportsDir)
      ? fs.readdirSync(reportsDir)
          .filter((f) => f.endsWith('.md') && f.includes(packId))
          .map((f) => path.join(reportsDir, f))
      : [];
    if (!candidates.length) {
      console.error(`  ERROR: no report given and none found for ${packId}.`);
      console.error('  Pass --report <path-to-ab-report.md>.');
      process.exit(1);
    }
    reportPath = candidates[0];
  }
  if (!fs.existsSync(reportPath)) {
    console.error(`  ERROR: report not found: ${reportPath}`);
    process.exit(1);
  }

  console.log('=== PACK GROUND TRUTH ===');
  console.log(`  pack:   ${packId}`);
  console.log(`  report: ${path.relative(ROOT, reportPath)}`);

  const reportText = fs.readFileSync(reportPath, 'utf8');
  const sections = parseReport(reportText, fenceLabel);
  console.log(`  prompts parsed: ${sections.length}`);

  const missingOutputs = sections.filter((s) => s.outputs.A === undefined || s.outputs.B === undefined);
  if (missingOutputs.length) {
    console.error(`  ERROR: ${missingOutputs.length} prompt section(s) have no A/B output pair:`);
    for (const s of missingOutputs) {
      console.error(`    prompt ${s.promptIndex}: A=${s.outputs.A !== undefined} B=${s.outputs.B !== undefined}`);
    }
    console.error('  The report is incomplete; the corpus would not be reproducible.');
    process.exit(1);
  }

  const { blocks, blockMeta } = buildCorpus(sections);
  console.log(`  corpus: ${blocks.length} blocks (${sections.length * 2} arms)`);

  // Cross-check: re-run the declared checks and compare with the
  // counts the report recorded.
  //
  // The report's counts were produced by the BASELINE check set. So
  // the reproduction check runs against the baseline; the CURRENT
  // checks are evaluated separately and reported alongside, without
  // being required to match.
  if (checks.length || (baselineChecks && baselineChecks.length)) {
    const withText = blockMeta.map((m, i) => ({ ...m, blockText: blocks[i] }));

    // --- 1. HISTORICAL REPRODUCTION (baseline vs the report) ---
    if (baselineChecks && baselineChecks.length) {
      const mismatches = crossCheck(withText, baselineChecks);
      if (mismatches.length) {
        console.error(`  ERROR: ${mismatches.length} block(s) disagree with the report's own counts (baseline checks):`);
        for (const mm of mismatches) {
          console.error(`    block ${mm.index} (prompt ${mm.promptIndex} arm ${mm.arm}): report=${mm.reported} recomputed=${mm.recomputed}`);
        }
        console.error('  The extraction is not faithful. Not writing the ground truth.');
        process.exit(1);
      }
      console.log(`  cross-check (baseline): ${blockMeta.length}/${blockMeta.length} blocks reproduce the report's counts`);
    } else {
      console.log('  cross-check (baseline): SKIPPED (no frozen baseline for this pack)');
    }

    // --- 2. CURRENT LIVE CHECKS (evaluated, not compared) ---
    if (checks.length) {
      const current = recomputeCounts(withText, checks);
      const baselineCounts = baselineChecks && baselineChecks.length
        ? recomputeCounts(withText, baselineChecks)
        : null;
      let changedBlocks = 0;
      let baselineTotal = 0;
      let currentTotal = 0;
      for (let i = 0; i < current.length; i++) {
        baselineTotal += baselineCounts ? baselineCounts[i] : 0;
        currentTotal += current[i];
        if (baselineCounts && baselineCounts[i] !== current[i]) changedBlocks++;
      }
      console.log(`  current checks: ${currentTotal} hit(s) across ${blockMeta.length} block(s)` +
        (baselineCounts
          ? ` (baseline: ${baselineTotal}; ${changedBlocks} block(s) differ)`
          : ''));
      console.log('  current checks are NOT required to match the report — that is the point of the baseline.');
    } else {
      console.log('  current checks: SKIPPED (pack declares no live checks)');
    }
  } else {
    console.log('  cross-check: SKIPPED (pack declares no checks)');
  }

  // --- PRESERVE THE LABELS ---
  //
  // The labels are the expensive part and the blocks are the cheap
  // part. Rebuilding the cheap part must not cost the expensive part.
  let existing = null;
  if (fs.existsSync(outPath)) {
    try {
      existing = JSON.parse(fs.readFileSync(outPath, 'utf8'));
    } catch (e) { existing = null; }
  }

  const payload = {
    description:
      `Labelled ground truth for ${packId}: one block per run of each ` +
      'A/B prompt (with-pack arm and bare arm), recovered verbatim from ' +
      'the tracked A/B report. Labels record which pack rules each block ' +
      'REALLY broke, read independently of the pack\'s mechanical checks. ' +
      'Rebuild with scripts/build_pack_ground_truth.js. Do not hand-edit ' +
      'the labels.',
    packId,
    sourceReport: path.relative(ROOT, reportPath),
    blockCount: blocks.length,
    wordCount: blocks.reduce((s, b) => s + countWords(b), 0),
    sentenceCount: blocks.reduce((s, b) => s + countSentences(b), 0),
    blocks,
    blockMeta,
  };

  // --- LABELS ---
  //
  // The labels are the expensive part: they are the independent
  // reading of each block against the pack's rules. The blocks are the
  // cheap part and are rebuilt from the report every time.
  //
  // So the labels live in THEIR OWN FILE -- <pack>/labels.json -- and
  // the builder merges them in. Two consequences:
  //
  //   1. Rebuilding the corpus never costs the labels. The label file
  //      is the source of truth, not a field inside the artifact.
  //   2. The labels are never hand-edited inside the artifact. Editing
  //      ground-truth.json by hand is how they get out of step with
  //      the corpus they describe.
  //
  // If the label file is absent, any judgement already present in the
  // ground truth is carried forward, so a rebuild is never lossy.
  const labelsPath = path.join(packDir, 'labels.json');
  let labels = null;
  if (fs.existsSync(labelsPath)) {
    try {
      labels = JSON.parse(fs.readFileSync(labelsPath, 'utf8'));
    } catch (e) {
      console.error(`  ERROR: could not read ${labelsPath}: ${e.message}`);
      process.exit(1);
    }
  }

  let judgement = null;
  let judgementSource = '';
  if (labels) {
    judgement = buildJudgement(labels, blocks.length);
    judgementSource = path.relative(ROOT, labelsPath);
  } else if (existing && existing.judgement) {
    judgement = existing.judgement;
    judgementSource = 'carried forward from the existing ground truth';
  }

  if (judgement) {
    payload.judgement = judgement;
    const n = Object.keys(judgement.candidateBlocks || judgement.proseBlocks || {}).length;
    console.log(`  labels: ${n} block(s) from ${judgementSource}`);
  } else {
    console.log('  NO LABELS — the corpus needs an independent reading pass.');
  }

  if (args.check) {
    console.log('  (--check: wrote nothing)');
    process.exit(0);
  }

  fs.mkdirSync(path.dirname(outPath), { recursive: true });
  fs.writeFileSync(outPath, JSON.stringify(payload, null, 2) + '\n');
  console.log(`\n  wrote ${path.relative(ROOT, outPath)}`);
}

if (require.main === module) main();

module.exports = { parseReport, buildCorpus, countSentences, countWords };
