#!/usr/bin/env node
'use strict';

const fs = require('fs');
const path = require('path');
const os = require('os');
const { SyntaxisRuntime } = require('../runtime/js/syntaxis-runtime');

function expandHome(p) {
  if (p && p.startsWith('~')) return path.join(os.homedir(), p.slice(1));
  return p;
}

function parseArgs() {
  const args = process.argv.slice(2);
  const opts = {
    pack: '~/.openclaw/workspace/projects/syntaxis/packs/spatial-composition',
    count: 20,
    seed: 1,
    threshold: null,
    reviewDir: null,
    dryRun: false,
  };
  for (let i = 0; i < args.length; i++) {
    const a = args[i];
    if (a === '--pack') opts.pack = args[++i];
    else if (a === '--count') {
      const parsed = parseInt(args[++i], 10);
      if (!Number.isFinite(parsed) || parsed <= 0) {
        console.error(`--count "${args[i]}" is not a positive number; using default ${opts.count}`);
      } else {
        opts.count = parsed;
      }
    }
    else if (a === '--seed') {
      // parseInt of an empty or non-numeric string is NaN, and NaN is not
      // falsy-checked by the `seed !== undefined && seed !== null` guard in
      // reviewFileName() -- so a NaN seed used to reach the filename and
      // produce "…-seedNaN.md". Measured 2026-11-16: the flow runner
      // substitutes ${SYNTAXIS_PARAM_SEED} from a step param that resolves
      // to "" when the seed is not supplied, and an empty --seed produced
      // exactly that artifact.
      //
      // Fall back to the default seed when the value does not parse, so a
      // missing or malformed seed can never poison the artifact name.
      const raw = args[++i];
      const parsed = parseInt(raw, 10);
      if (!Number.isFinite(parsed)) {
        console.error(`--seed "${raw}" is not a number; using default seed ${opts.seed}`);
        opts.seed = opts.seed;
      } else {
        opts.seed = parsed;
      }
    }
    else if (a === '--threshold') {
      const parsed = parseFloat(args[++i]);
      if (!Number.isFinite(parsed)) {
        console.error(`--threshold "${args[i]}" is not a number; using the pack default`);
      } else {
        opts.threshold = parsed;
      }
    }
    else if (a === '--review-dir') opts.reviewDir = args[++i];
    else if (a === '--dry-run') opts.dryRun = true;
    else {
      console.error(`Unknown option: ${a}`);
      process.exit(1);
    }
  }
  return opts;
}

function findReviewDir(requested) {
  if (requested) return expandHome(requested);
  const icloud = expandHome('~/Library/Mobile Documents/com~apple~CloudDocs/Documents/_review');
  if (fs.existsSync(icloud)) return icloud;
  return null;
}

/**
 * Build a review filename that is unique per run.
 *
 * The filename used to be dated by DAY only, so two runs on the same day
 * wrote to the same path — the second run silently overwrote the first
 * review artifact, discarding any approvals already recorded in it. The
 * seed is included so each run produces a distinct file.
 */
function reviewFileName(seed) {
  const stamp = new Date().toISOString().split('T')[0];
  // Number.isFinite guards against NaN as well as undefined/null: NaN is
  // neither undefined nor null, so the old check let "seedNaN" through.
  const suffix = Number.isFinite(seed) ? `-seed${seed}` : '';
  return `Syntaxis-Spatial-Composition-staging-${stamp}${suffix}.md`;
}

function generateReviewMarkdown(packId, packVersion, candidates, reviewPath, packDir) {
  const date = new Date().toISOString().split('T')[0];
  let md = `# Syntaxis — Spatial Composition Staging Review\n\n`;
  md += `**Pack:** ${packId} v${packVersion}  \n`;
  md += `**Generated:** ${new Date().toISOString()}  \n`;
  md += `**Review file:** \`${reviewPath}\`  \n\n`;
  md += `## How to review\n\n`;
  md += `- Each candidate was generated deterministically and scored structurally (no AI tokens).\n`;
  md += `- Candidates are already staged in \`packs/spatial-composition/staging/\`.\n`;
  md += `- Approve a candidate by changing \`[ ]\` to \`[x]\` in the line below its name.\n`;
  md += `- Reject a candidate by leaving the box empty or deleting its section.\n`;
  md += `- When done, run:\n\n`;
  md += `\`\`\`bash\n`;
  md += `node scripts/promote-reviewed.js --pack ${packDir} --review "${reviewPath}"\n`;
  md += `\`\`\`\n\n`;
  md += `## Candidates\n\n`;

  for (const c of candidates) {
    md += `### ${c.name} (\`${c.id}\`)\n\n`;
    md += `- [ ] approve\n`;
    md += `- **Score:** ${c.score.toFixed(3)}\n`;
    md += `- **Parents:** ${c.derivation.parents.join(' + ')}\n`;
    md += `- **Technique IDs:** ${(c.techniqueIds || []).join(', ')}\n`;
    md += `- **Seed:** ${c.derivation.seed}\n`;
    md += `- **Blender mode:** ${c.derivation.mode}\n`;
    if (c.report) {
      md += `- **Structural report:**\n`;
      for (const [k, v] of Object.entries(c.report)) {
        md += `  - ${k}: ${typeof v === 'number' ? v.toFixed(3) : v}\n`;
      }
    }
    md += `\n`;
  }

  md += `---\n`;
  md += `*End of review. Promote approved candidates with the script above.*\n`;
  return md;
}

const opts = parseArgs();
const packDir = expandHome(opts.pack);
const runtime = new SyntaxisRuntime(packDir).load();

const threshold = opts.threshold != null
  ? opts.threshold
  : (runtime.manifest.governance.promotionThreshold || 0.65);

console.log(`Loaded pack ${runtime.manifest.packId} v${runtime.manifest.version}`);
console.log(`Generating ${opts.count} candidates (seed=${opts.seed}, threshold=${threshold})...`);

const allCandidates = runtime.mutate({ count: opts.count, seed: opts.seed });
const candidates = allCandidates.filter(c => c.score >= threshold);
console.log(`Staged ${candidates.length}/${allCandidates.length} candidates above threshold ${threshold}`);

if (candidates.length === 0) {
  console.log('No candidates to review. Exiting.');
  process.exit(0);
}

let reviewDir = findReviewDir(opts.reviewDir);
let reviewPath;
if (reviewDir) {
  reviewPath = path.join(reviewDir, reviewFileName(opts.seed));
} else {
  reviewDir = path.join(packDir, 'review');
  reviewPath = path.join(reviewDir, reviewFileName(opts.seed));
}

if (!opts.dryRun) {
  fs.mkdirSync(path.dirname(reviewPath), { recursive: true });
}

const stagedPaths = [];
for (const c of candidates) {
  if (!opts.dryRun) {
    stagedPaths.push(runtime.stage(c));
  }
}

const md = generateReviewMarkdown(runtime.manifest.packId, runtime.manifest.version, candidates, reviewPath, packDir);
if (!opts.dryRun) {
  fs.writeFileSync(reviewPath, md);
}

console.log(`Review artifact: ${reviewPath}`);
console.log(`Staged ${stagedPaths.length} candidate descriptors`);
console.log('Next step: approve candidates in the review file, then run promote-reviewed.js');
