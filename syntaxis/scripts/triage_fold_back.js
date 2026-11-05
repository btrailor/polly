// Triage the fold-back queue: which corrections are ready to become rules?
//
// WHY THIS STEP EXISTS
//
// The correction loop now has an input path -- the prose and norns
// wires deliver corrections to the specialist's lexicon-inbox. But the
// other half, turning a correction into a rule in a pack, is still a
// person reading and judging. This script does the part that can be
// decided mechanically, so the human's attention goes to the part that
// cannot.
//
// WHAT IS DECIDED HERE, AND WHAT IS NOT
//
// DECIDED HERE (deterministic, and auditable):
//   - which inbox entries are eligible to be folded at all
//   - which pack and which pack ENTRY each one belongs to
//   - how strongly it is evidenced (recurrence, confidence, evidence)
//   - whether the pack ALREADY states the rule, which is the single
//     most useful thing to know: a correction that restates an
//     existing rule is a DETECTION gap, not a NEW rule
//   - whether the correction would conflict with what the pack says
//     elsewhere -- the pack has taught its own rule before, through its
//     examples, and a correction that adds a rule the examples
//     contradict would make the pack worse
//
// NOT DECIDED HERE (a human, or a model with the pack in front of it):
//   - whether the rule should be WORDED this way
//   - whether the failure is worth a rule at all
//   - whether the pack's existing guidance should be changed instead
//
// The output is a TRIAGE, not a change. Nothing is edited here.
//
// Usage:
//   node scripts/triage_fold_back.js --pack <pack-dir> --inbox <path>
//     [--out <path>] [--dry-run] [--min-recurrence N]
//
// Exit codes: 0 = triage produced (even if it recommends nothing),
// 1 = error.

const fs = require('fs');
const path = require('path');

const DEFAULT_PACK = '/Users/brettgershon/.openclaw/workspace/projects/syntaxis/packs/creative-prose';

function parseArgs(argv) {
  const out = { dryRun: false, pack: DEFAULT_PACK };
  for (let i = 2; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--pack') out.pack = argv[++i];
    else if (a === '--inbox') out.inbox = argv[++i];
    else if (a === '--out') out.out = argv[++i];
    else if (a === '--min-recurrence') out.minRecurrence = Number(argv[++i]);
    else if (a === '--dry-run') out.dryRun = true;
  }
  return out;
}

/**
 * Parse the inbox entries.
 *
 * The format is documented in the inbox header:
 *   date | skill | detection | suggested DO NOT / correction |
 *   confidence | recurrence | source | status
 */
function parseInbox(text) {
  const out = [];
  for (const line of text.split('\n')) {
    if (!line.trim().startsWith('-')) continue;

    // The status is always last.
    const statusM = /\bstatus:\s*(\[[^\]]*\]|OPEN)\b/i.exec(line);
    if (!statusM) continue;
    const confM = /\bconfidence:\s*(low|medium|high)\b/i.exec(line);
    const recM = /\brecurrence:\s*(\d+)/i.exec(line);
    if (!confM || !recM) continue;

    // The date is the first thing on the line, and the SKILL is the
    // field after it.
    //
    //   - 2026-11-05 | creative-prose | detection | ...
    //     ^date          ^skill
    //
    // The first version stripped the date and expected the skill to be
    // the first remaining pipe-field. But the date is followed by a
    // PIPE, so stripping it left "| creative-prose | ..." and the
    // first field was empty. The skill is the first NON-EMPTY field.
    const date = (line.match(/-\s*(\d{4}-\d{2}-\d{2})/) || [])[1];
    const afterDate = line.replace(/^-\s*\d{4}-\d{2}-\d{2}\s*/, '');
    const skill = (afterDate.split('|').map((f) => f.trim()).find(Boolean) || '');
    if (!date || !skill) continue;

    out.push({
      line,
      date,
      skill,
      body: afterDate,
      confidence: confM[1].toLowerCase(),
      recurrence: Number(recM[1]),
      status: statusM[1],
      open: /OPEN/i.test(statusM[1]),
      ruleId: (/\bruleId=([A-Za-z0-9._-]+?)(?:\.\s|\s|\||$)/.exec(line) || [])[1] || null,
      evidence: (/(?:Offending text|Correction from the specialist):\s*"([^"]{10,300})"/.exec(line) || [])[1] || null,
      ruleText: (/\bRule:\s*(.+?)(?=\s*(?:\||\bOffending text:|\bCorrection from|\bconfidence:|\brecurrence:|\bstatus:|\bSource:|\bsource:))/i.exec(line) || [])[1] || null,
    });
  }
  return out;
}

