#!/usr/bin/env node
'use strict';

/**
 * The ground-truth harness: make procedure §2 step 4 repeatable.
 *
 * WHAT §2 STEP 4 SAYS
 *
 *   "Exercise ground truth with interaction (input, reload, edge cases),
 *    not just clean load."
 *
 * That was a manual ritual. It is now a command that exits non-zero
 * when the pack is not trustworthy, so a pack change can be validated
 * without a person reading output.
 *
 * WHAT IT MEASURES, AND WHY EACH PART IS SEPARATE
 *
 * The pack's checks are mechanical, and a mechanical check has two
 * independent failure modes. A harness that reported one number would
 * hide the difference between them:
 *
 *   1. THE CHECK FIRES WHEN IT SHOULD NOT. A false positive. The prose
 *      is fine and the pack says it is not. This is the dangerous one:
 *      it trains the reader to ignore the pack, and it makes the
 *      specialist revise correct prose.
 *
 *   2. THE CHECK MISSES A REAL VIOLATION. A false negative. The prose
 *      breaks a rule the pack states and the check does not see it.
 *      This is what the 2026-11-03 measurement found: the creative-prose
 *      specialist broke two rules the pack states, while the pack's own
 *      mechanical checks reported 0 violations.
 *
 * The harness measures both, SEPARATELY, against real model output:
 *
 *   - PRECISION: of the blocks the check fires on, how many are real?
 *     Measured against the reader's judgement, recorded in the
 *     ground-truth file.
 *   - SENSITIVITY: of the blocks the reader judged to break a rule,
 *     how many does the check catch?
 *
 * GENERALIZED OVER CORPUS SHAPE (2026-11-06)
 *
 * The first version of this harness was hardcoded to packs/creative-prose
 * and assumed ONE corpus shape: a flat list of blocks where PROSE is
 * the long ones and PROMPTS are the short ones, with judgements keyed
 * by corpus index.
 *
 * The aleph-bees pack has a DIFFERENT shape: every block is a real
 * model output (one per A/B prompt-arm pair), there are no prompt
 * blocks mixed in, and the reader's rule labels live in
 * `judgement.candidateBlocks` rather than `judgement.proseBlocks`.
 *
 * So the harness now:
 *
 *   - takes --pack and resolves it through scripts/pack_resolver.js,
 *     so every pack is reached the ONE way;
 *   - DETECTS THE CORPUS SHAPE STRUCTURALLY, never by pack name and
 *     never by output length;
 *   - normalizes both shapes into one corpus model: evaluable blocks,
 *     reader-judged rules, and check adjudications, all keyed by CORPUS
 *     INDEX (the stable identity -- never a position in a filtered list);
 *   - evaluates the FROZEN BASELINE and the CURRENT LIVE checks
 *     SEPARATELY, because they answer different questions;
 *   - reports mechanical and corpus sensitivity SEPARATELY, because a
 *     rule with no mechanical check can never be caught and hiding it
 *     inside one ratio would flatter the pack.
 *
 * Usage:
 *   node scripts/ground_truth_harness.js
 *   node scripts/ground_truth_harness.js --json
 *   node scripts/ground_truth_harness.js --rebuild
 *   node scripts/ground_truth_harness.js --pack aleph-bees
 *
 * Exit codes:
 *   0 = the harness ran and the pack's LIVE checks are within tolerance
 *   1 = a check is outside tolerance, or the harness could not run
 */

const fs = require('fs');
const os = require('os');
const path = require('path');
const { execFileSync } = require('child_process');
const { resolvePackArg, packIdOf, ROOT } = require('./pack_resolver.js');
const { runCheck } = require('./ab_check_runner.js');

const DEFAULT_PACK = 'creative-prose';
const LEGACY_BUILDER = path.join(ROOT, 'scripts', 'build_ground_truth.js');
const GENERIC_BUILDER = path.join(ROOT, 'scripts', 'build_pack_ground_truth.js');

/**
 * THE SHARED /tmp COPY.
 *
 * SIXTEEN scripts read /tmp/corpus.json. The harness may refresh it,
 * but only AFTER a rebuild has been promoted -- never before, and
 * never on an implicit run. The path is a parameter so the refresh
 * contract is testable without writing the shared file.
 */
const TMP_COPY = '/tmp/corpus.json';

/**
 * The PROSE MINIMUM LENGTH, in characters.
 *
 * This is the legacy creative-prose filter: a block of 500+ characters
 * is a draft, anything shorter is a prompt echo or a fragment.
 *
 * It is NOT a corpus-shape discriminator. Length alone cannot tell a
 * prose corpus from a code corpus -- aleph-bees' outputs are 2005-3391
 * characters, all of them above this line, and none of them is prose.
 * The shape is decided structurally (see detectShape); this filter is
 * applied only INSIDE a shape already known to be the prose-filter kind,
 * where it selects which of the known-prose blocks to evaluate.
 */
const PROSE_MIN_CHARS = 500;

/**
 * A pair key for (block index, rule id).
 *
 * The separator is a NUL, which cannot occur in a rule id, so the key
 * is unambiguous. A bare concatenation would be ambiguous: block 1 and
 * rule "Rfoo" would produce the same key as block 1R and rule "foo".
 */
function pairKey(blk, rule) {
  return `${blk}\u0000${rule}`;
}

function splitPair(key) {
  const i = key.indexOf('\u0000');
  return { block: Number(key.slice(0, i)), ruleId: key.slice(i + 1) };
}

function parseArgs(argv) {
  const out = {
    json: false,
    rebuild: false,
    pack: DEFAULT_PACK,
    report: null,
    baseline: null,
    tmp: TMP_COPY,
  };
  for (let i = 2; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--json') out.json = true;
    else if (a === '--rebuild') out.rebuild = true;
    else if (a === '--pack') out.pack = argv[++i];
    else if (a === '--report') out.report = argv[++i];
    else if (a === '--baseline') out.baseline = argv[++i];
    else if (a === '--tmp') out.tmp = argv[++i];
    else if (a === '--no-tmp') out.tmp = null;
  }
  return out;
}

/**
 * DETECT THE CORPUS SHAPE, STRUCTURALLY.
 *
 * The shape is read from the ground truth's own structure, never from
 * the pack's name and never from the length of its output. Two signals,
 * in order:
 *
 *   prompt-arm    the ground truth carries a `blockMeta` array whose
 *                 length equals the block count and whose entries name
 *                 a prompt index and an arm. That is the shape the
 *                 generic A/B builder produces: one block per run of
 *                 each prompt-arm pair.
 *
 *   prose-filter  the judgement carries `proseBlocks` -- a map from
 *                 corpus index to the rules a reader judged broken.
 *                 That is the shape the legacy builder produces: a
 *                 flat list in which prompts and prose are interleaved.
 *
 * The name and the char lengths are NOT consulted. A pack called
 * "creative-prose" could hold code; a pack called "aleph-bees" could
 * hold prose. The structure is what the harness has to trust, because
 * the structure is what the labels are keyed against.
 */
function detectShape(groundTruth) {
  if (!groundTruth) return 'unknown';
  const blocks = Array.isArray(groundTruth.blocks) ? groundTruth.blocks : [];
  const meta = Array.isArray(groundTruth.blockMeta) ? groundTruth.blockMeta : [];
  const j = groundTruth.judgement || {};

  const isPromptArm = meta.length > 0
    && meta.length === blocks.length
    && meta.every((m) => m && typeof m.promptIndex === 'number' && typeof m.arm === 'string');
  if (isPromptArm) return 'prompt-arm';

  const hasProseBlocks = !!j.proseBlocks && typeof j.proseBlocks === 'object' && !Array.isArray(j.proseBlocks);
  const hasCandidateBlocks = !!j.candidateBlocks && typeof j.candidateBlocks === 'object' && !Array.isArray(j.candidateBlocks);
  if (hasProseBlocks) return 'prose-filter';
  if (hasCandidateBlocks) return 'candidate-index';

  return 'unknown';
}

/**
 * NORMALIZE TEXT FOR COMPARISON.
 *
 * The corpus stores the prompt text and the report stores it too, but
 * not with the same whitespace: a prompt read out of a report heading
 * has its newlines collapsed differently from the one in
 * validation.json. Comparing them raw would report a mismatch that is
 * not there.
 */
function normalizeText(s) {
  return String(s === null || s === undefined ? '' : s).replace(/\s+/g, ' ').trim();
}

/**
 * THE JUDGEMENT RECORD, if the corpus carries one.
 *
 * The RECORD is the judgement's structure (its source, its method, its
 * maps). It is not the same as usable CONTENT: a record with empty
 * maps is a legitimate reading pass that found nothing, while a
 * missing record means the judgement was LOST.
 */
function judgementRecord(groundTruth) {
  const j = groundTruth && groundTruth.judgement;
  if (!j || typeof j !== 'object' || Array.isArray(j)) return null;
  return Object.keys(j).length ? j : null;
}

