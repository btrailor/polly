#!/usr/bin/env node
'use strict';

/**
 * promote-flow.js — sign off a staged flow spec and promote it to live.
 *
 * A flow spec executes shell commands. Unlike an ordinary script in a repo,
 * a flow runs unattended on a schedule or on an agent's initiative, so it is
 * held to the same governance standard as pack entries: nothing enters the
 * live set without explicit, attributed human approval.
 *
 * Unlike the pack gate, a flow has no per-batch review document. The
 * approval record is a sidecar in a SEPARATE directory from the spec, and it
 * is bound to the spec's exact bytes by SHA-256. That binding is the point:
 *
 *   - An agent editing the spec does not thereby approve it.
 *   - An edit after approval invalidates the approval (hash mismatch), so the
 *     runner refuses until a human re-signs the new content.
 *
 * Trust boundary: `conductor/flows/approvals/`. Anything that can write there
 * can mint an approval. In practice that is the operator and the promotion
 * command itself.
 *
 * Usage:
 *   node scripts/promote-flow.js --flow <staging path> --approved-by <name> \
 *        [--note <text>] [--dry-run]
 */

const fs = require('fs');
const path = require('path');
const os = require('os');
const crypto = require('crypto');

const SYNTAXIS_DIR = path.resolve(__dirname, '..');
const FLOWS_DIR = path.join(SYNTAXIS_DIR, 'conductor', 'flows');
const STAGING_DIR = path.join(FLOWS_DIR, 'staging');
const LIVE_DIR = path.join(FLOWS_DIR, 'live');
const APPROVALS_DIR = path.join(FLOWS_DIR, 'approvals');

function expandHome(p) {
  if (p && p.startsWith('~')) return path.join(os.homedir(), p.slice(1));
  return p;
}

function parseArgs() {
  const args = process.argv.slice(2);
  const opts = { flow: null, approvedBy: null, note: null, dryRun: false };
  for (let i = 0; i < args.length; i++) {
    const a = args[i];
    if (a === '--flow') opts.flow = args[++i];
    else if (a === '--approved-by') opts.approvedBy = args[++i];
    else if (a === '--note') opts.note = args[++i];
    else if (a === '--dry-run') opts.dryRun = true;
    else {
      console.error(`Unknown option: ${a}`);
      process.exit(1);
    }
  }
  if (!opts.flow) {
    console.error('Usage: node scripts/promote-flow.js --flow <path> --approved-by <name> [--note <text>] [--dry-run]');
    process.exit(1);
  }
  if (!opts.approvedBy) {
    console.error('Error: --approved-by is required. A flow executes shell commands; approval must be attributed.');
    process.exit(1);
  }
  return opts;
}

/** Strip the `.flow.json` suffix to get the flow's file-safe name. */
function flowNameFrom(specPath) {
  return path.basename(specPath).replace(/\.flow\.json$/, '');
}

function sha256(buffer) {
  return crypto.createHash('sha256').update(buffer).digest('hex');
}

/**
 * Print exactly what will execute, so the approver sees the shell commands
 * rather than trusting a summary of them.
 */
function printSummary(spec, specPath, digest) {
  const steps = spec.steps || [];
  const infer = steps.filter((s) => s.kind === 'infer');
  const embed = steps.filter((s) => s.kind === 'embed');
  const script = steps.filter((s) => s.kind === 'script');

  console.log('');
  console.log('  flowId      :', spec.flowId || '(unnamed)');
  console.log('  description  :', spec.description || '(none)');
  console.log('  spec file    :', specPath);
  console.log('  sha256       :', digest);
  console.log('  steps        :', steps.length,
    `(${script.length} script, ${infer.length} infer, ${embed.length} embed)`);
  console.log('  model calls  :', infer.length, '(if every infer step runs)');
  console.log('');
  console.log('  Shell commands that will execute:');
  for (const s of steps) {
    if (s.kind !== 'script') continue;
    console.log(`    [${s.id}] ${s.command}`);
  }

  if (infer.length) {
    console.log('');
    console.log('  Model-bearing steps (run via Polly Router, localOnly enforced):');
    for (const s of infer) {
      console.log(`    [${s.id}] tier=${s.tier || '(default)'} purpose=${s.purpose || '(none)'}`);
    }
  }

  // A `script` step can still call a model INTERNALLY. If it passes a model
  // flag, the flow controls that model and the reviewer must see it --
  // otherwise "script" reads as "free", which it is not.
  const modelPassing = steps.filter(
    (s) => s.kind === 'script' && /--model\b/.test(s.command || ''));
  if (modelPassing.length) {
    console.log('');
    console.log('  Script steps that call a model INTERNALLY (flow controls the model):');
    for (const s of modelPassing) {
      console.log(`    [${s.id}] model=${s.model || '(from spec params)'} tier=${s.tier || '(none)'}`);
    }
  }
  console.log('');
}

const opts = parseArgs();
const specPath = path.resolve(expandHome(opts.flow));

if (!fs.existsSync(specPath)) {
  console.error(`Flow spec not found: ${specPath}`);
  process.exit(1);
}

const raw = fs.readFileSync(specPath);
const digest = sha256(raw);

let spec;
try {
  spec = JSON.parse(raw.toString('utf8'));
} catch (e) {
  console.error(`Flow spec is not valid JSON: ${e.message}`);
  process.exit(1);
}

if (!spec.flowId) {
  console.error('Flow spec is missing a required "flowId" field.');
  process.exit(1);
}
if (!Array.isArray(spec.steps) || spec.steps.length === 0) {
  console.error('Flow spec has no steps.');
  process.exit(1);
}

const name = flowNameFrom(specPath);

console.log('='.repeat(70));
console.log('CHAIN SIGN-OFF');
console.log('='.repeat(70));

printSummary(spec, specPath, digest);

if (opts.dryRun) {
  console.log('[dry-run] No files written.');
  process.exit(0);
}

// --- Promote ---------------------------------------------------------------

fs.mkdirSync(LIVE_DIR, { recursive: true });
fs.mkdirSync(APPROVALS_DIR, { recursive: true });

const livePath = path.join(LIVE_DIR, path.basename(specPath));
const approvalPath = path.join(APPROVALS_DIR, `${name}.approval.json`);

fs.copyFileSync(specPath, livePath);

const record = {
  flowId: spec.flowId,
  specPath: path.relative(SYNTAXIS_DIR, livePath),
  specSha256: sha256(fs.readFileSync(livePath)),
  approvedBy: opts.approvedBy,
  approvedAt: new Date().toISOString(),
  note: opts.note || null,
  stepCount: spec.steps.length,
  modelCalls: spec.steps.filter((s) => s.kind === 'infer').length,
};

fs.writeFileSync(approvalPath, JSON.stringify(record, null, 2) + '\n');

console.log('Promoted:');
console.log(`  spec    -> ${livePath}`);
console.log(`  approval-> ${approvalPath}`);
console.log('');
console.log(`Approved by ${opts.approvedBy} at ${record.approvedAt}`);
console.log('The approval is bound to the sha256 above. Any later edit to the');
console.log('live spec invalidates it and the runner will refuse until re-signed.');
