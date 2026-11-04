#!/usr/bin/env node
'use strict';

/**
 * measure_creative_prose_precision.js
 *
 * Measure the firing rate and evidence of the creative-prose pack's DECLARED
 * checks against the generated-output blocks in /tmp/corpus.json. Prompt strings
 * are excluded because they are not model prose. The output is a raw precision
 * report: for each check it lists which output blocks fired and up to three
 * capped evidence samples. A human reads the blocks to decide which hits are
 * true positives and which are false positives.
 *
 * Regex match iterations are hard-capped per check per block to avoid the
 * runaway-loop bug that affects scripts/show_pattern_spans.js.
 */

const fs = require('fs');
const path = require('path');

const ROOT = path.resolve(__dirname, '..');
const CORPUS_PATH = '/tmp/corpus.json';
const VALIDATION_PATH = path.join(ROOT, 'packs/creative-prose/validation.json');
const { runCheck } = require(path.join(ROOT, 'scripts/ab_check_runner.js'));

const MAX_MATCHES_PER_BLOCK = 100;

const corpus = JSON.parse(fs.readFileSync(CORPUS_PATH, 'utf8'));
const cfg = JSON.parse(fs.readFileSync(VALIDATION_PATH, 'utf8'));

const isPrompt = (t) => t.startsWith('Write a scene') || t.startsWith('Write a short');
const outputs = corpus.filter((t) => !isPrompt(t));

function cappedSamples(check, text) {
  const kind = check.kind || 'pattern';
  if (kind !== 'pattern' && kind !== 'max-count') {
    return [];
  }
  let re;
  try {
    const flags = (check.flags || 'g').replace(/g/g, '') + 'g';
    re = new RegExp(check.pattern, flags);
  } catch (e) {
    return [`invalid pattern: ${e.message}`];
  }

  const samples = [];
  let m;
  let count = 0;
  while ((m = re.exec(text)) !== null && count < MAX_MATCHES_PER_BLOCK) {
    samples.push(m[0].replace(/\n+/g, ' ').slice(0, 90));
    count++;
    if (m[0] === '') re.lastIndex++;
  }
  return samples;
}

console.log(`creative-prose precision report`);
console.log(`  corpus strings: ${corpus.length}`);
console.log(`  output (prose) blocks: ${outputs.length}`);
console.log(`  checks: ${cfg.checks.length}`);
console.log(`  match cap per check per block: ${MAX_MATCHES_PER_BLOCK}`);
console.log('');

let totalHits = 0;
for (const check of cfg.checks) {
  const hits = [];
  for (let i = 0; i < corpus.length; i++) {
    if (isPrompt(corpus[i])) continue;
    const v = runCheck(check, corpus[i]);
    if (v.length) hits.push(i);
  }
  totalHits += hits.length;

  const ruleText = (check.rule || '').slice(0, 70).replace(/\n/g, ' ');
  console.log(`CHECK: ${ruleText}${ruleText.length >= 70 ? '...' : ''}`);
  console.log(`  hits: ${hits.length}  blocks: [${hits.join(' ')}]`);

  for (const idx of hits.slice(0, 3)) {
    const samples = cappedSamples(check, corpus[idx]);
    const runnerEvidence = runCheck(check, corpus[idx]).map((x) => (x.evidence || '').slice(0, 80));
    console.log(`    block ${idx}: ${runnerEvidence.join('; ')}`);
    if (samples.length) {
      for (const s of samples.slice(0, 2)) {
        console.log(`      sample: ${s}`);
      }
    }
  }
  if (hits.length > 3) {
    console.log(`    ... and ${hits.length - 3} more block(s)`);
  }
  console.log('');
}

console.log(`total flagged blocks (with deduplication across checks not applied): ${totalHits}`);
console.log(`unique blocks flagged by at least one check: ${new Set(cfg.checks.flatMap((c) => corpus.map((t, i) => (!isPrompt(t) && runCheck(c, t).length ? i : -1)).filter((i) => i !== -1))).size}`);