/**
 * How much independent judgement the corpus actually carries.
 *
 * This is the number that decides whether a measurement means
 * anything. A corpus with no labels, no verdicts and no findings can
 * only report a firing RATE -- every number it produces is vacuous.
 */
function judgementContent(groundTruth) {
  const j = judgementRecord(groundTruth);
  if (!j) return { labels: 0, verdicts: 0, findings: 0, total: 0 };
  const labels = Object.keys(j.proseBlocks || {}).length
    + Object.keys(j.candidateBlocks || {}).length;
  const verdicts = Object.keys((j.checkAdjudication || {}).verdicts || {}).length;
  const findings = Array.isArray(j.findings) ? j.findings.length : 0;
  return { labels, verdicts, findings, total: labels + verdicts + findings };
}

/**
 * PROMPT COVERAGE: does the corpus actually contain the pack's prompts?
 *
 * A corpus that does not hold the pack's prompts is not a corpus of
 * this pack's generations, and every measurement taken on it is a
 * measurement of something else.
 *
 * (MEASURED 2026-11-06: the tracked creative-prose corpus holds all 13
 * validation prompts verbatim -- 13 of 13 exact matches. The 12-block
 * generic corpus the harness used to build when the tracked file was
 * missing held none of them.)
 *
 * The two shapes carry the prompts differently, so the lookup differs:
 *
 *   prose-filter  the prompt is a BLOCK of the corpus, interleaved with
 *                 the prose.
 *   prompt-arm    the prompt is named by a blockMeta entry.
 */
function promptCoverage(candidate, shape, validation) {
  const prompts = (validation && Array.isArray(validation.prompts)) ? validation.prompts : [];
  const missing = [];

  if (shape === 'prompt-arm') {
    const meta = Array.isArray(candidate.blockMeta) ? candidate.blockMeta : [];
    const texts = new Set(meta.map((m) => normalizeText(m && m.prompt)).filter(Boolean));
    const hasPromptText = texts.size > 0;
    const indices = new Set(meta.map((m) => m && m.promptIndex));
    prompts.forEach((p, i) => {
      // Prefer the prompt TEXT. The index is only used when the corpus
      // records no prompt text at all.
      const ok = hasPromptText
        ? texts.has(normalizeText(p && p.prompt))
        : indices.has(i + 1);
      if (!ok) missing.push({ promptIndex: i + 1, label: (p && p.label) || null });
    });
  } else {
    const blocks = (Array.isArray(candidate.blocks) ? candidate.blocks : []).map(normalizeText);
    prompts.forEach((p, i) => {
      if (!blocks.includes(normalizeText(p && p.prompt))) {
        missing.push({ promptIndex: i + 1, label: (p && p.label) || null });
      }
    });
  }

  return { covered: prompts.length - missing.length, total: prompts.length, missing };
}

/**
 * VALIDATE A REBUILT CORPUS BEFORE IT IS PROMOTED.
 *
 * A rebuild is a substitute for the tracked corpus, so it has to
 * PROVE it is the same corpus before it replaces the real one. Four
 * things are checked, and each one has caught a real failure:
 *
 *   1. THE SHAPE. A rebuild of a prose corpus that comes back
 *      prompt-arm (or unreadable) is not the same corpus.
 *   2. THE JUDGEMENT. A rebuild that loses the recorded judgement
 *      loses the expensive part -- the reading -- and leaves a corpus
 *      that measures nothing.
 *   3. PROMPT COVERAGE. The corpus must hold the pack's prompts.
 *   4. THE BLOCKS. There must be some.
 *
 * (MEASURED 2026-11-06: the generic rebuild of the creative-prose
 * corpus failed 2 and 3 -- it was prompt-arm, held no judgement, and
 * covered 0 of the 13 validation prompts.)
 */
function validateCorpusCandidate(candidate, opts) {
  const { shape, validation, original, mode } = opts || {};
  const reasons = [];
  const warnings = [];

  if (!candidate || typeof candidate !== 'object') {
    return { ok: false, reasons: ['the builder produced no corpus'], warnings, shape: 'unknown', coverage: null };
  }

  const detected = detectShape(candidate);
  if (detected === 'unknown') {
    reasons.push('the rebuilt corpus has no readable shape');
    // DO NOT RETURN HERE.
    //
    // The first version returned as soon as the shape was unreadable,
    // which meant a candidate that had BOTH lost its judgement AND
    // lost its shape was refused for the wrong reason -- and the
    // judgement loss, the expensive one, went unreported. A refusal
    // that names only one of the problems is a refusal that hides the
    // real one.
  } else if (shape && shape !== 'unknown' && detected !== shape) {
    reasons.push(`the rebuilt corpus has shape "${detected}", but the tracked corpus has shape "${shape}"`);
  }

  if (!Array.isArray(candidate.blocks) || !candidate.blocks.length) {
    reasons.push('the rebuilt corpus holds no blocks');
  }

  // THE JUDGEMENT IS THE EXPENSIVE PART.
  //
  // A rebuild of a corpus that CARRIED a judgement must still carry
  // it: the blocks come from the reports, the judgement came from a
  // reading, and rebuilding the cheap part must not cost the
  // expensive one.
  const originalJudgement = judgementRecord(original);
  const candidateJudgement = judgementRecord(candidate);
  if (originalJudgement && !candidateJudgement) {
    reasons.push('the rebuild lost the recorded judgement');
  } else if (!candidateJudgement) {
    // No judgement to lose, so this is not a rebuild failure -- but it
    // IS a measurement that cannot mean anything.
    warnings.push('the corpus carries no independent judgement (no reading pass)');
  }

  // PROMPT COVERAGE.
  //
  // The lookup uses the DETECTED shape when it is readable, and the
  // EXPECTED shape when it is not -- because a candidate whose
  // judgement was lost has no readable shape, and the pack's prompts
  // are still the pack's prompts. The lookup is a TEXT comparison, not
  // the 500-character prose filter, so using the expected shape here
  // does not apply that filter outside a prose corpus.
  const coverageShape = detected !== 'unknown'
    ? detected
    : (shape && shape !== 'unknown' ? shape : detected);
  const coverage = promptCoverage(candidate, coverageShape, validation);
  if (coverage.total > 0 && coverage.covered < coverage.total) {
    reasons.push(`the rebuilt corpus covers ${coverage.covered} of ${coverage.total} validation prompt(s)`);
  }

  // A RECOVERY IS NOT A REBUILD. The git copy IS the tracked corpus,
  // so it is judged on being READABLE and on covering the pack's
  // PROMPTS -- not on matching some other artifact's shape.
  //
  // The prompt coverage check is what makes recovery safe. Without it,
  // a recovery could restore the wrong file and the harness would
  // measure it as if it were this pack's corpus. The prompt TEXT is
  // the identity of the corpus, and it is compared after whitespace
  // normalization, because the prompt in validation.json and the
  // prompt in the corpus are not stored with the same whitespace.
  //
  // A missing judgement is a WARNING here, not a fatal error: the
  // recovered corpus IS the tracked corpus, so whether it carries a
  // reading pass is a fact about the pack, not a fault in the
  // recovery. The non-vacuity gate reports that case separately.
  if (mode === 'recovery') {
    const fatal = [];
    for (const r of reasons) {
      if (r.includes('readable shape') || r.includes('no blocks')) fatal.push(r);
    }
    if (coverage.total > 0 && coverage.covered < coverage.total) {
      fatal.push(`the recovered corpus covers ${coverage.covered} of ${coverage.total} validation prompt(s)`);
    }
    return {
      ok: fatal.length === 0,
      reasons: fatal,
      warnings: reasons.filter((r) => !fatal.includes(r)).concat(warnings),
      shape: detected,
      coverage,
    };
  }

  return { ok: reasons.length === 0, reasons, warnings, shape: detected, coverage };
}

/**
 * RECOVER A TRACKED CORPUS FROM GIT.
 *
 * The tracked corpus is the ground truth. When it goes missing, the
 * first thing to try is the copy in git, because that copy is
 * byte-identical to the one every measurement used -- blocks AND
 * judgement.
 *
 * (MEASURED 2026-11-06: with the tracked creative-prose corpus
 * deleted, the harness rebuilt one instead of recovering one, and the
 * rebuild replaced a 36-block judgement-bearing corpus with a 12-block
 * corpus that held neither.)
 *
 * The index is tried as well as HEAD, because a file can be tracked
 * and staged without being committed.
 */
function gitRepoPath(relPath) {
  try {
    const prefix = execFileSync('git', ['rev-parse', '--show-prefix'],
      { cwd: ROOT, encoding: 'utf8' }).trim();
    return prefix ? prefix + relPath : relPath;
  } catch {
    return null;
  }
}

