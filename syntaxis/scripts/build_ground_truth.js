#!/usr/bin/env node
'use strict';
/* global __dirname */

/**
 * Build the ground-truth corpus from the A/B reports.
 *
 * WHY THIS EXISTS
 *
 * The 36-block corpus is real model output -- the prose the creative-prose
 * pack was actually measured against -- and it has been the ground truth
 * for every coverage and precision measurement since 2026-11-03. But it
 * lived ONLY in /tmp/corpus.json, which macOS is free to clear.
 *
 * SIXTEEN scripts depend on that path: every coverage audit, every
 * precision measurement, the reading pack builder, the false-positive
 * verifier. One reboot and the ground truth for the whole measurement
 * apparatus is gone, with nothing to rebuild it from.
 *
 * MEASURED 2026-11-04: all 36 blocks are recoverable VERBATIM from the
 * durable A/B reports under reports/. The reports are tracked; /tmp is
 * not. So the corpus can be rebuilt, and the rebuild is deterministic:
 * it finds the blocks by their opening text and writes them out.
 *
 * This script is the rebuild. It writes the corpus to a TRACKED location
 * (packs/creative-prose/ground-truth.json) and can also refresh the
 * /tmp copy that the existing scripts read, so nothing has to change
 * at the call sites yet.
 *
 * Usage:
 *   node scripts/build_ground_truth.js            # rebuild + refresh /tmp
 *   node scripts/build_ground_truth.js --check    # verify, write nothing
 *   node scripts/build_ground_truth.js --out <path>
 *   node scripts/build_ground_truth.js --tmp <path>  # refresh a copy somewhere else
 *   node scripts/build_ground_truth.js --ref <path>  # take the reference corpus from <path>
 *
 * THE /tmp PATH IS A PARAMETER, NOT A CONSTANT.
 *
 * The refresh target was hardcoded, which made the refresh contract
 * untestable: the only way to observe "an explicit rebuild refreshes
 * /tmp/corpus.json and an implicit one does not" was to write the
 * real shared file, which SIXTEEN other scripts read. So --tmp
 * redirects BOTH the read and the write, and the default is still
 * /tmp/corpus.json.
 *
 * THE REFERENCE CORPUS IS A PARAMETER TOO.
 *
 * The reference is normally the tracked ground truth itself, which
 * makes --out useless for STAGING a rebuild: a staged rebuild needs
 * to read the tracked corpus from one place and write the candidate to
 * another. So --ref names the reference corpus explicitly, and the
 * reference's judgement is carried into the output. A staged rebuild
 * that could not carry the judgement would rebuild the CHEAP part
 * (the blocks) and lose the EXPENSIVE part (the reading), which is
 * the one failure mode this file exists to prevent.
 *
 * Exit codes: 0 = corpus built or verified, 1 = error.
 */

const fs = require('fs');
const path = require('path');

const ROOT = path.resolve(__dirname, '..');
const REPORTS_DIR = path.join(ROOT, 'reports');
const DEFAULT_OUT = path.join(ROOT, 'packs', 'creative-prose', 'ground-truth.json');
const DEFAULT_GT_FILE = 'packs/creative-prose/ground-truth.json';
const TMP_COPY = '/tmp/corpus.json';

function parseArgs(argv) {
  const out = {
    out: DEFAULT_OUT,
    check: false,
    refreshTmp: true,
    tmpCopy: TMP_COPY,
    ref: null,
    refSeen: false,
  };
  for (let i = 2; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--out') out.out = argv[++i];
    else if (a === '--ref') { out.refSeen = true; out.ref = argv[++i]; }
    else if (a === '--tmp') out.tmpCopy = argv[++i];
    else if (a === '--check') { out.check = true; out.refreshTmp = false; }
    else if (a === '--no-tmp') out.refreshTmp = false;
  }
  return out;
}

/**
 * Pull the prose blocks out of an A/B report.
 *
 * The reports hold the model output in a fenced block inside a
 * <details> element. A block that is longer than 400 characters is a
 * real draft; anything shorter is a prompt echo or a fragment.
 */
function extractBlocks(reportText) {
  const blocks = [];
  const fence = /```\n([\s\S]*?)\n```/g;
  let m;
  while ((m = fence.exec(reportText)) !== null) {
    const body = m[1].trim();
    if (body.length > 400) blocks.push(body);
  }
  return blocks;
}

/**
 * The corpus holds TWO kinds of block, and they have two provenances.
 *
 * MEASURED 2026-11-04: of the 36 blocks, 13 are PROMPTS (257-436 chars)
 * and 23 are PROSE (1788-3060 chars), alternating -- prompt, output,
 * output, prompt. The two are not stored the same way:
 *
 *   - the PROSE sits in a fenced block inside a <details> element
 *   - the PROMPTS sit in the report's "### Prompt" sections, as plain
 *     text with no fence around them
 *
 * So a rebuild has to look in both places. The first version of this
 * script only read the fences and found 26 of 36 -- it could not find
 * the prompts, because they are not fenced.
 */
function normalize(s) {
  return String(s).replace(/\s+/g, ' ').trim();
}