/** The words that matter when comparing two rule statements. */
function contentWords(s) {
  return new Set((String(s || '').toLowerCase().match(/[a-z']{4,}/g) || []));
}

/**
 * Does the pack ALREADY state this rule?
 *
 * This is the most valuable single fact in the triage. A correction
 * that restates an existing rule is a DETECTION gap -- the rule is
 * there and nothing caught it -- and the fix is a CHECK, not a new
 * rule. A correction that does not restate an existing rule is a
 * genuine gap in the pack's guidance.
 *
 * TWO SIGNALS, IN ORDER OF TRUST:
 *
 * 1. THE RULE ID. A correction names the rule it is about
 *    (ruleId=R-dialogue-craft-explain-subtext). If that id is in the
 *    pack's rules.json, the pack states that rule -- exactly, no
 *    guessing. This is the signal to trust.
 *
 * 2. WORD OVERLAP, as a fallback for corrections that do not carry an
 *    id. This is a WEAK signal and is treated as one.
 *
 * WHY THE FALLBACK THRESHOLD IS 0.6 AND NOT 0.5: measured against the
 * real pack, a 0.5 threshold produced two distinct false positives.
 * "DO NOT begin a chapter with a date and time stamp" scored 0.50
 * against "DO NOT begin with one voice and shift to another without a
 * structural reason" -- the words "begin" and "time" overlapped and
 * nothing else did. At 0.6 it does not match, which is correct: that
 * rule is about switching voices, not about date stamps.
 *
 * The overlap also used to be computed against the whole injected pack
 * text, 41,000 characters of guidance and examples, where ordinary words
 * like "scene" and "note" appear regardless of what any rule says.
 * Comparing against the 38 rule TEXTS is both more precise and more
 * honest about what is being claimed.
 */
function isAlreadyStated(ruleText, ruleId, rules) {
  // Signal 1: the exact rule id.
  if (ruleId) {
    const byId = rules.find((r) => r.id === ruleId);
    if (byId) return true;
  }
  if (!ruleText) return false;

  // Signal 2: content-word overlap with the best-matching rule.
  const rw = contentWords(ruleText);
  if (rw.size < 3) return false;
  let best = 0;
  for (const t of rules.map((r) => r.text)) {
    const pw = contentWords(t);
    let shared = 0;
    for (const w of rw) if (pw.has(w)) shared++;
    const ratio = shared / rw.size;
    if (ratio > best) best = ratio;
  }
  return best >= 0.6;
}

/**
 * Does the pack TEACH the pattern the correction forbids?
 *
 * MEASURED 2026-11-04: the creative-prose pack was caught twice
 * teaching its own rule -- once through instructions, once through its
 * EXAMPLES. A correction that adds a rule the pack's own examples
 * contradict would make the pack worse, not better.
 *
 * So this checks the pack's EXAMPLES for the correction's own pattern.
 * The pack's self-consistency checker
 * (scripts/check_pack_self_consistency.js) does the same thing with
 * finer classification (prohibition vs. example); this is the coarse
 * version that the triage can use without running that check.
 *
 * It looks at the pattern BODIES -- the technique guidance and worked
 * examples -- and not at rules.json, because a rule that says "DO NOT
 * X" is not teaching X, it is forbidding it. An example that shows X
 * IS teaching it.
 */
function packTeachesIt(evidence, patternBodies) {
  if (!evidence) return false;
  // Take the distinctive words of the quoted failure -- the words that
  // would appear in a pattern matching it.
  const ew = contentWords(evidence);
  if (ew.size < 4) return false;
  const hay = patternBodies.join('\n').toLowerCase();
  let shared = 0;
  for (const w of ew) if (hay.includes(w)) shared++;
  return shared / ew.size >= 0.6;
}

/**
 * Load the pack's rules and its example-bearing pattern bodies.
 *
 * rules.json is the authoritative list of what the pack STATES.
 * The pattern files' bodies are where the pack TEACHES.
 */
function loadPack(packDir) {
  const rulesFile = path.join(packDir, 'rules.json');
  let rules = [];
  if (fs.existsSync(rulesFile)) {
    try {
      const r = JSON.parse(fs.readFileSync(rulesFile, 'utf8'));
      const arr = Array.isArray(r) ? r : (r.rules || []);
      rules = arr
        .map((x) => (typeof x === 'string' ? { id: null, text: x } : { id: x.id || null, text: x.text || '' }))
        .filter((x) => x.text);
    } catch (e) {
      console.error(`  ERROR: could not parse ${rulesFile}: ${e.message}`);
      process.exit(1);
    }
  }

  const patDir = path.join(packDir, 'patterns');
  const patternBodies = [];
  if (fs.existsSync(patDir)) {
    for (const f of fs.readdirSync(patDir)) {
      if (!f.endsWith('.json')) continue;
      try {
        const p = JSON.parse(fs.readFileSync(path.join(patDir, f), 'utf8'));
        if (p && p.body) patternBodies.push(p.body);
      } catch (e) { /* a pattern that will not parse is the self-consistency checker's problem */ }
    }
  }
  return { rules, patternBodies };
}

function main() {
  const args = parseArgs(process.argv);
  if (!args.inbox) {
    console.error('usage: --pack <dir> --inbox <path> [--out <path>] [--dry-run]');
    process.exit(1);
  }
  const minRec = Number.isFinite(args.minRecurrence) ? args.minRecurrence : 2;

  if (!fs.existsSync(args.inbox)) {
    console.error(`  ERROR: no inbox at ${args.inbox}`);
    process.exit(1);
  }
  const inboxText = fs.readFileSync(args.inbox, 'utf8');

  // The pack's injected text is what the model sees, so it is what a
  // correction has to be checked against.
  const { SyntaxisRuntime } = require(path.join(
    '/Users/brettgershon/.openclaw/workspace/projects/syntaxis', 'runtime/js/syntaxis-runtime.js'));
  let packText = '';
  try {
    packText = new SyntaxisRuntime(args.pack).load().inject();
  } catch (e) {
    console.error(`  ERROR: could not load the pack at ${args.pack}: ${e.message}`);
    process.exit(1);
  }

  const { rules, patternBodies } = loadPack(args.pack);
  if (rules.length === 0) {
    console.error(`  ERROR: no rules found in ${path.join(args.pack, 'rules.json')}`);
    process.exit(1);
  }

  const entries = parseInbox(inboxText);
  const open = entries.filter((e) => e.open);
  console.log(`  pack: ${path.basename(args.pack)} (${rules.length} rules, ${patternBodies.length} pattern bodies)`);
  console.log(`  inbox entries: ${entries.length} total, ${open.length} OPEN`);
  console.log(`  eligibility threshold: recurrence >= ${minRec}`);
  console.log('');

  const triage = [];
  for (const e of open) {
    const alreadyStated = isAlreadyStated(e.ruleText, e.ruleId, rules);
    const teachesIt = packTeachesIt(e.evidence, patternBodies);

    let recommendation;
    let reason;
    if (e.recurrence < minRec) {
      recommendation = 'wait';
      reason = `recurrence ${e.recurrence} is below ${minRec} -- one sighting is an anecdote`;
    } else if (alreadyStated && teachesIt) {
      recommendation = 'fix-detection';
      reason = 'the pack ALREADY states this rule AND its own text shows the pattern -- the rule is there and nothing caught it. The fix is a CHECK, not a new rule.';
    } else if (alreadyStated) {
      recommendation = 'fix-detection';
      reason = 'the pack ALREADY states this rule -- the rule is there and nothing caught it. The fix is a CHECK, not a new rule.';
    } else if (teachesIt) {
      recommendation = 'fix-pack-conflict';
      reason = 'the pack does NOT state this rule, but its own text shows the pattern. Adding the rule alone would not help -- the pack is teaching the thing it would forbid.';
    } else {
      recommendation = 'propose-rule';
      reason = 'the pack does not state this rule and does not show the pattern -- a genuine gap in the guidance.';
    }

    triage.push({
      date: e.date,
      skill: e.skill,
      ruleId: e.ruleId,
      rule: e.ruleText,
      evidence: e.evidence,
      recurrence: e.recurrence,
      confidence: e.confidence,
      recommendation,
      reason,
    });
  }

  triage.sort((a, b) => {
    const rank = { 'propose-rule': 0, 'fix-pack-conflict': 1, 'fix-detection': 2, wait: 3 };
    if (rank[a.recommendation] !== rank[b.recommendation]) {
      return rank[a.recommendation] - rank[b.recommendation];
    }
    return b.recurrence - a.recurrence;
  });

  console.log('  TRIAGE\n');
  for (const t of triage) {
    console.log(`  [${t.recommendation}] ${t.skill}${t.ruleId ? ` (${t.ruleId})` : ''} -- recurrence ${t.recurrence}, confidence ${t.confidence}`);
    console.log(`      ${t.reason}`);
    if (t.rule) console.log(`      rule: ${t.rule.slice(0, 110)}`);
    if (t.evidence) console.log(`      evidence: ${t.evidence.slice(0, 110)}`);
    console.log('');
  }

  const counts = {};
  for (const t of triage) counts[t.recommendation] = (counts[t.recommendation] || 0) + 1;
  console.log('  SUMMARY');
  for (const k of ['propose-rule', 'fix-pack-conflict', 'fix-detection', 'wait']) {
    if (counts[k]) console.log(`    ${k}: ${counts[k]}`);
  }
  console.log('');

  const result = {
    pack: path.basename(args.pack),
    inbox: args.inbox,
    minRecurrence: minRec,
    generatedAt: new Date().toISOString(),
    counts,
    triage,
  };

  if (args.out) {
    fs.writeFileSync(args.out, JSON.stringify(result, null, 2) + '\n');
    console.log(`  wrote triage to ${args.out}`);
  }
  if (args.dryRun) {
    console.log('\n  (dry run -- nothing written)');
  }
}

if (require.main === module) main();