/**
 * A PATHSPEC THAT IS RELATIVE TO THE REPOSITORY ROOT.
 *
 * The git pathspec is interpreted relative to the CURRENT DIRECTORY,
 * not the repository root -- `--full-name` changes only the OUTPUT of
 * ls-files, never the meaning of its pathspec.
 *
 * (MEASURED 2026-11-06: the syntaxis repo is nested at
 * workspace/projects/syntaxis, so the repo-root-relative path is
 * "syntaxis/packs/...". Running `git ls-files --full-name --
 * syntaxis/packs/...` FROM INSIDE syntaxis returned NOTHING, because
 * that path does not exist relative to the cwd -- so the recovery
 * would have reported "no tracked copy exists in git" for a corpus
 * that is tracked and committed. The `:(top)` magic makes the
 * pathspec relative to the repository root, which is what the
 * root-relative path needs.)
 */
function gitTopPathspec(repoPath) {
  return `:(top)${repoPath}`;
}

function recoverFromGit(gtPath) {
  const rel = path.relative(ROOT, gtPath);
  // A PACK OUTSIDE THE REPOSITORY CANNOT BE RECOVERED.
  //
  // The recovery pathspec is built from the path relative to the
  // repository root. For a pack outside the repository -- a synthetic
  // one in a temp directory, say -- that path climbs out of the
  // repository with "..", and no git object can be addressed by it.
  // So the refusal is explicit rather than a confusing git error.
  if (rel.startsWith('..') || path.isAbsolute(rel)) {
    return {
      recovered: false,
      reason: 'the pack is outside the repository, so it has no tracked copy to recover',
    };
  }
  const repoPath = gitRepoPath(rel);
  if (!repoPath) {
    return { recovered: false, reason: 'the pack is not inside a git repository' };
  }

  let tracked = false;
  try {
    tracked = execFileSync('git', ['ls-files', '--full-name', '--', gitTopPathspec(repoPath)],
      { cwd: ROOT, encoding: 'utf8' }).trim().length > 0;
  } catch {
    tracked = false;
  }
  if (!tracked) {
    return {
      recovered: false,
      reason: `no tracked copy of ${path.basename(gtPath)} exists in git`,
    };
  }

  for (const ref of ['HEAD:', ':']) {
    try {
      const content = execFileSync('git', ['show', `${ref}${repoPath}`],
        { cwd: ROOT, encoding: 'utf8', maxBuffer: 64 * 1024 * 1024 });
      const parsed = JSON.parse(content);
      if (!parsed || !Array.isArray(parsed.blocks) || !parsed.blocks.length) continue;
      return {
        recovered: true,
        content,
        parsed,
        source: ref === 'HEAD:' ? 'git HEAD' : 'the git index',
      };
    } catch {
      // Try the next ref.
    }
  }

  return {
    recovered: false,
    reason: `the tracked copy of ${path.basename(gtPath)} could not be read from git`,
  };
}

/**
 * COLLECT THE READER-JUDGED RULES, keyed by corpus index.
 *
 * The two shapes record the reader's judgement under different names:
 * creative-prose calls it `proseBlocks`, aleph-bees calls it
 * `candidateBlocks`. They are the same thing -- a map from corpus index
 * to the rules a reader judged broken in that block -- so they are
 * collected together.
 *
 * `findings` is collected too. It is a flat list of reading-pass notes,
 * each carrying the block it came from and the rule IDs it implicated.
 * For creative-prose the rule IDs in `findings` are already mirrored in
 * `proseBlocks`, so this merge changes nothing there; for a pack whose
 * reading pass recorded a rule only in a finding, it is the difference
 * between a miss being counted and a miss being invisible.
 */
function collectLabels(judgement) {
  const j = judgement || {};
  const labels = {};
  const add = (idx, rules) => {
    if (!Array.isArray(rules)) return;
    const key = String(idx);
    if (!labels[key]) labels[key] = [];
    for (const r of rules) {
      if (typeof r !== 'string' || !r) continue;
      if (!labels[key].includes(r)) labels[key].push(r);
    }
  };

  if (j.proseBlocks && typeof j.proseBlocks === 'object' && !Array.isArray(j.proseBlocks)) {
    for (const [k, v] of Object.entries(j.proseBlocks)) add(k, v);
  }
  if (j.candidateBlocks && typeof j.candidateBlocks === 'object' && !Array.isArray(j.candidateBlocks)) {
    for (const [k, v] of Object.entries(j.candidateBlocks)) add(k, v);
  }
  if (Array.isArray(j.findings)) {
    for (const f of j.findings) {
      if (f && typeof f.block === 'number') add(f.block, f.ruleIds);
    }
  }
  return labels;
}

/**
 * The reader-confirmed violations, as a set of pair keys.
 *
 * PRECEDENCE MATTERS. A check adjudication of "false" means a reader
 * looked at the text the check matched and concluded the rule was NOT
 * broken there. That is a stronger statement than the absence of a
 * label, so it WINS: a pair adjudicated false is not a violation, even
 * if a label also names the rule.
 *
 * (MEASURED 2026-11-06: no pair adjudicated false also appears in a
 * reader-label set, in either pack. So the precedence rule is currently
 * inert -- it is here so that a future reading pass cannot silently
 * contradict itself.)
 */
function confirmedViolations(labels, verdicts) {
  const confirmed = new Set();

  for (const [blk, rules] of Object.entries(labels || {})) {
    for (const rule of rules) {
      const v = (verdicts[blk] || {})[rule];
      if (v === 'false') continue;
      confirmed.add(pairKey(blk, rule));
    }
  }
  for (const [blk, vs] of Object.entries(verdicts || {})) {
    for (const [rule, v] of Object.entries(vs || {})) {
      if (v !== 'true') continue;
      confirmed.add(pairKey(blk, rule));
    }
  }
  return confirmed;
}

/**
 * A sentence is the unit that matters: the rule is about prose, so the
 * context that decides is the sentence the match sits in.
 */
function sentenceAround(text, idx) {
  const before = text.slice(0, idx);
  const after = text.slice(idx);
  const sStart = Math.max(
    before.lastIndexOf('. '), before.lastIndexOf('? '), before.lastIndexOf('! '),
    before.lastIndexOf('.\n'), before.lastIndexOf('?\n'), before.lastIndexOf('!\n'),
    -1) + 1;
  const endRel = Math.min(
    ...['. ', '? ', '! ', '.\n', '?\n', '!\n']
      .map((d) => { const i = after.indexOf(d); return i === -1 ? Infinity : i; }));
  const sEnd = Number.isFinite(endRel) ? idx + endRel + 1 : text.length;
  return text.slice(sStart, sEnd).trim();
}

/**
 * Strip a TERMINAL code fence from a block.
 *
 * The A/B runner wraps each model output in a fence, so the recovered
 * block ends with "```" -- the runner's marker, not the model's words.
 *
 * That marker MATTERS for the truncation diagnostic. A generation cut
 * off mid-sentence looks like it ends cleanly if the fence is still
 * attached: "...of the" followed by "```" is not a sentence, but it is
 * not obviously broken either. Stripping the fence shows the cut.
 *
 * Only a fence at the very END is removed. Fences inside the block are
 * the model's own -- a model writing a C answer emits its own ```c --
 * and they are content, not packaging.
 *
 * (MEASURED 2026-11-06: stripping it does not change any check outcome
 * on any Aleph block. 574 of 574 block/check pairs identical. So the
 * checks are evaluated on the RAW text, exactly as the report counted
 * them, and only the truncation diagnostic uses the stripped text.)
 */
