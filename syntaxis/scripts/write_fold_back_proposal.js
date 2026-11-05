#!/usr/bin/env node
'use strict';

/**
 * Write the fold-back proposal: what the corrections say should change,
 * and what should NOT change.
 *
 * WHY A PROPOSAL AND NOT AN EDIT
 *
 * The correction loop's output side is the part that changes a pack, and
 * a pack is what every consumer sees. Editing a pack from an unattended
 * cron run, on the strength of a word-overlap heuristic, would put an
 * unreviewed rule into the injection that every prose draft is written
 * against. The pack has already been caught teaching its own rule twice
 * -- the failure mode of a pack that was edited without enough care.
 *
 * So the flow's job ends at a PROPOSAL: a file that says, in the
 * pack's own vocabulary, what rule would be added (or which existing
 * rule needs a check), with the evidence that justified it. A person
 * promotes it, or throws it away. That keeps the unattended part
 * unattended -- it gathers and judges mechanically -- and the
 * judgment call with the person who owns the pack.
 *
 * WHAT THE PROPOSAL CONTAINS
 *
 *   - a proposal per correction, grouped by what the triage decided
 *   - the rule text, written in the pack's DO NOT form
 *   - the evidence, verbatim, because a rule without evidence is a
 *     preference
 *   - the section it belongs in, when the pack has one
 *
 * Usage:
 *   node scripts/write_fold_back_proposal.js --pack <pack-dir> \
 *     --triage <triage.json> --out <proposal.md> [--dry-run]
 *
 * Exit codes: 0 = proposal written, 1 = error.
 */

const fs = require('fs');
const path = require('path');

function parseArgs(argv) {
  const out = {};
  for (let i = 2; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--pack') out.pack = argv[++i];
    else if (a === '--triage') out.triage = argv[++i];
    else if (a === '--out') out.out = argv[++i];
    else if (a === '--dry-run') out.dryRun = true;
  }
  return out;
}

/**
 * The pack's sections -- the pattern files, each of which is one
 * technique with its own rules.
 */
function loadSections(packDir) {
  const patDir = path.join(packDir, 'patterns');
  const sections = [];
  if (!fs.existsSync(patDir)) return sections;
  for (const f of fs.readdirSync(patDir).sort()) {
    if (!f.endsWith('.json')) continue;
    try {
      const p = JSON.parse(fs.readFileSync(path.join(patDir, f), 'utf8'));
      sections.push({
        file: f,
        id: p.id || f.replace(/\.json$/, ''),
        name: p.name || p.id || f,
        description: p.description || '',
      });
    } catch (e) { /* a pattern that will not parse is the self-consistency checker's problem */ }
  }
  return sections;
}

/**
 * Which section does this rule belong in?
 *
 * The section is a guess, and it is labelled as one in the proposal.
 * The pack's own self-consistency checker
 * (scripts/check_pack_self_consistency.js) verifies that a rule is
 * reachable from its section; a wrong guess is caught there, which is
 * why this can be a guess at all.
 */
