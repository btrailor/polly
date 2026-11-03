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
    review: null,
    dryRun: false,
  };
  for (let i = 0; i < args.length; i++) {
    const a = args[i];
    if (a === '--pack') opts.pack = args[++i];
    else if (a === '--review') opts.review = args[++i];
    else if (a === '--dry-run') opts.dryRun = true;
    else {
      console.error(`Unknown option: ${a}`);
      process.exit(1);
    }
  }
  if (!opts.review) {
    console.error('Usage: node scripts/promote-reviewed.js --review <path> [--pack <path>] [--dry-run]');
    process.exit(1);
  }
  return opts;
}

function parseApprovedIds(md) {
  const ids = [];
  const lines = md.split(/\r?\n/);
  const headerRe = /###\s+.*\(`([^`]+)`\)/;
  let currentId = null;
  for (const line of lines) {
    const header = line.match(headerRe);
    if (header) currentId = header[1];
    if (currentId && /^\s*-\s*\[x\]\s*approve/i.test(line)) {
      ids.push(currentId);
    }
  }
  return ids;
}

const opts = parseArgs();
const packDir = expandHome(opts.pack);
const reviewPath = expandHome(opts.review);

if (!fs.existsSync(reviewPath)) {
  console.error(`Review file not found: ${reviewPath}`);
  process.exit(1);
}

const md = fs.readFileSync(reviewPath, 'utf8');
const approvedIds = parseApprovedIds(md);
console.log(`Found ${approvedIds.length} approved candidate(s): ${approvedIds.join(', ') || '(none)'}`);

if (approvedIds.length === 0) {
  console.log('Nothing to promote.');
  process.exit(0);
}

const runtime = new SyntaxisRuntime(packDir).load();

const promoted = [];
for (const id of approvedIds) {
  if (opts.dryRun) {
    console.log(`[dry-run] Would promote ${id}`);
    promoted.push(id);
    continue;
  }
  try {
    runtime.approve(id);
    runtime.promote(id);
    promoted.push(id);
    console.log(`Promoted ${id}`);
  } catch (e) {
    console.error(`Failed to promote ${id}: ${e.message}`);
  }
}

if (!opts.dryRun && promoted.length > 0) {
  const marker = `\n\n## Promotion record\n\nPromoted ${promoted.length} candidate(s) at ${new Date().toISOString()}: ${promoted.map(s => `\`${s}\``).join(', ')}\n`;
  fs.appendFileSync(reviewPath, marker);
  console.log(`Appended promotion record to ${reviewPath}`);
}

console.log(`Done. Promoted ${promoted.length}/${approvedIds.length} approved candidates.`);