function stripTerminalFence(text) {
  const m = String(text).match(/\n```[a-zA-Z0-9_+.-]*\s*$/);
  return m ? text.slice(0, m.index).replace(/\s+$/, '') : text;
}

/**
 * Does the text end on a sentence boundary?
 *
 * The answer to "was this generation cut off?" is not the same question
 * as "did it hit its token cap?" -- a generation can hit the cap and
 * still land on a full stop by luck. A generation that ends mid-token
 * was definitely cut.
 */
function endsCleanly(text) {
  const t = stripTerminalFence(text).trim();
  if (!t) return false;
  return /[.!?)`'"]$/.test(t);
}

/**
 * Build a regex for the evidence quote, tolerating a bad pattern.
 *
 * A `phrase` check holds a LITERAL phrase, not a regex, so it has to
 * be escaped before it is used to find the match in the text.
 */
function safeRegex(check) {
  try {
    if ((check.kind || 'pattern') === 'phrase') {
      const literal = String(check.pattern).replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
      return new RegExp(literal, check.caseSensitive ? '' : 'gi');
    }
    return new RegExp(check.pattern, check.flags ? check.flags.replace('g', '') : 'g');
  } catch {
    return null;
  }
}

/**
 * Evaluate one check set against the corpus.
 *
 * The two sets are evaluated INDEPENDENTLY and reported side by side.
 *
 * The FROZEN BASELINE is the check set that produced the historical
 * report. It is the "before" measurement: it is the reason the pack's
 * checks were corrected, and it must never be re-scored against the
 * corrected rules or the "before" would be lost.
 *
 * The CURRENT LIVE checks are the "after" measurement, and they are the
 * only ones the exit code gates on.
 *
 * Every firing lands in exactly one bucket:
 *
 *   explicit TP      a reader adjudicated the firing "true"
 *   corroborated TP  the reader independently labelled the rule broken
 *                    in that block, but no adjudication was recorded
 *   explicit FP      a reader adjudicated the firing "false"
 *   unresolved       nobody has said either way -- counted apart, NOT
 *                    assumed, because assuming would either flatter or
 *                    libel the check
 */
function evaluateCheckSet(opts) {
  const {
    checks, units, labels, verdicts, confirmed, label,
  } = opts;

  // ONE HIT MATRIX. Every number below is read out of it, so the
  // per-check totals, the per-block totals and the precision figures
  // can never disagree with each other.
  const hits = checks.map((check) => units.map((u) => runCheck(check, u.text) || []));

  // The check that owns each rule id. Rule ids are unique per pack
  // (MEASURED 2026-11-06: aleph-bees has 41 checks and 41 distinct
  // rule ids, live and baseline alike), but the map takes the FIRST
  // one if a pack ever duplicates an id, so a duplicate cannot
  // silently double-count.
  const byRule = new Map();
  for (const c of checks) {
    const rid = c.ruleId || null;
    if (!byRule.has(rid)) byRule.set(rid, c);
  }

  let fired = 0;
  let explicitTP = 0;
  let corroboratedTP = 0;
  let explicitFP = 0;
  let unresolved = 0;
  const perBlock = [];
  const perCheck = [];

  for (let ci = 0; ci < checks.length; ci++) {
    const check = checks[ci];
    const ruleId = check.ruleId || null;
    let cFired = 0;
    let cExplicitTP = 0;
    let cCorroboratedTP = 0;
    let cExplicitFP = 0;
    let cUnresolved = 0;
    let cMissed = 0;
    const fpSentences = [];

    for (let ui = 0; ui < units.length; ui++) {
      const unit = units[ui];
      const blk = String(unit.index);

      if (hits[ci][ui].length) {
        cFired++;
        fired++;
        const v = (verdicts[blk] || {})[ruleId];
        if (v === 'true') {
          cExplicitTP++;
          explicitTP++;
        } else if (v === 'false') {
          cExplicitFP++;
          explicitFP++;
          const re = safeRegex(check);
          if (re) {
            const found = unit.text.match(re);
            if (found) {
              fpSentences.push(sentenceAround(unit.text, unit.text.indexOf(found[0])));
            }
          }
        } else if ((labels[blk] || []).includes(ruleId)) {
          cCorroboratedTP++;
          corroboratedTP++;
        } else {
          cUnresolved++;
          unresolved++;
        }
      } else if (confirmed.has(pairKey(unit.index, ruleId))) {
        // The reader judged this rule broken in this block and the
        // check did not see it. That is a MISSED violation.
        cMissed++;
      }
    }

    const truePositive = cExplicitTP + cCorroboratedTP;
    const adjudicated = truePositive + cExplicitFP;
    const precision = adjudicated > 0 ? truePositive / adjudicated : null;
    const sensitivity = (truePositive + cMissed) > 0
      ? truePositive / (truePositive + cMissed)
      : null;

    perCheck.push({
      ruleId,
      rule: (check.rule || '').slice(0, 90),
      firedOnBlocks: cFired,
      adjudicatedFirings: adjudicated,
      truePositive,
      explicitTruePositive: cExplicitTP,
      corroboratedTruePositive: cCorroboratedTP,
      falsePositive: cExplicitFP,
      unadjudicated: cUnresolved,
      missed: cMissed,
      precision,
      sensitivity,
      falsePositiveSentences: fpSentences.slice(0, 2),
    });
  }

  // Per-block hit counts: how many CHECKS fired on each block.
  //
  // This is the number a reader can check by hand against the report,
  // and it is what the frozen baseline reproduced at report time.
  for (let ui = 0; ui < units.length; ui++) {
    let n = 0;
    for (let ci = 0; ci < checks.length; ci++) {
      if (hits[ci][ui].length) n++;
    }
    perBlock.push({ index: units[ui].index, hits: n });
  }

  // MECHANICAL vs CORPUS SENSITIVITY.
  //
  // The corpus holds reader-confirmed violations. Some of the rules
  // involved have a mechanical check; some do not (a rule with no check
  // can never be caught by a check, no matter how good the check would
  // be).
  //
  //   mechanical  the denominator is only the confirmed violations of
  //               rules that HAVE a check. This is the pack's job.
  //
  //   corpus      the denominator is every confirmed violation. This
  //               includes the manual-only rules, and so it CANNOT
  //               reach 1.0 for a pack that has any. Reporting only
  //               one of them would either flatter the pack (corpus
  //               only) or hide the manual rules (mechanical only).
  //
  // (MEASURED 2026-11-06, aleph-bees: mechanical 19/19, corpus 19/20.
  // The one uncatchable rule is R-aleph-bees-monome-focus-rely-second-focus,
  // which the pack states but cannot check.)
  let mechanicalDenominator = 0;
  let mechanicalTP = 0;
  let corpusDenominator = 0;
  const missedDetail = [];
  for (const key of confirmed) {
    const { block, ruleId } = splitPair(key);
    corpusDenominator++;
    const ci = checks.findIndex((c) => (c.ruleId || null) === ruleId);
    if (ci === -1) continue;
    mechanicalDenominator++;
    const ui = units.findIndex((u) => u.index === block);
    if (ui === -1) continue;
    if (hits[ci][ui].length) {
      mechanicalTP++;
    } else {
      missedDetail.push({ block, ruleId });
    }
  }

  const totalTP = explicitTP + corroboratedTP;
  const adjudicatedTotal = totalTP + explicitFP;
  const pooledPrecision = adjudicatedTotal > 0 ? totalTP / adjudicatedTotal : null;

  const withPrecision = perCheck.filter((r) => r.precision !== null);
  const avgPrecision = withPrecision.length
    ? withPrecision.reduce((s, r) => s + r.precision, 0) / withPrecision.length
    : null;
  const withSensitivity = perCheck.filter((r) => r.sensitivity !== null);
  const avgSensitivity = withSensitivity.length
    ? withSensitivity.reduce((s, r) => s + r.sensitivity, 0) / withSensitivity.length
    : null;

  return {
    label,
    checks: checks.length,
    fired,
    explicitTruePositives: explicitTP,
    corroboratedTruePositives: corroboratedTP,
    truePositives: totalTP,
    falsePositives: explicitFP,
    unresolved,
    adjudicatedFirings: adjudicatedTotal,
    pooledPrecision,
    averagePrecision: avgPrecision,
    averageSensitivity: avgSensitivity,
    mechanicalTP,
    mechanicalDenominator,
    mechanicalSensitivity: mechanicalDenominator > 0 ? mechanicalTP / mechanicalDenominator : null,
    corpusTP: mechanicalTP,
    corpusDenominator,
    corpusSensitivity: corpusDenominator > 0 ? mechanicalTP / corpusDenominator : null,
    misses: mechanicalDenominator - mechanicalTP,
    missedDetail,
    perBlock,
    perCheck,
    results: perCheck,
  };
}

/**
 * The TRUNCATION DIAGNOSTIC.
 *
 * A generation that hits its token cap is cut off mid-sentence, and the
 * tail of that cut is a false violation waiting to happen: a rule about
 * "the answer must end with a complete struct" reads a truncated
 * answer as a broken one.
 *
 * THE CAP COMES FROM THE VALIDATION CONFIG, INDEXED BY THE BLOCK'S
 * PROMPT INDEX. It is `val.prompts[promptIndex - 1].numPredict`.
 *
 * The earlier reading of this -- taking the cap from an array indexed
 * by prompt index without the -1 -- was off by one, and it made every
 * block look as though it had stopped short of its cap. The -1 is not a
 * detail: `promptIndex` is 1-based because it is read off a report
 * heading ("## Prompt 3: ..."), and `prompts` is a 0-based array.
 *
 * (MEASURED 2026-11-06, aleph-bees: 13 of 14 blocks hit their cap and
 * end mid-sentence; block 3 alone stopped short (gen 872 < 900) and ends
 * cleanly. The terminal code fence masks the cut on ALL 14 blocks until
 * it is stripped.)
 */
function computeTruncation(opts) {
  const { blocks, blockMeta, config } = opts;
  if (!Array.isArray(blockMeta) || !blockMeta.length) return null;

  const prompts = Array.isArray(config.prompts) ? config.prompts : [];
  const detail = [];
  let atCap = 0;
  let endsClean = 0;
  let truncated = 0;
  let unknownCap = 0;

  for (const m of blockMeta) {
    const text = blocks[m.index] || '';
    const p = prompts[m.promptIndex - 1];
    const cap = p && typeof p.numPredict === 'number' ? p.numPredict : null;
    const gen = m.tokens && typeof m.tokens.gen === 'number' ? m.tokens.gen : null;
    const hit = cap !== null && gen !== null ? gen >= cap : null;
    const clean = endsCleanly(text);

    if (hit === null) unknownCap++;
    else if (hit) atCap++;
    if (clean) endsClean++;
    if (hit && !clean) truncated++;

    detail.push({
      index: m.index,
      promptIndex: m.promptIndex,
      cap,
      gen,
      atCap: hit,
      endsClean: clean,
      truncated: hit === true && !clean,
    });
  }

  return {
    capSource: 'validation.prompts[promptIndex - 1].numPredict',
    blocks: blockMeta.length,
    atCap,
    endsClean,
    endsMidSentence: blockMeta.length - endsClean,
    truncated,
    unknownCap,
    detail,
  };
}

/**
 * Normalize the ground truth into the one corpus model both shapes
 * feed.
 *
 * THE JOIN IS BY CORPUS INDEX, NEVER BY POSITION IN A FILTERED LIST.
 *
 * The first version of this harness keyed every judgement by the
 * block's position among the PROSE blocks (0-22) while the judgement
 * file was recorded against the CORPUS index (1-35, with gaps for the
 * prompts). Every verdict landed against the wrong block: 11 of 13
 * firings came back unadjudicated, and the two that did match were
 * false coincidences.
 *
 * So every judgement key is validated against the corpus before it is
 * used. A key that names no block, or names a block that is not
 * evaluable in this shape, is REPORTED as an invalid join and NOT
 * applied. Applying it would be worse than dropping it, because it
 * would attach a verdict to a block that never produced it.
 */
function normalizeCorpus(groundTruth, shape) {
  const blocks = Array.isArray(groundTruth.blocks) ? groundTruth.blocks : [];
  const judgement = groundTruth.judgement || null;
  const labels = collectLabels(judgement);
  const verdicts = (judgement && judgement.checkAdjudication && judgement.checkAdjudication.verdicts) || {};

  let units;
  if (shape === 'prose-filter') {
    units = blocks
      .map((text, index) => ({ text, index }))
      .filter((b) => b.text.length >= PROSE_MIN_CHARS);
  } else {
    units = blocks.map((text, index) => ({ text, index }));
  }
  const evaluable = new Set(units.map((u) => u.index));

  const invalidJoins = [];

  // A key that does not join is REPORTED and NOT APPLIED.
  //
  // Applying it would be worse than dropping it: it would attach a
  // verdict to a block that never produced it, which is how the first
  // version of this harness put 11 of 13 verdicts against the wrong
  // block. So the valid keys are collected first, and only those build
  // the labels and verdicts that are used.
  const validLabelKeys = [];
  const validVerdictKeys = [];
  const checkKey = (kind, key, sink) => {
    const idx = Number(key);
    if (!Number.isInteger(idx) || idx < 0 || idx >= blocks.length) {
      invalidJoins.push({ kind, key, reason: 'not a corpus index' });
      return;
    }
    if (!evaluable.has(idx)) {
      invalidJoins.push({ kind, key, reason: 'block is not evaluable in this corpus shape' });
      return;
    }
    sink.push(key);
  };
  for (const key of Object.keys(labels)) checkKey('label', key, validLabelKeys);
  for (const key of Object.keys(verdicts)) checkKey('verdict', key, validVerdictKeys);

  const appliedLabels = {};
  for (const key of validLabelKeys) appliedLabels[key] = labels[key];
  const appliedVerdicts = {};
  for (const key of validVerdictKeys) appliedVerdicts[key] = verdicts[key];

  // A reader-confirmed violation of a rule with no check can never be
  // caught by a check. Those pairs are counted in the CORPUS
  // denominator and are reported, but they are not misses.
  const confirmed = confirmedViolations(appliedLabels, appliedVerdicts);

  const readableBlocks = judgement && typeof judgement.readableBlocks === 'number'
    ? judgement.readableBlocks
    : null;

  return {
    shape,
    blocks,
    units,
    evaluable,
    labels: appliedLabels,
    verdicts: appliedVerdicts,
    confirmed,
    invalidJoins,
    readableBlocks,
    readableBlocksMatches: readableBlocks === null ? null : readableBlocks === units.length,
  };
}

function loadJson(file) {
  return JSON.parse(fs.readFileSync(file, 'utf8'));
}

function readJsonIfExists(file) {
  if (!file || !fs.existsSync(file)) return null;
  try {
    return loadJson(file);
  } catch {
    return null;
  }
}

/**
 * The report candidates for a pack, best first.
 *
 * `reports/snapshots/` is searched before `reports/`: a snapshot is a
 * FROZEN copy of a completed run, while a report in `reports/` may be
 * a later, partial, or corrected run.
 */
function discoverReports(packId) {
  const dirs = [path.join(ROOT, 'reports', 'snapshots'), path.join(ROOT, 'reports')];
  const out = [];
  for (const d of dirs) {
    if (!fs.existsSync(d)) continue;
    for (const f of fs.readdirSync(d)) {
      if (!f.endsWith('.md')) continue;
      if (!f.includes(packId)) continue;
      out.push(path.join(d, f));
    }
  }
  return out;
}

/**
 * Pick the report that REBUILDS THE CORPUS FAITHFULLY.
 *
 * A pack can have several reports, and only one of them may hold the
 * run the ground truth was built from. The builder's cross-check is the
 * arbiter: it re-runs the frozen baseline checks over the extracted
 * blocks and compares with the counts the report itself recorded. A
 * report that does not reproduce its own counts is not the source.
 *
 * (MEASURED 2026-11-06, aleph-bees:
 * reports/snapshots/aleph-bees-ab-run1-complete.md reproduces 14/14
 * blocks; reports/aleph-bees-ab-validation-2026-11-06.md holds 2 of the
 * 7 prompts and disagrees on 3 blocks.)
 */
function pickReport(packId, baselinePath, explicitReport) {
  const candidates = explicitReport ? [explicitReport] : discoverReports(packId);
  const tried = [];
  for (const c of candidates) {
    if (!fs.existsSync(c)) {
      tried.push({ report: c, ok: false, error: 'report not found' });
      continue;
    }
    try {
      execFileSync('node', [
        GENERIC_BUILDER, '--pack', packId, '--report', c, '--baseline', baselinePath, '--check',
      ], { encoding: 'utf8', stdio: 'pipe' });
      tried.push({ report: c, ok: true });
      return { report: c, tried };
    } catch (e) {
      const msg = ((e.stdout || '') + (e.stderr || '')).trim().split('\n');
      tried.push({ report: c, ok: false, error: msg.filter(Boolean).slice(-2).join(' ').trim() });
    }
  }
  return { report: null, tried };
}

/**
 * Rebuild the ground truth using the builder that matches the shape.
 *
 * The LEGACY builder (scripts/build_ground_truth.js) reconstructs the
 * creative-prose corpus: a flat list in which prompts and prose are
 * interleaved and the prose is recovered from fenced regions. It is
 * hardcoded to that corpus and cannot build the prompt-arm shape.
 *
 * The GENERIC builder (scripts/build_pack_ground_truth.js) reconstructs
 * the prompt-arm corpus: one block per prompt-arm pair, recovered from
 * the report's details regions, cross-checked against the frozen
 * baseline checks.
 *
 * THE /tmp COPY IS REFRESHED ONLY ON AN EXPLICIT REBUILD.
 *
 * The legacy builder also writes /tmp/corpus.json, which TWENTY
 * scripts read. The original harness refreshed it on an explicit
 * --rebuild and skipped it on an implicit one (the ground truth
 * missing), so that merely running the harness never changed a file
 * twenty other scripts depend on. A rewrite that always passed
 * --no-tmp would have quietly removed that repair path: after a
 * reboot cleared /tmp, `harness --rebuild` would rebuild the tracked
 * ground truth and leave the twenty scripts reading a stale or absent
 * /tmp copy.
 */
/**
 * REBUILD THE CORPUS, STAGED, VALIDATED, AND ONLY THEN PROMOTED.
 *
 * THE OLD VERSION LET THE BUILDER WRITE THE TRACKED CORPUS DIRECTLY.
 *
 * That is destructive when the rebuild is wrong, and the rebuild WAS
 * wrong: the generic builder produced a prompt-arm corpus for a
 * prose-filter pack, with no judgement and none of the pack's prompts.
 * Writing that over the tracked file replaced 36 judged blocks with 12
 * unjudged ones, and the harness then reported on the wrong corpus as
 * if it were the right one.
 *
 * So the rebuild now happens in three steps:
 *
 *   1. STAGE. The builder writes to a temporary path. The tracked
 *      corpus is not touched.
 *   2. VALIDATE. The candidate must have the right SHAPE, must carry
 *      the JUDGEMENT, and must cover the pack's PROMPTS. A candidate
 *      that fails any of these is DISCARDED.
 *   3. PROMOTE. Only a validated candidate replaces the tracked
 *      corpus.
 *
 * On every failure path the tracked corpus is left exactly as it was.
 *
 * The legacy builder is given --ref (the tracked corpus) so it can
 * rebuild the blocks FROM the tracked corpus and CARRY its judgement,
 * and --no-tmp so the refresh of the shared /tmp copy is the harness's
 * job, done only after a successful promotion.
 */
function stageRebuild(opts) {
  const { shape, packId, baselinePath, report, gtPath, validation, original } = opts;
  const stageDir = fs.mkdtempSync(path.join(os.tmpdir(), 'gth-stage-'));
  const stagedPath = path.join(stageDir, 'ground-truth.json');

  let builderName = null;
  let picked = null;

  try {
    if (shape === 'prose-filter') {
      builderName = 'legacy (build_ground_truth.js)';
      execFileSync('node', [
        LEGACY_BUILDER,
        '--out', stagedPath,
        '--ref', gtPath,
        '--no-tmp',
      ], { encoding: 'utf8', stdio: 'pipe' });
    } else {
      picked = pickReport(packId, baselinePath, report);
      if (!picked.report) {
        const detail = picked.tried.map((t) => `      ${t.report}: ${t.error}`).join('\n');
        throw new Error(`no report rebuilds the ${packId} corpus faithfully:\n${detail}`);
      }
      builderName = 'generic (build_pack_ground_truth.js)';
      execFileSync('node', [
        GENERIC_BUILDER,
        '--pack', packId,
        '--report', picked.report,
        '--baseline', baselinePath,
        '--out', stagedPath,
      ], { encoding: 'utf8', stdio: 'pipe' });
    }
  } catch (e) {
    const detail = ((e.stdout || '') + (e.stderr || '')).trim().split('\n').slice(-6).join('\n');
    fs.rmSync(stageDir, { recursive: true, force: true });
    throw new Error(`the rebuild failed:\n${detail || e.message}`);
  }

  const candidate = readJsonIfExists(stagedPath);
  const result = validateCorpusCandidate(candidate, {
    shape,
    validation,
    original,
    mode: 'rebuild',
  });

  if (!result.ok) {
    // THE TRACKED CORPUS IS NOT TOUCHED. The candidate is discarded.
    fs.rmSync(stageDir, { recursive: true, force: true });
    return {
      ok: false,
      builder: builderName,
      report: picked ? picked.report : null,
      validation: result,
      stagedPath: null,
    };
  }

  // PROMOTE. The staged bytes replace the tracked corpus.
  fs.copyFileSync(stagedPath, gtPath);
  fs.rmSync(stageDir, { recursive: true, force: true });

  return {
    ok: true,
    builder: builderName,
    report: picked ? picked.report : null,
    tried: picked ? picked.tried : null,
    validation: result,
    candidate,
  };
}

/**
 * REFRESH THE SHARED /tmp COPY.
 *
 * SIXTEEN scripts read /tmp/corpus.json, and it is an ARRAY OF BLOCK
 * STRINGS -- not the corpus object. The format is part of the
 * contract, so the harness writes the same thing the legacy builder
 * wrote.
 *
 * The refresh happens ONLY after a rebuild has been PROMOTED. An
 * implicit run -- a plain measurement, with no --rebuild -- never
 * writes it, because twenty other scripts depend on that path and a
 * measurement is not a reason to change a file they read.
 *
 * ONLY THE PROSE CORPUS OWNS THAT PATH.
 *
 * The shared copy is the creative-prose corpus, because the legacy
 * builder -- the prose builder -- is what writes it. The generic
 * builder never wrote it. So a prompt-arm rebuild must NOT refresh
 * it: doing so would replace the prose blocks that sixteen scripts
 * read with a code pack's blocks, and every one of them would silently
 * measure the wrong corpus.
 *
 * The rule is stated in terms of the SHAPE, not the pack's name: the
 * prose-filter shape is the one whose corpus the shared path holds.
 */
function refreshTmpCopy(tmpPath, corpus, shape) {
  if (!tmpPath) return { refreshed: false, reason: 'the refresh was disabled' };
  if (shape !== 'prose-filter') {
    return {
      refreshed: false,
      reason: 'the shared copy holds the prose corpus; this corpus is not it',
    };
  }
  const blocks = corpus && Array.isArray(corpus.blocks) ? corpus.blocks : null;
  if (!blocks || !blocks.length) return { refreshed: false, reason: 'the corpus holds no blocks' };
  fs.mkdirSync(path.dirname(tmpPath), { recursive: true });
  fs.writeFileSync(tmpPath, JSON.stringify(blocks));
  return { refreshed: true, path: tmpPath, blocks: blocks.length };
}

/**
 * IS THIS MEASUREMENT MEANINGFUL?
 *
 * Precision and sensitivity are defined against an INDEPENDENT
 * JUDGEMENT. Without one there is nothing to compare the check's
 * firing against, and every number the harness prints is a restatement
 * of the check's own output -- a firing rate dressed up as a
 * measurement.
 *
 * Three conditions make the measurement vacuous:
 *
 *   1. NO USABLE JUDGEMENT. The corpus carries no labels, no verdicts
 *      and no findings. There is no reader's reading to measure
 *      against.
 *
 *   2. A ZERO CORPUS DENOMINATOR. There is no confirmed violation,
 *      so the corpus sensitivity is undefined. The harness would
 *      print "n/a" for the pack's most important number.
 *
 *   3. A NULL POOLED PRECISION. No firing was adjudicated, so the
 *      precision is undefined.
 *
 * (MEASURED 2026-11-06: the 12-block generic corpus the harness used
 * to build when the tracked creative-prose corpus was missing had NO
 * judgement and NO confirmed violations. The harness reported
 * "pooled precision: n/a" and PASSED it, because the old gate treated
 * a null precision as "no bad precision". A measurement that cannot
 * fail is not a measurement.)
 *
 * This gate applies to the HUMAN-READABLE mode. JSON mode always
 * exits 0 -- the JSON IS the result, and a consumer reads the numbers
 * from it -- but the JSON carries this verdict, so a consumer can
 * gate on it itself.
 */
function assessNonVacuity(opts) {
  const { section, groundTruth } = opts;
  const content = judgementContent(groundTruth);
  const problems = [];

  if (content.total === 0) {
    problems.push('the corpus carries no independent judgement (no labels, verdicts or findings)');
  }
  if (section.corpusDenominator === 0) {
    problems.push('the corpus denominator is 0, so corpus sensitivity is undefined');
  }
  if (section.pooledPrecision === null) {
    problems.push('pooled precision is null, so no firing was adjudicated');
  }

  return {
    vacuous: problems.length > 0,
    problems,
    judgementContent: content,
    corpusDenominator: section.corpusDenominator,
    pooledPrecision: section.pooledPrecision,
  };
}

function main() {
  const args = parseArgs(process.argv);

  // --- RESOLVE THE PACK, ONE WAY ---
  const resolved = resolvePackArg(args.pack);
  if (!resolved.exists) {
    console.error(`  HARNESS ERROR: pack not found: ${args.pack} (looked in ${resolved.dir})`);
    process.exit(1);
  }
  const packDir = resolved.dir;
  const packId = packIdOf(packDir) || path.basename(packDir);

  const gtPath = path.join(packDir, 'ground-truth.json');
  const validationPath = path.join(packDir, 'validation.json');
  const baselinePath = args.baseline || path.join(packDir, 'validation-baseline.json');

  if (!fs.existsSync(validationPath)) {
    console.error(`  HARNESS ERROR: no validation.json in ${packDir}`);
    process.exit(1);
  }
  const liveConfig = loadJson(validationPath);
  const baselineConfig = readJsonIfExists(baselinePath);

  // --- LOAD THE CORPUS ---
  let groundTruth = readJsonIfExists(gtPath);
  let builder = { builder: 'tracked ground truth' };
  if (!groundTruth) {
    // THE CORPUS IS MISSING. RECOVER IT; DO NOT REBUILD IT.
    //
    // The old behavior was to hand the missing corpus to the GENERIC
    // builder, which builds a prompt-arm corpus, and then write the
    // result over the tracked file. With the tracked creative-prose
    // corpus deleted, that replaced a 36-block judgement-bearing
    // corpus with a 12-block corpus that held neither the judgement
    // nor any of the pack's prompts -- and the harness then reported
    // on the wrong corpus as if it were the right one.
    //
    // The shape was UNKNOWN here (the corpus that would have carried
    // it was gone), and the generic builder cannot know what shape it
    // should build. So the unknown shape must never reach it.
    //
    // The tracked corpus IS IN GIT. That is what git is for. So it is
    // recovered from the index or HEAD, restored byte-for-byte, and
    // measured as the corpus it always was.
    const recovered = recoverFromGit(gtPath);
    if (!recovered.recovered) {
      console.error('  HARNESS ERROR: the ground truth is missing and could not be recovered.');
      console.error(`    ${recovered.reason}`);
      console.error('    The corpus is NOT rebuilt here: with no tracked corpus there is');
      console.error('    no evidence for which corpus shape this pack uses, and a wrong');
      console.error('    shape would silently mis-measure the pack.');
      console.error('    Build it explicitly with scripts/build_pack_ground_truth.js');
      console.error('    (or scripts/build_ground_truth.js for the prose corpus), then');
      console.error('    re-run the harness.');
      process.exit(1);
    }
    // RECOVERED, NOT REBUILT. The recovered bytes are the tracked
    // bytes, so this returns the working tree to its tracked state
    // rather than inventing a new corpus.
    //
    // But the recovered copy is CHECKED before it is trusted: it must
    // have a readable shape and it must cover the pack's prompts. A
    // recovery that restored the wrong file would otherwise be
    // measured as if it were this pack's corpus.
    const recoveryCheck = validateCorpusCandidate(recovered.parsed, {
      shape: 'unknown',
      validation: liveConfig,
      original: null,
      mode: 'recovery',
    });
    if (!recoveryCheck.ok) {
      console.error('  HARNESS ERROR: the tracked corpus was recovered but did not validate.');
      for (const r of recoveryCheck.reasons) {
        console.error(`    - ${r}`);
      }
      console.error('  The recovered copy was NOT written to the working tree.');
      process.exit(1);
    }

    fs.writeFileSync(gtPath, recovered.content);
    groundTruth = recovered.parsed;
    builder = { builder: `recovered from ${recovered.source}`, recovered: true };
    console.error(`  NOTE: the ground truth was missing and was RECOVERED from ${recovered.source}.`);
    console.error('  It was not rebuilt: a rebuild without the tracked corpus cannot');
    console.error('  know which corpus shape this pack uses.');
    if (recoveryCheck.coverage && recoveryCheck.coverage.total) {
      console.error(`  recovered coverage: ${recoveryCheck.coverage.covered}/${recoveryCheck.coverage.total} validation prompt(s)`);
    }
  }

  const shape = detectShape(groundTruth);
  if (shape === 'unknown') {
    console.error(`  HARNESS ERROR: could not determine the corpus shape of ${gtPath}.`);
    console.error("  The shape is read from the ground truth's own structure:");
    console.error('    prompt-arm    -> a blockMeta array naming a prompt index and an arm');
    console.error('    prose-filter  -> a judgement with a proseBlocks map');
    process.exit(1);
  }

  if (args.rebuild) {
    // STAGE, VALIDATE, THEN PROMOTE.
    const original = groundTruth;
    let staged = null;
    try {
      staged = stageRebuild({
        shape,
        packId,
        baselinePath,
        report: args.report,
        gtPath,
        validation: liveConfig,
        original,
      });
    } catch (e) {
      console.error(`  HARNESS ERROR: ${e.message}`);
      console.error('  The tracked corpus was NOT modified.');
      process.exit(1);
    }

    if (!staged.ok) {
      console.error('  HARNESS ERROR: the rebuild was REJECTED, and the tracked corpus was NOT modified.');
      console.error(`  builder: ${staged.builder}`);
      for (const r of staged.validation.reasons) {
        console.error(`    - ${r}`);
      }
      console.error('  A rebuild that does not reproduce the tracked corpus must not replace it.');
      process.exit(1);
    }

    groundTruth = readJsonIfExists(gtPath);
    builder = {
      builder: staged.builder,
      report: staged.report || null,
      promoted: true,
      validation: staged.validation,
    };
  }

  const corpus = normalizeCorpus(groundTruth, shape);
  const checks = liveConfig.checks || [];
  const baselineChecks = baselineConfig ? (baselineConfig.checks || []) : null;

  const liveSection = evaluateCheckSet({
    checks,
    blocks: corpus.blocks,
    units: corpus.units,
    labels: corpus.labels,
    verdicts: corpus.verdicts,
    confirmed: corpus.confirmed,
    label: 'live',
  });
  const baselineSection = baselineChecks && baselineChecks.length
    ? evaluateCheckSet({
      checks: baselineChecks,
      blocks: corpus.blocks,
      units: corpus.units,
      labels: corpus.labels,
      verdicts: corpus.verdicts,
      confirmed: corpus.confirmed,
      label: 'baseline',
    })
    : null;

  const truncation = {
    live: computeTruncation({
      blocks: corpus.blocks,
      blockMeta: groundTruth.blockMeta,
      config: liveConfig,
    }),
    baseline: baselineConfig
      ? computeTruncation({
        blocks: corpus.blocks,
        blockMeta: groundTruth.blockMeta,
        config: baselineConfig,
      })
      : null,
  };

  // The top level reports the LIVE measurement, because that is the
  // pack's current state. The baseline is reported alongside, under its
  // own heading, and never folded into the live figures.
  // THE NON-VACUITY VERDICT.
  //
  // Computed BEFORE the summary, because the summary carries it and
  // the human-readable verdict gates on it.
  const nonVacuity = assessNonVacuity({ section: liveSection, groundTruth });

  const summary = {
    pack: liveConfig.packId || packId,
    packId,
    corpusShape: shape,
    corpusBlocks: corpus.blocks.length,
    proseBlocks: corpus.units.length,
    evaluableBlocks: corpus.units.length,
    checks: checks.length,
    checksThatFired: liveSection.perCheck.filter((r) => r.firedOnBlocks > 0).length,
    averagePrecision: liveSection.averagePrecision,
    pooledPrecision: liveSection.pooledPrecision,
    averageSensitivity: liveSection.averageSensitivity,
    totalTruePositives: liveSection.truePositives,
    totalMissedViolations: liveSection.misses,
    totalFalsePositives: liveSection.falsePositives,
    totalUnadjudicated: liveSection.unresolved,
    results: liveSection.results,
    live: liveSection,
    baseline: baselineSection,
    truncation,
    nonVacuity,
    corpus: {
      builder: builder.builder,
      report: builder.report || groundTruth.sourceReport || null,
      sourceReport: groundTruth.sourceReport || null,
      readableBlocks: corpus.readableBlocks,
      readableBlocksMatches: corpus.readableBlocksMatches,
      labelKeys: Object.keys(corpus.labels).length,
      verdictKeys: Object.keys(corpus.verdicts).length,
      invalidJoins: corpus.invalidJoins,
      confirmedViolations: corpus.confirmed.size,
    },
  };

  // THE SHARED /tmp COPY.
  //
  // Refreshed ONLY after a rebuild has been PROMOTED. A plain
  // measurement never writes it: twenty other scripts read that path,
  // and a measurement is not a reason to change a file they read.
  if (args.rebuild && builder.promoted) {
    const refresh = refreshTmpCopy(args.tmp, groundTruth, shape);
    summary.corpus.tmpRefresh = refresh;
    if (refresh.refreshed) {
      console.error(`  refreshed ${refresh.path} (${refresh.blocks} blocks) — the path the existing scripts read`);
    } else if (refresh.reason) {
      console.error(`  did not refresh the shared copy: ${refresh.reason}`);
    }
  }

  if (args.json) {
    // JSON MODE EXITS 0.
    //
    // The JSON IS the result; a consumer reads the numbers from it. The
    // non-zero exit is for the human-readable mode, where it is a
    // signal a script can act on. Making --json exit 1 as well would
    // mean every consumer has to catch the exception just to read the
    // output.
    console.log(JSON.stringify(summary, null, 2));
    return;
  }
  printSummary(summary);

  // THE EXIT CODE IS THE POINT.
  //
  // A false positive and a missed violation are different failures and
  // get different tolerances: a check that fires wrongly is more
  // damaging than one that misses, because it makes the reader stop
  // trusting the pack.
  //
  // TWO THRESHOLDS, because two things can be wrong:
  //
  //   perCheckPrecision  EVERY check that fires must be right most of
  //                      the time. One bad check is one bad rule the
  //                      pack enforces on every draft.
  //
  //   pooledPrecision    ALL firings pooled must clear the floor. This
  //                      is the runtime cost: every false positive
  //                      makes the model rewrite good prose.
  //
  // THE EXIT CODE GATES ON THE LIVE CHECKS ONLY. The frozen baseline is
  // history: it is the measurement that justified the pack's
  // corrections, and gating on it would mean a corrected pack could
  // never pass.
  const PRECISION_FLOOR = 0.9;
  const POOLED_PRECISION_FLOOR = 0.9;
  const MAX_MISSED = 0;
  const badPrecision = liveSection.perCheck.filter((r) => r.precision !== null && r.precision < PRECISION_FLOOR);
  const missedChecks = liveSection.perCheck.filter((r) => r.missed > MAX_MISSED);
  const pooledOk = liveSection.pooledPrecision === null || liveSection.pooledPrecision >= POOLED_PRECISION_FLOOR;

  console.log('');
  console.log('=== VERDICT (live checks) ===');
  console.log(`  per-check precision floor: ${PRECISION_FLOOR}`);
  console.log(`  pooled precision floor:    ${POOLED_PRECISION_FLOOR}`);
  console.log(`  max missed violations per check: ${MAX_MISSED}`);
  if (liveSection.unresolved) {
    console.log(`  NOTE: ${liveSection.unresolved} firing(s) have no recorded verdict. They are`);
    console.log('  excluded from the precision figure rather than assumed either way.');
  }
  if (corpus.invalidJoins.length) {
    console.log(`  NOTE: ${corpus.invalidJoins.length} judgement key(s) do not join to an evaluable`);
    console.log('  block and were NOT applied:');
    for (const j of corpus.invalidJoins.slice(0, 8)) {
      console.log(`    ${j.kind} "${j.key}" -- ${j.reason}`);
    }
  }

  // THE MEASUREMENT MUST MEAN SOMETHING.
  //
  // A corpus with no independent judgement produces numbers that
  // cannot fail: pooled precision "n/a", corpus sensitivity "n/a",
  // no false positives, no misses. The old gate treated all of that
  // as success and printed PASS.
  //
  // It is not success. It is the absence of a measurement. So the
  // vacuous case is a FAILURE, and it says why.
  if (nonVacuity.vacuous) {
    console.log('');
    console.log('  FAIL (vacuous measurement): this corpus cannot support a measurement.');
    for (const p of nonVacuity.problems) {
      console.log(`    - ${p}`);
    }
    console.log('  A corpus needs an independent reading pass before its numbers mean anything.');
  }

  const vacuousOk = !nonVacuity.vacuous;

  if (badPrecision.length === 0 && missedChecks.length === 0 && pooledOk && vacuousOk) {
    console.log('  PASS: every adjudicated firing is right, and nothing was missed.');
  } else {
    for (const r of badPrecision) {
      console.log(`  FAIL (precision): ${r.ruleId || '(no rule id)'} at ${r.precision.toFixed(2)}`);
      for (const s of r.falsePositiveSentences) {
        console.log(`      fires on: "${s.slice(0, 110)}"`);
      }
    }
    for (const r of missedChecks) {
      console.log(`  FAIL (missed): ${r.ruleId || '(no rule id)'} missed ${r.missed} real violation(s)`);
    }
    if (!pooledOk) {
      console.log(`  FAIL (pooled precision): ${(liveSection.pooledPrecision * 100).toFixed(0)}% < ${(POOLED_PRECISION_FLOOR * 100).toFixed(0)}%`);
    }
  }

  if (badPrecision.length || missedChecks.length || !pooledOk || !vacuousOk) process.exit(1);
}

function printSummary(s) {
  console.log('=== GROUND-TRUTH HARNESS ===');
  console.log(`  pack:         ${s.pack}`);
  console.log(`  corpus:       ${s.corpusBlocks} blocks (${s.evaluableBlocks} evaluable, ${s.corpusShape})`);
  console.log(`  ground truth: ${s.corpus.builder}`);
  console.log(`  checks:       ${s.checks} live${s.baseline ? ` + ${s.baseline.checks} frozen baseline` : ' (no frozen baseline)'}`);
  console.log('');

  printSection('LIVE (current validation.json)', s.live);
  if (s.baseline) printSection('BASELINE (frozen validation-baseline.json)', s.baseline);
  else console.log('=== BASELINE ===\n  (none: this pack has no frozen baseline, so there is no "before" to compare)');

  printTruncation(s.truncation);
  printCorpus(s.corpus);
}

function printSection(title, sec) {
  console.log(`=== ${title} ===`);
  console.log('=== PRECISION (fires only when the rule really broke) ===');
  const withP = sec.perCheck.filter((r) => r.precision !== null);
  if (withP.length === 0) console.log('  (no check fired on any block)');
  for (const r of withP) {
    const mark = r.precision >= 0.9 ? '  ' : '!!';
    console.log(`  ${mark} ${String(r.firedOnBlocks).padStart(2)} fired  ${(r.precision * 100).toFixed(0).padStart(3)}% right  ${r.ruleId || '(no rule id)'}`);
    for (const sent of r.falsePositiveSentences) {
      console.log(`        fires on: "${sent.slice(0, 100)}"`);
    }
  }
  console.log('');
  console.log('=== SENSITIVITY (catches what really broke) ===');
  const withS = sec.perCheck.filter((r) => r.sensitivity !== null);
  if (withS.length === 0) console.log('  (no judged violation was missed)');
  for (const r of withS) {
    const mark = r.missed === 0 ? '  ' : '!!';
    console.log(`  ${mark} ${String(r.missed).padStart(2)} missed  ${(r.sensitivity * 100).toFixed(0).padStart(3)}% caught  ${r.ruleId || '(no rule id)'}`);
  }
  console.log('');
  console.log('=== TOTALS ===');
  console.log(`  checks:                ${sec.checks}`);
  console.log(`  checks that fired:     ${sec.perCheck.filter((r) => r.firedOnBlocks > 0).length}`);
  console.log(`  firings:               ${sec.fired}`);
  console.log(`  average precision:     ${pct(sec.averagePrecision)}   (mean across checks)`);
  console.log(`  pooled precision:      ${pct(sec.pooledPrecision)}   (all firings pooled -- the runtime cost)`);
  console.log(`  average sensitivity:   ${pct(sec.averageSensitivity)}`);
  console.log(`  mechanical sensitivity: ${pct(sec.mechanicalSensitivity)}   (${sec.mechanicalTP}/${sec.mechanicalDenominator} confirmed violations of rules that HAVE a check)`);
  console.log(`  corpus sensitivity:     ${pct(sec.corpusSensitivity)}   (${sec.corpusTP}/${sec.corpusDenominator} ALL confirmed violations, including rules no check can catch)`);
  console.log(`  true positives:        ${sec.truePositives}  (${sec.explicitTruePositives} adjudicated + ${sec.corroboratedTruePositives} corroborated)`);
  console.log(`  missed violations:     ${sec.misses}`);
  console.log(`  false positives:       ${sec.falsePositives}`);
  console.log(`  unresolved:            ${sec.unresolved}`);
  console.log('');
  console.log('=== PER-BLOCK (checks that fired on each block) ===');
  console.log('  ' + sec.perBlock.map((b) => b.hits).join(','));
  if (sec.missedDetail.length) {
    console.log('  missed:');
    for (const m of sec.missedDetail.slice(0, 12)) {
      console.log(`    block ${m.block} -- ${m.ruleId}`);
    }
  }
  console.log('');
}

function printTruncation(t) {
  if (!t || !t.live) return;
  console.log('=== TRUNCATION (generations cut off at the token cap) ===');
  for (const [name, sec] of [['live', t.live], ['baseline', t.baseline]]) {
    if (!sec) continue;
    console.log(`  ${name}: ${sec.atCap}/${sec.blocks} block(s) hit their cap; ` +
      `${sec.endsMidSentence} end mid-sentence; ${sec.truncated} truncated`);
    console.log(`    cap source: ${sec.capSource}`);
  }
  console.log('');
}

function printCorpus(c) {
  console.log('=== CORPUS ===');
  console.log(`  builder:              ${c.builder}`);
  if (c.report) console.log(`  report:               ${c.report}`);
  console.log(`  label keys:           ${c.labelKeys}   verdict keys: ${c.verdictKeys}`);
  console.log(`  confirmed violations: ${c.confirmedViolations}`);
  if (c.readableBlocks !== null) {
    console.log(`  readableBlocks:       ${c.readableBlocks} (recorded) vs ${c.readableBlocksMatches === null ? 'n/a' : (c.readableBlocksMatches ? 'matches' : 'DOES NOT MATCH')} the evaluable count`);
  }
  if (c.invalidJoins.length) {
    console.log(`  INVALID JOINS: ${c.invalidJoins.length} (not applied)`);
    for (const j of c.invalidJoins.slice(0, 8)) {
      console.log(`    ${j.kind} "${j.key}" -- ${j.reason}`);
    }
  }
  console.log('');
}

function pct(v) {
  return v === null || v === undefined ? 'n/a' : (v * 100).toFixed(0) + '%';
}

if (require.main === module) main();

module.exports = {
  detectShape,
  collectLabels,
  confirmedViolations,
  normalizeCorpus,
  evaluateCheckSet,
  computeTruncation,
  endsCleanly,
  stripTerminalFence,
  parseArgs,
  pairKey,
  splitPair,
  // The S1c additions. They are exported so the regression suite can
  // exercise the DECISION points directly -- recovery, candidate
  // validation, the non-vacuity gate, and the refresh contract -- as
  // well as through the command line.
  judgementRecord,
  judgementContent,
  promptCoverage,
  validateCorpusCandidate,
  recoverFromGit,
  stageRebuild,
  refreshTmpCopy,
  assessNonVacuity,
  PROSE_MIN_CHARS,
};