function guessSection(ruleText, sections, rules) {
  if (!ruleText) return null;
  const words = new Set((String(ruleText).toLowerCase().match(/[a-z']{4,}/g) || []));
  if (words.size < 2) return null;

  let best = null;
  let bestScore = 0;
  for (const s of sections) {
    const hay = (s.name + ' ' + s.description + ' ' + s.file).toLowerCase();
    const hw = new Set(hay.match(/[a-z']{4,}/g) || []);
    let shared = 0;
    for (const w of words) if (hw.has(w)) shared++;
    const score = shared / words.size;
    if (score > bestScore) { bestScore = score; best = s; }
  }
  // Require a real margin, not one incidental word.
  return bestScore >= 0.25 ? { section: best, score: bestScore } : null;
}

/** The pack's rule form: "DO NOT <what>." */
function toRuleForm(ruleText) {
  if (!ruleText) return null;
  const t = String(ruleText).trim();
  if (/^DO NOT\b/i.test(t)) return t.replace(/\s+/g, ' ').trim();
  // "Rule: Keep modifier count low." -> "DO NOT keep modifier count low."
  const stripped = t.replace(/^Rule:\s*/i, '').trim();
  return 'DO NOT ' + stripped.charAt(0).toLowerCase() + stripped.slice(1);
}

function main() {
  const args = parseArgs(process.argv);
  if (!args.triage || !args.out) {
    console.error('usage: --pack <dir> --triage <triage.json> --out <proposal.md> [--dry-run]');
    process.exit(1);
  }
  if (!fs.existsSync(args.triage)) {
    console.error(`  ERROR: no triage at ${args.triage}`);
    process.exit(1);
  }
  const triage = JSON.parse(fs.readFileSync(args.triage, 'utf8'));
  const packDir = args.pack || path.join('/Users/brettgershon/.openclaw/workspace/projects/syntaxis/packs', triage.pack);

  const sections = loadSections(packDir);
  const rules = fs.existsSync(path.join(packDir, 'rules.json'))
    ? JSON.parse(fs.readFileSync(path.join(packDir, 'rules.json'), 'utf8')).rules
    : [];

  const actionable = (triage.triage || []).filter((t) => t.recommendation !== 'wait');
  const waiting = (triage.triage || []).filter((t) => t.recommendation === 'wait');

  const lines = [];
  const P = (s = '') => lines.push(s);

  P(`# Fold-back proposal — ${triage.pack}`);
  P();
  P(`Generated: ${triage.generatedAt || new Date().toISOString()}`);
  P();
  P(`Source inbox: \`${triage.inbox}\``);
  P(`Threshold: recurrence ≥ ${triage.minRecurrence}`);
  P();
  P('---');
  P();
  P('## What this is');
  P();
  P('Corrections that arrived through the delivery wire, triaged against this pack.');
  P('**Nothing here has been changed in the pack.** Each item below says what');
  P('would change and why. Promote the ones you agree with; discard the rest.');
  P();
  P('The triage decided four things mechanically: whether a correction is eligible');
  P('at all, whether the pack already states the rule, whether the pack\'s own text');
  P('shows the pattern it would forbid, and how strongly it is evidenced.');
  P('It did **not** decide whether a rule is worth having, or how it should be');
  P('worded. Those are the two decisions below.');
  P();

  if (actionable.length === 0) {
    P('## No actionable corrections');
    P();
    P(waiting.length
      ? `All ${waiting.length} correction(s) are below the recurrence threshold of ${triage.minRecurrence}. One sighting is an anecdote; wait for a second.`
      : 'The inbox had no open corrections.');
    P();
  }

  const groups = [
    { key: 'propose-rule', title: 'Propose a new rule', blurb: 'The pack does not state this rule and does not show the pattern. Adding the rule is the fix.' },
    { key: 'fix-pack-conflict', title: 'The pack teaches what it would forbid', blurb: 'The pack does not state this rule, but its own guidance or examples show the pattern. **Adding the rule alone would not help** — the conflict has to be fixed too.' },
    { key: 'fix-detection', title: 'The rule exists; the check does not', blurb: 'The pack already states this rule. The rule is there and nothing caught it, so the fix is a **check**, not a new rule.' },
  ];

  for (const g of groups) {
    const items = actionable.filter((t) => t.recommendation === g.key);
    if (items.length === 0) continue;
    P(`## ${g.title}`);
    P();
    P(g.blurb);
    P();
    for (const t of items) {
      P(`### ${t.ruleId ? `\`${t.ruleId}\`` : t.skill} — ${t.skill}`);
      P();
      P(`- **Recurrence:** ${t.recurrence} (confidence: ${t.confidence})`);
      P(`- **First seen:** ${t.date}`);
      if (t.rule) P(`- **Rule as reported:** ${t.rule}`);
      if (t.evidence) P(`- **Evidence:** "${t.evidence}"`);

      const g2 = guessSection(t.rule, sections, rules);
      if (g2) {
        P(`- **Likely section:** ${g2.section.name} (\`${g2.section.file}\`) — *a guess; \`check_pack_self_consistency.js\` verifies it*`);
      }

      P();
      if (g.key === 'propose-rule') {
        const rule = toRuleForm(t.rule);
        P('**Proposed rule** (promote into the pack\'s rules.json and its section):');
        P();
        P('```');
        P(rule || '(the correction carried no rule text — write one)');
        P('```');
        P();
        P('**And:** a check that would catch it, so the next occurrence is detected');
        P('rather than reported. A rule without a check is a rule that will be');
        P('broken again silently.');
      } else if (g.key === 'fix-pack-conflict') {
        P('**Needed:** a rule, **and** a fix to the pack\'s own guidance or examples');
        P('that show the pattern. The conflict is the real defect.');
      } else {
        P('**Needed:** a check for the existing rule. No new rule is required —');
        P('adding one would duplicate what the pack already says.');
        if (t.ruleId) {
          const known = rules.find((r) => r.id === t.ruleId);
          if (known) {
            P();
            P(`The rule the pack already states: "${known.text}"`);
          }
        }
      }
      P();
      P('---');
      P();
    }
  }

  if (waiting.length) {
    P(`## Waiting (${waiting.length})`);
    P();
    P('Below the recurrence threshold. These will reappear in the triage once');
    P(`they reach ${triage.minRecurrence}.`);
    P();
    for (const t of waiting) {
      P(`- ${t.date} | ${t.skill}${t.ruleId ? ` (\`${t.ruleId}\`)` : ''} — recurrence ${t.recurrence}, confidence ${t.confidence}`);
    }
    P();
  }

  const md = lines.join('\n');
  if (args.dryRun) {
    console.log(md);
    console.log('\n(dry run — nothing written)');
    return;
  }
  fs.mkdirSync(path.dirname(args.out), { recursive: true });
  fs.writeFileSync(args.out, md);
  console.log(`  wrote fold-back proposal to ${args.out}`);
  console.log(`  ${actionable.length} actionable, ${waiting.length} waiting`);
}

if (require.main === module) main();