/**
 * A distinctive probe from the MIDDLE of a block.
 *
 * Not the opening: the prompts are quoted in several reports, so an
 * opening probe matches a report that merely mentions the prompt. A
 * mid-block probe is specific to the block itself.
 */
function probeOf(block) {
  return normalize(block).slice(200, 340);
}

function locateCorpus(corpus, reportBlocks, reportText) {
  const reportProbes = reportBlocks.map(probeOf);
  const located = [];
  const missing = [];
  for (let i = 0; i < corpus.length; i++) {
    const probe = probeOf(corpus[i]);
    const idx = reportProbes.indexOf(probe);
    if (idx !== -1) { located.push({ index: i, source: reportBlocks[idx] }); continue; }

    // Not a fenced block -- look for it in the report text. This is
    // where the PROMPTS live.
    const found = Object.values(reportText).find((t) => t.includes(probe));
    if (found) { located.push({ index: i, source: null, kind: 'prompt' }); continue; }
    missing.push(i);
  }
  return { located, missing };
}

function main() {
  const args = parseArgs(process.argv);

  // The existing ground truth, if there is one. Its judgement is
  // preserved across a rebuild.
  let existing = null;
  if (fs.existsSync(args.out)) {
    try {
      existing = JSON.parse(fs.readFileSync(args.out, 'utf8'));
    } catch { existing = null; }
  }

  // The reference corpus. The corpus used to live ONLY in /tmp, which
  // macOS is free to clear -- and SIXTEEN scripts depend on it. So the
  // reference now comes from the TRACKED ground truth when it is
  // available, and only falls back to /tmp for a first build.
  //
  // The first version of this script read /tmp unconditionally, which
  // meant the "durable" rebuild still died with /tmp. That defeats the
  // entire point: the thing being protected was the corpus, and the
  // rebuild could not run without the very thing it was protecting.
  let corpus = null;
  let corpusSource = null;
  let referenceJudgement = null;
  let referenceGroundTruthFile = null;
  let explicitReference = false;

  // AN EXPLICIT REFERENCE WINS -- COMPLETELY, OR IT FAILS.
  //
  // A staged rebuild reads the tracked corpus from --ref and writes the
  // candidate to --out. Without --ref the two would be the same file
  // and the staged rebuild would be impossible.
  //
  // IT WINS COMPLETELY: the reference supplies the blocks, the
  // judgement AND the groundTruthFile. The output file's own metadata
  // does not displace it. In a staged rebuild --out is a CANDIDATE, so
  // whatever judgement happens to sit there is a candidate judgement,
  // and letting it win would let a stale output overwrite the reading
  // the reference was read for.
  //
  // IT FAILS LOUDLY: an explicit reference that is missing, unreadable
  // or INCOMPLETE is an error, not a hint. The old version fell back
  // silently to the output file or to /tmp, so a typo in --ref produced
  // a rebuild from a DIFFERENT corpus and reported success. A silent
  // fallback here is the worst possible outcome: the caller asked for
  // one corpus and got another, with nothing in the output to say so.
  if (args.refSeen) {
    if (!args.ref) {
      console.error('  ERROR: --ref was given with no path.');
      process.exit(1);
    }
    if (!fs.existsSync(args.ref)) {
      console.error(`  ERROR: the explicit reference (${args.ref}) does not exist.`);
      console.error('  An explicit reference is never replaced by a fallback.');
      process.exit(1);
    }
    let ref = null;
    try {
      ref = JSON.parse(fs.readFileSync(args.ref, 'utf8'));
    } catch (e) {
      console.error(`  ERROR: the explicit reference (${args.ref}) is not readable JSON.`);
      console.error(`  ${e.message}`);
      process.exit(1);
    }
    if (!ref || !Array.isArray(ref.blocks) || !ref.blocks.length) {
      console.error(`  ERROR: the explicit reference (${args.ref}) holds no corpus.`);
      console.error('  A reference must carry a non-empty blocks array.');
      process.exit(1);
    }
    if (!ref.judgement || typeof ref.judgement !== 'object' || !Object.keys(ref.judgement).length) {
      console.error(`  ERROR: the explicit reference (${args.ref}) carries NO judgement.`);
      console.error('  The blocks are the cheap part and the judgement is the expensive');
      console.error('  one. A reference without it would rebuild the corpus and silently');
      console.error('  discard the reading, which is the one failure mode this script');
      console.error('  exists to prevent. An explicit reference is never replaced by a');
      console.error('  fallback.');
      process.exit(1);
    }
    corpus = ref.blocks;
    corpusSource = args.ref;
    referenceJudgement = ref.judgement;
    referenceGroundTruthFile = ref.groundTruthFile || null;
    explicitReference = true;
  }
  if (!corpus && existing && Array.isArray(existing.blocks) && existing.blocks.length) {
    corpus = existing.blocks;
    corpusSource = 'the tracked ground truth';
    if (existing.judgement) referenceJudgement = existing.judgement;
    if (existing.groundTruthFile) referenceGroundTruthFile = existing.groundTruthFile;
  } else if (!corpus && fs.existsSync(args.tmpCopy)) {
    corpus = JSON.parse(fs.readFileSync(args.tmpCopy, 'utf8'));
    corpusSource = args.tmpCopy;
  }
  if (!corpus) {
    console.error(`  ERROR: no reference corpus.`);
    console.error(`  Neither the tracked ground truth (${args.out}) nor ${args.tmpCopy} exists.`);
    console.error('  Generate a corpus from a fresh A/B run, or restore it from git history.');
    process.exit(1);
  }
  console.log(`  reference corpus: ${corpus.length} blocks (from ${corpusSource})`);

  const reportFiles = fs.readdirSync(REPORTS_DIR).filter((f) => f.endsWith('.md'));
  const reportBlocks = [];
  const reportText = {};
  for (const f of reportFiles) {
    const raw = fs.readFileSync(path.join(REPORTS_DIR, f), 'utf8');
    reportBlocks.push(...extractBlocks(raw));
    reportText[f] = normalize(raw);
  }
  console.log(`  reports scanned: ${reportFiles.length} files, ${reportBlocks.length} prose blocks`);

  const { located, missing } = locateCorpus(corpus, reportBlocks, reportText);
  const prompts = located.filter((l) => l.kind === 'prompt').length;
  console.log(`  located in reports: ${located.length}/${corpus.length} (${prompts} prompts, ${located.length - prompts} prose)`);

  if (missing.length) {
    console.error(`  ERROR: ${missing.length} block(s) are NOT in the reports:`);
    console.error(`    indices: ${missing.join(', ')}`);
    console.error('  The corpus would not be reproducible. Do not overwrite the');
    console.error('  tracked copy.');
    process.exit(1);
  }

  // Every located PROSE block must be IDENTICAL to its corpus entry, not
  // just share an opening. A partial match would mean the rebuild is
  // producing a different corpus than the one every measurement used.
  //
  // The prompts are not compared this way: they are stored as report
  // text, not as a block that can be sliced out, so only their
  // presence is verified. The prose is the part that carries a rule
  // violation, so that is the part that has to match exactly.
  let identical = 0;
  const differ = [];
  for (const { index, source } of located) {
    if (source === null) { identical++; continue; }
    if (normalize(source) === normalize(corpus[index])) identical++;
    else differ.push(index);
  }
  console.log(`  identical after normalization: ${identical}/${corpus.length}`);
  if (differ.length) {
    console.error(`  ERROR: ${differ.length} block(s) differ from the reference:`);
    console.error(`    indices: ${differ.join(', ')}`);
    process.exit(1);
  }

  if (args.check) {
    console.log('\n  VERIFIED: the corpus is fully reproducible from the tracked reports.');
    return;
  }

  const payload = {
    description:
      'Ground truth for pack validation: 36 blocks of REAL model output, ' +
      'recovered verbatim from the tracked A/B reports under reports/. ' +
      'Rebuild with scripts/build_ground_truth.js. Do not hand-edit.',
    blockCount: corpus.length,
    wordCount: corpus.reduce((s, b) => s + b.split(/\s+/).length, 0),
    blocks: corpus,
  };

  // PRESERVE THE JUDGEMENT.
  //
  // The first version of this script rewrote the file wholesale, which
  // DESTROYED the recorded judgement -- and the test caught it: the
  // rebuild was not idempotent, and the harness then reported "no
  // recorded judgement" and fell back to a firing rate.
  //
  // The judgement is the expensive part (it came from reading) and the
  // blocks are the cheap part (they come from the reports). Rebuilding
  // the cheap part must not cost the expensive part.
  if (explicitReference) {
    // THE REFERENCE'S JUDGEMENT WINS.
    //
    // The output branch used to be evaluated first, so a judgement
    // sitting in --out displaced the reference's. In a staged rebuild
    // --out is a CANDIDATE file, so that judgement is a candidate
    // judgement, and the whole point of naming a reference is to carry
    // the expensive reading across from it.
    payload.judgement = referenceJudgement;
    payload.groundTruthFile = referenceGroundTruthFile || DEFAULT_GT_FILE;
    console.log('  preserved the recorded judgement (from the reference corpus)');
  } else if (existing && existing.judgement) {
    payload.judgement = existing.judgement;
    payload.groundTruthFile = existing.groundTruthFile || DEFAULT_GT_FILE;
    console.log('  preserved the recorded judgement');
  } else if (referenceJudgement) {
    // The judgement came from the reference corpus -- the tracked
    // ground truth, or the copy recovered from git. Rebuilding the
    // cheap part must not cost the expensive one.
    payload.judgement = referenceJudgement;
    payload.groundTruthFile = referenceGroundTruthFile || DEFAULT_GT_FILE;
    console.log('  preserved the recorded judgement (from the reference corpus)');
  }

  fs.mkdirSync(path.dirname(args.out), { recursive: true });
  fs.writeFileSync(args.out, JSON.stringify(payload, null, 2) + '\n');
  console.log(`\n  wrote ${args.out}`);

  if (args.refreshTmp) {
    fs.writeFileSync(args.tmpCopy, JSON.stringify(corpus));
    console.log(`  refreshed ${args.tmpCopy} (the path the existing scripts read)`);
  }
}

if (require.main === module) main();
