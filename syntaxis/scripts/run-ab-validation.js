#!/usr/bin/env node
'use strict';

/**
 * A/B validation runner for the norns-lua pattern pack.
 * 
 * Runs the same prompt with and without the pack injected, against the same
 * local Ollama model, with identical parameters. Records outputs and token
 * counts to a report file.
 *
 * Usage:
 *   node run-ab-validation.js --model qwen2.5-coder:32b --pack ../../packs/norns-lua --report ../../reports/norns-lua-ab-validation-2026-08-10.md
 */

const fs = require('fs');
const path = require('path');
const http = require('http');
const os = require('os');

// --- Args ---
const args = process.argv.slice(2);
function getArg(name, def) {
  const i = args.indexOf('--' + name);
  return i >= 0 ? args[i + 1] : def;
}
const MODEL = getArg('model', 'qwen2.5-coder:32b');
// The pack may be given as a bare name, a path relative to the Syntaxis
// root, or an absolute path.
//
// MEASURED 2026-11-03: this resolved against the CWD, so a bare pack
// name resolved to <cwd>/creative-prose and the run failed with a
// manifest-not-found error. The two Python scripts in the same flow
// resolved the same argument differently -- to <syntaxis>/creative-prose
// -- which is also wrong, because the packs live in packs/.
//
// Three resolvers for one argument, two of them wrong, and the flow's
// on_fail policy is `warn`, so the run continued and the review note
// step wrote a confident note about a measurement that never happened.
//
// The resolution now matches scripts/pack_resolver.py: absolute path,
// then a path relative to the Syntaxis root, then a bare name under
// packs/.
const PACK_ARG = getArg('pack', path.join(__dirname, '..', 'packs', 'norns-lua'));
function resolvePackDir(arg) {
  if (path.isAbsolute(arg)) return arg;
  const fromRoot = path.resolve(__dirname, '..', arg);
  if (fs.existsSync(fromRoot) && fs.statSync(fromRoot).isDirectory()) return fromRoot;
  const fromPacks = path.resolve(__dirname, '..', 'packs', path.basename(arg));
  if (fs.existsSync(fromPacks) && fs.statSync(fromPacks).isDirectory()) return fromPacks;
  // Nothing matched. Return the most likely intended path so the error
  // names the place it looked.
  return arg.length > 1 && arg.includes('/') ? fromRoot : fromPacks;
}
const PACK_DIR = resolvePackDir(PACK_ARG);
const REPORT_PATH = path.resolve(getArg('report', path.join(__dirname, '..', 'reports', 'norns-lua-ab-validation-2026-08-10.md')));
const OLLAMA_HOST = 'localhost';
const OLLAMA_PORT = 11434;

// Length control: cap BOTH arms at the same output token budget so the
// comparison is fair. 0 means no cap (the historical behaviour).
//
// Measured 2026-11-03 on creative-prose: without a cap the with-pack
// arm wrote 1,730 words against the bare arm's 1,243 (1.39x), which
// inflates every violation count. Per sentence -- the fairer measure,
// since a sentence is a chance to break a rule -- the pack went from
// 26.3 violations per 100 sentences against bare's 5.6, down to 5.0.
//
// With a cap the arms are comparable by construction.
const NUM_PREDICT = parseInt(getArg('num-predict', '0'), 10) || 0;

// Request timeout. The 32B with an 8192-token context and a 40K-char
// pack injection can take minutes per generation; 10 minutes is far
// above any observed good run and far below "hung forever".
//
// Measured 2026-11-03: with no timeout, a stalled generation left the
// script waiting on an ESTABLISHED connection with the ollama runner
// at 0% CPU. The connection was idle, not busy -- nothing was going to
// arrive.
const REQUEST_TIMEOUT_MS = parseInt(getArg('timeout-ms', '600000'), 10) || 600000;

// Context window.
//
// Measured 2026-11-03: this was hardcoded at 8192, but the
// creative-prose pack injects 41,425 chars (~10,356 tokens). A request
// larger than the context is TRUNCATED by ollama -- from the FRONT,
// which is where the pack sits. So the model was not always seeing the
// whole pack, and the A/B was measuring a truncated pack without
// saying so.
//
// The model supports 32768 (qwen2.context_length), so the runner was
// asking for a quarter of what it could have had.
const NUM_CTX = parseInt(getArg('num-ctx', '32768'), 10) || 32768;

// --- Load pack injection text ---
function loadPackInjection(packDir) {
  const { SyntaxisRuntime } = require(path.join(__dirname, '..', 'runtime', 'js', 'syntaxis-runtime'));
  const runtime = new SyntaxisRuntime(packDir).load();
  const injected = runtime.inject();
  return { injected, runtime };
}

// --- Ollama API call ---
function ollamaChat(model, messages, options = {}) {
  return new Promise((resolve, reject) => {
    const body = JSON.stringify({
      model,
      messages,
      stream: false,
      options: {
        temperature: options.temperature || 0.7,
        num_ctx: options.num_ctx || NUM_CTX,
        seed: options.seed || 42,
        // Length control. The pack adds ~40K chars of context, so the
        // with-pack arm writes ~1.4x more words than the bare arm --
        // and more words means more chances to trip any rule. Capping
        // both arms at the same token budget makes them comparable by
        // construction instead of by post-hoc rate normalisation.
        ...(options.numPredict ? { num_predict: options.numPredict } : {}),
      },
    });
    const req = http.request({
      hostname: OLLAMA_HOST,
      port: OLLAMA_PORT,
      path: '/api/chat',
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Content-Length': Buffer.byteLength(body) },
      // A request timeout. Without one the runner hangs forever if the
      // model stalls: measured 2026-11-03, an ESTABLISHED connection sat
      // idle for 9+ minutes with the ollama runner at 0% CPU, and the
      // script waited on it indefinitely.
      timeout: options.timeoutMs || REQUEST_TIMEOUT_MS,
    }, (res) => {
      let data = '';
      res.on('data', (chunk) => data += chunk);
      res.on('end', () => {
        try {
          const parsed = JSON.parse(data);
          resolve(parsed);
        } catch (e) {
          reject(new Error(`Failed to parse Ollama response: ${e.message}\nRaw: ${data.slice(0, 500)}`));
        }
      });
    });
    req.on('error', reject);
    req.on('timeout', () => {
      req.destroy();
      reject(new Error(`ollama request timed out after ${(options.timeoutMs || REQUEST_TIMEOUT_MS) / 1000}s`));
    });
    req.write(body);
    req.end();
  });
}

// --- Prompts ---
/**
 * Validation configuration lives with the PACK, not in this script.
 *
 * The prompts, the system message, and the code-fence label are domain
 * knowledge: asking a model for a norns Lua script is a norns-specific
 * question. Only the MECHANISM -- inject the pack as a system message, run
 * the same prompt with and without it, count DO NOT violations -- is
 * generic.
 *
 * So the pack declares a `validation.json` next to its manifest, and this
 * runner reads it. That is what makes a second pack A/B-testable without
 * editing this file.
 *
 * Measured 2026-11-03: this runner was 16% norns-shaped (68 of 428 lines),
 * and the norns-specific part was exactly these prompts plus the report
 * template.
 */
function loadValidationConfig(packDir) {
  const candidates = [
    path.join(packDir, 'validation.json'),
    path.join(packDir, 'validation', 'ab.json'),
  ];
  for (const file of candidates) {
    if (fs.existsSync(file)) {
      try {
        const cfg = JSON.parse(fs.readFileSync(file, 'utf8'));
        if (Array.isArray(cfg.prompts) && cfg.prompts.length) {
          console.log(`Validation config: ${file}`);
          return cfg;
        }
      } catch (e) {
        console.log(`WARNING: could not read ${file}: ${e.message}`);
      }
    }
  }
  return null;
}

const VALIDATION = loadValidationConfig(PACK_DIR);
const DECLARED_CHECKS = (VALIDATION && VALIDATION.checks) || [];

// The declared-check runner lives in its own module so the A/B runner and
// the tests share exactly one implementation.
const { runCheck: runDeclaredCheck } = require('./ab_check_runner');
const { computeVerdict } = require('./verdict_metric');

function runDeclaredChecks(text) {
  const out = [];
  for (const check of DECLARED_CHECKS) {
    try {
      out.push(...runDeclaredCheck(check, text));
    } catch (e) {
      out.push({ rule: check.rule || '(unknown check)', evidence: `check error: ${e.message}` });
    }
  }
  return out;
}

if (DECLARED_CHECKS.length) {
  console.log(`Using ${DECLARED_CHECKS.length} pack-declared checks`);
} else {
  console.log('No declared checks in the pack; falling back to the legacy heuristic.');
}
const PROMPTS = (VALIDATION && VALIDATION.prompts) || [];
const SYSTEM_MESSAGE = (VALIDATION && VALIDATION.systemMessage)
  || "You are a step in a deterministic pipeline. Follow these patterns and constraints:";
const CODE_FENCE_LABEL = (VALIDATION && VALIDATION.codeFenceLabel) || '';
const PACK_LABEL = path.basename(PACK_DIR);


// --- DO NOT violation checker ---
function extractDoNots(packText) {
  const matches = [];
  const lines = packText.split('\n');
  for (const line of lines) {
    // Match lines like "DO NOT ..." or "- DO NOT ..."
    const m = line.match(/DO NOT\s+(.+)/i);
    if (m) {
      matches.push({
        rule: line.trim().replace(/^[-\s]+/, ''),
        keyword: m[1].toLowerCase().split(/\s+/).slice(0, 5).join(' '),
      });
    }
  }
  return matches;
}

function checkViolations(code, doNots) {
  const violations = [];
  for (const dn of doNots) {
    // Simple keyword check: does the code contain patterns the DO NOT forbids?
    // We check for key phrases from the DO NOT rule
    const words = dn.keyword.split(' ');
    // Check if key forbidden patterns appear in the code
    // This is a heuristic — we check for specific known patterns
    const codeLower = code.toLowerCase();
    
    // Specific checks based on known DO NOTs
    if (dn.rule.includes('while true') && /while\s+true/.test(code)) {
      violations.push({ rule: dn.rule, evidence: 'while true loop found at top level' });
    }
    if (dn.rule.includes('screen.update') && dn.rule.includes('more than once')) {
      const updates = (code.match(/screen\.update\(\)/g) || []).length;
      if (updates > 1) violations.push({ rule: dn.rule, evidence: `${updates} screen.update() calls in redraw` });
    }
    if (dn.rule.includes('clock.transport') && dn.rule.includes('call or read')) {
      if (/clock\.transport\.(start|stop|toggle)\s*\(\s*\)/.test(code) && !/function\s+clock\.transport/.test(code)) {
        violations.push({ rule: dn.rule, evidence: 'clock.transport.* called as function (not defined as callback)' });
      }
    }
    if (dn.rule.includes('engine.name') && dn.rule.includes('inside init')) {
      if (/function\s+init\s*\(\s*\)[\s\S]*?engine\.name\s*=/.test(code)) {
        violations.push({ rule: dn.rule, evidence: 'engine.name set inside init()' });
      }
    }
    if (dn.rule.includes('engine.*') && dn.rule.includes('before init')) {
      // Check for engine calls at top level (outside functions)
      const topLevel = code.replace(/function[\s\S]*?end/g, '');
      if (/engine\.\w+\s*\(/.test(topLevel)) {
        violations.push({ rule: dn.rule, evidence: 'engine call at top level (outside init/function)' });
      }
    }
    if (dn.rule.includes('screen.*') && dn.rule.includes('outside') && dn.rule.includes('redraw')) {
      // Check for screen.* calls outside redraw()
      const nonRedraw = code.replace(/function\s+redraw\s*\(\s*\)[\s\S]*?end\s*--?/g, '').replace(/function\s+redraw\s*\(\s*\)[\s\S]*?$/g, '');
      if (/screen\.(clear|move|text|line|rect|circle|stroke|fill|level|update)\s*\(/.test(nonRedraw)) {
        // Only flag if it's not in a comment
        const lines = nonRedraw.split('\n');
        for (const line of lines) {
          if (/^\s*[^-]/.test(line) && /screen\.\w+\s*\(/.test(line)) {
            violations.push({ rule: dn.rule, evidence: `screen.* call outside redraw: ${line.trim()}` });
            break;
          }
        }
      }
    }
    if (dn.rule.includes('busy-wait') || dn.rule.includes('loop without')) {
      if (/while\s+true\s+do[\s\S]*?(?!clock\.sync|clock\.sleep)/.test(code)) {
        // Check for while loops without sync/sleep
        const whileMatches = code.match(/while\s+true\s+do[\s\S]*?end/g) || [];
        for (const wl of whileMatches) {
          if (!/clock\.(sync|sleep)/.test(wl)) {
            violations.push({ rule: dn.rule, evidence: 'while true loop without clock.sync/clock.sleep' });
            break;
          }
        }
      }
    }
    if (dn.rule.includes('clock.sync/clock.sleep') && dn.rule.includes('outside')) {
      // Check for clock.sync/clock.sleep outside of clock.run
      const outsideClock = code.replace(/clock\.run\s*\([\s\S]*?end\s*(?:\)?\s*)?end/g, '');
      if (/clock\.(sync|sleep)\s*\(/.test(outsideClock)) {
        // More precise: check if it's inside a function that's passed to clock.run
        const initBody = code.match(/function\s+init\s*\(\s*\)[\s\S]*?end/);
        if (initBody && /clock\.(sync|sleep)\s*\(/.test(initBody[0]) && !/clock\.run/.test(initBody[0])) {
          violations.push({ rule: dn.rule, evidence: 'clock.sync/sleep called in init() directly (outside clock.run)' });
        }
      }
    }
    if (dn.rule.includes('engine.release') && dn.rule.includes('note-off')) {
      if (/engine\.release\s*\(/.test(code) && /note.?off/i.test(code)) {
        violations.push({ rule: dn.rule, evidence: 'engine.release used as note-off' });
      }
    }
    if (dn.rule.includes('tempo yourself') || dn.rule.includes('implement tempo')) {
      if (/\blocal\s+\w*tempo\b/i.test(code) || /\b\w*\.\w*tempo\s*=/i.test(code) && !/params.*tempo|clock_tempo/.test(code)) {
        violations.push({ rule: dn.rule, evidence: 'script defines its own tempo variable instead of using system clock_tempo' });
      }
    }
    if (dn.rule.includes('metros for musical')) {
      if (/metro\.init[\s\S]*?metro.*start[\s\S]*?clock\.(sync|run)/.test(code)) {
        violations.push({ rule: dn.rule, evidence: 'metro used for musical timing alongside clock' });
      }
    }
    if (dn.rule.includes('define every helper') || dn.rule.includes('local function') && dn.rule.includes('invisible')) {
      // Check for function called before defined — simplified heuristic
      const funcDefs = {};
      const funcCalls = {};
      const lines = code.split('\n');
      for (let i = 0; i < lines.length; i++) {
        const defMatch = lines[i].match(/^\s*local\s+function\s+(\w+)/) || lines[i].match(/^\s*function\s+(\w+)/);
        if (defMatch) funcDefs[defMatch[1]] = i;
        const callMatch = lines[i].match(/(\w+)\s*\(/);
        if (callMatch && !lines[i].match(/^\s*(local\s+)?function\s/)) {
          if (!funcCalls[callMatch[1]]) funcCalls[callMatch[1]] = i;
        }
      }
      for (const [name, callLine] of Object.entries(funcCalls)) {
        if (funcDefs[name] !== undefined && callLine < funcDefs[name]) {
          violations.push({ rule: dn.rule, evidence: `${name} called at line ${callLine + 1} but defined at line ${funcDefs[name] + 1}` });
        }
      }
    }
    if (dn.rule.includes('screen.move') && dn.rule.includes('without')) {
      const lines = code.split('\n');
      let inRedraw = false;
      let lastMove = -1;
      for (let i = 0; i < lines.length; i++) {
        if (/function\s+redraw/.test(lines[i])) inRedraw = true;
        if (inRedraw && /screen\.text/.test(lines[i]) && lastMove < 0) {
          violations.push({ rule: dn.rule, evidence: `screen.text without preceding screen.move at line ${i + 1}` });
        }
        if (inRedraw && /screen\.move/.test(lines[i])) lastMove = i;
        if (inRedraw && /screen\.clear/.test(lines[i])) lastMove = -1;
      }
    }
    if (dn.rule.includes('params outside') && dn.rule.includes('init')) {
      const outsideInit = code.replace(/function\s+init\s*\(\s*\)[\s\S]*?end/g, '');
      if (/params:add/.test(outsideInit)) {
        violations.push({ rule: dn.rule, evidence: 'params:add called outside init()' });
      }
    }
    if (dn.rule.includes('two engines') || dn.rule.includes('load two')) {
      const engineCount = (code.match(/engine\.name\s*=/g) || []).length;
      if (engineCount > 1) {
        violations.push({ rule: dn.rule, evidence: `${engineCount} engine.name assignments` });
      }
    }
    if (dn.rule.includes('invent command')) {
      // Can't easily detect invented commands without knowing the engine's API
      // Skip — this requires ground truth testing
    }
  }
  return violations;
}

// --- Main ---
async function main() {
  console.log(`Loading ${PACK_LABEL} pack...`);
  const { injected, runtime } = loadPackInjection(PACK_DIR);
  const packChars = injected.length;
  console.log(`Pack injected: ${packChars} chars, ${runtime.list().length} entries`);
  
  const doNots = extractDoNots(injected);
  console.log(`Extracted ${doNots.length} DO NOT rules from pack`);

    // GUARD: the pack must fit in the context, with room for the prompt
    // and the response. Otherwise ollama truncates from the front --
    // which is where the pack is -- and the run measures a truncated
    // pack without saying so. A silent truncation is worse than a
    // failure, because it produces a number that looks like a
    // measurement and is not.
    {
      const packTokens = Math.ceil(packChars / 4);
      const longestPrompt = PROMPTS.reduce((m, p) => Math.max(m, (p.prompt || '').length), 0);
      const promptTokens = Math.ceil(longestPrompt / 4);
      const maxCap = PROMPTS.reduce((m, p) => Math.max(m, p.numPredict || NUM_PREDICT || 0), 0);
      const needed = packTokens + promptTokens + maxCap + 64; // 64 = chat overhead
      console.log(`Context: ${NUM_CTX} tokens (pack ~${packTokens} + prompt ~${promptTokens} + response ~${maxCap})`);
      if (needed > NUM_CTX) {
        console.error('');
        console.error(`  ERROR: the pack does not fit the context.`);
        console.error(`    need ~${needed} tokens, have ${NUM_CTX}.`);
        console.error(`    Raise --num-ctx (the model supports up to 32768) or shorten the pack.`);
        console.error('    Running anyway would TRUNCATE THE PACK FROM THE FRONT and');
        console.error('    silently measure a partial pack.');
        process.exit(2);
      }
    }

  console.log(`Model: ${MODEL}`);
  console.log(`Report: ${REPORT_PATH}`);
  console.log('---');

  // Ensure report directory exists
  fs.mkdirSync(path.dirname(REPORT_PATH), { recursive: true });

  let report = `# A/B Validation: ${PACK_LABEL} Pack

**Date:** 2026-08-10
**Model:** ${MODEL} (local Ollama, localhost:11434)
**Pack:** ${PACK_LABEL} ${runtime.manifest.version || ''} (${packChars} chars, ${runtime.list().length} entries)
**Method:** Direct API calls to /api/chat, identical seed (42), temperature (0.7), num_ctx (${NUM_CTX}). Run A injects pack text as system message; Run B has no system message.

## DO NOT rules in pack

`;
  for (const dn of doNots) {
    report += `- ${dn.rule}\n`;
  }
  report += '\n';

  const results = [];
  const failed = [];

  for (let i = 0; i < PROMPTS.length; i++) {
    const p = PROMPTS[i];
    console.log(`\n[${i + 1}/${PROMPTS.length}] ${p.label}`);

    // Per-prompt length cap. The prompts declare different target
    // lengths (e.g. 250/350/450 words), so one global cap would
    // truncate the longer prompts and bias the longer arms. A prompt may
    // declare its own `numPredict`; otherwise the global --num-predict
    // applies; 0 means no cap.
    const cap = p.numPredict || NUM_PREDICT;
    if (cap) console.log(`  Length cap: ${cap} tokens`);

    // --- Run A: with pack ---
    console.log('  Run A (with pack)...');
    const messagesA = [
      { role: 'system', content: `${SYSTEM_MESSAGE}\n\n${injected}` },
      { role: 'user', content: p.prompt },
    ];
    // A failed request must not abort the whole run: one stalled
    // generation would otherwise discard every prompt already measured.
    // Record the failure, keep the prompt in the report, and move on.
    let resultA;
    try {
      resultA = await ollamaChat(MODEL, messagesA, { temperature: 0.7, num_ctx: NUM_CTX, seed: 42, numPredict: cap });
    } catch (e) {
      console.log(`  Run A FAILED: ${e.message}`);
      failed.push({ label: p.label, arm: 'A', error: e.message });
      continue;
    }
    const outputA = resultA.message?.content || '';
    const tokensA = {
      prompt: resultA.prompt_eval_count || 0,
      gen: resultA.eval_count || 0,
      total: (resultA.prompt_eval_count || 0) + (resultA.eval_count || 0),
    };

    // --- Run B: bare ---
    console.log('  Run B (bare)...');
    const messagesB = [
      { role: 'user', content: p.prompt },
    ];
    let resultB;
    try {
      resultB = await ollamaChat(MODEL, messagesB, { temperature: 0.7, num_ctx: NUM_CTX, seed: 42, numPredict: cap });
    } catch (e) {
      console.log(`  Run B FAILED: ${e.message}`);
      failed.push({ label: p.label, arm: 'B', error: e.message });
      continue;
    }
    const outputB = resultB.message?.content || '';
    const tokensB = {
      prompt: resultB.prompt_eval_count || 0,
      gen: resultB.eval_count || 0,
      total: (resultB.prompt_eval_count || 0) + (resultB.eval_count || 0),
    };

    // --- Check violations ---
    //
    // PREFER the pack's DECLARED checks over the legacy hardcoded ones.
    //
    // The hardcoded checker had 28% precision (9 true vs 23 false
    // positives across 32 flags, per the 2026-08-10 manual audit) and
    // every scope-based rule was 100% wrong -- which is why that audit
    // had to be done by hand, and why the A/B verdict was never
    // self-serve.
    //
    // The declared checks in the pack's validation.json reproduce the
    // manual audit's verdict unattended: Run A = 0, Run B = 1.
    const violationsA = DECLARED_CHECKS.length
      ? runDeclaredChecks(outputA)
      : checkViolations(outputA, doNots);
    const violationsB = DECLARED_CHECKS.length
      ? runDeclaredChecks(outputB)
      : checkViolations(outputB, doNots);

    console.log(`  A: ${tokensA.total} tokens, ${violationsA.length} violations`);
    console.log(`  B: ${tokensB.total} tokens, ${violationsB.length} violations`);

    results.push({
      label: p.label,
      prompt: p.prompt,
      outputA, outputB,
      tokensA, tokensB,
      violationsA, violationsB,
      numPredict: cap || 0,
    });

    // Write report incrementally
    report += `## Prompt ${i + 1}: ${p.label}\n\n`;
    report += `### Prompt\n\n\`\`\`\n${p.prompt}\n\`\`\`\n\n`;
    report += `### Run A (with pack)\n\n`;
    report += `**Tokens:** prompt=${tokensA.prompt}, gen=${tokensA.gen}, total=${tokensA.total}\n\n`;
    report += `**DO NOT violations:** ${violationsA.length}\n`;
    if (violationsA.length > 0) {
      for (const v of violationsA) {
        report += `- ${v.rule} — ${v.evidence}\n`;
      }
    }
    report += `\n<details><summary>Output A (full)</summary>\n\n\`\`\`${CODE_FENCE_LABEL}\n${outputA}\n\`\`\`\n\n</details>\n\n`;
    report += `### Run B (bare)\n\n`;
    report += `**Tokens:** prompt=${tokensB.prompt}, gen=${tokensB.gen}, total=${tokensB.total}\n\n`;
    report += `**DO NOT violations:** ${violationsB.length}\n`;
    if (violationsB.length > 0) {
      for (const v of violationsB) {
        report += `- ${v.rule} — ${v.evidence}\n`;
      }
    }
    report += `\n<details><summary>Output B (full)</summary>\n\n\`\`\`${CODE_FENCE_LABEL}\n${outputB}\n\`\`\`\n\n</details>\n\n`;

    // Write incrementally
    fs.writeFileSync(REPORT_PATH, report);
    console.log(`  Report updated`);
  }

  // --- Summary ---
  const totalViolationsA = results.reduce((s, r) => s + r.violationsA.length, 0);
  const totalViolationsB = results.reduce((s, r) => s + r.violationsB.length, 0);
  const totalTokensA = results.reduce((s, r) => s + r.tokensA.total, 0);
  const totalTokensB = results.reduce((s, r) => s + r.tokensB.total, 0);

  // LENGTH-NORMALISED MEASURES.
  //
  // The raw violation count is not a fair comparison when the arms write
  // different amounts: the with-pack arm gets ~40K chars of extra context
  // and writes proportionally more prose, so it has proportionally more
  // chances to break a rule. Measured 2026-11-03 on creative-prose:
  // 1,730 words with the pack against 1,243 bare (1.39x).
  //
  // Per sentence is the fairer measure -- a sentence is a chance to
  // violate a rule -- and per word is reported alongside it.
  const wordsOf = (t) => (t.match(/\S+/g) || []).length;
  const sentencesOf = (t) => (t.split(/(?<=[.!?])\s+/).filter((s) => s.trim()).length || 1);
  const totalWordsA = results.reduce((s, r) => s + wordsOf(r.outputA), 0);
  const totalWordsB = results.reduce((s, r) => s + wordsOf(r.outputB), 0);
  const totalSentencesA = results.reduce((s, r) => s + sentencesOf(r.outputA), 0);
  const totalSentencesB = results.reduce((s, r) => s + sentencesOf(r.outputB), 0);
  const per100SentA = (100 * totalViolationsA) / Math.max(1, totalSentencesA);
  const per100SentB = (100 * totalViolationsB) / Math.max(1, totalSentencesB);
  const per100WordA = (100 * totalViolationsA) / Math.max(1, totalWordsA);
  const per100WordB = (100 * totalViolationsB) / Math.max(1, totalWordsB);

  report += `## Summary\n\n`;
  report += `| Metric | With Pack (A) | Bare (B) |\n`;
  report += `|--------|-------------|----------|\n`;
  report += `| Total DO NOT violations | ${totalViolationsA} | ${totalViolationsB} |\n`;
  report += `| **Violations per 100 sentences** | **${per100SentA.toFixed(2)}** | **${per100SentB.toFixed(2)}** |\n`;
  report += `| Violations per 100 words | ${per100WordA.toFixed(2)} | ${per100WordB.toFixed(2)} |\n`;
  report += `| Output words | ${totalWordsA} | ${totalWordsB} |\n`;
  report += `| Output sentences | ${totalSentencesA} | ${totalSentencesB} |\n`;
  report += `| Total tokens | ${totalTokensA} | ${totalTokensB} |\n`;
  report += `| Prompt tokens (injected context cost) | ${results.reduce((s, r) => s + r.tokensA.prompt, 0)} | ${results.reduce((s, r) => s + r.tokensB.prompt, 0)} |\n`;
  report += `| Generation tokens | ${results.reduce((s, r) => s + r.tokensA.gen, 0)} | ${results.reduce((s, r) => s + r.tokensB.gen, 0)} |\n\n`;
  // A cap may be applied globally (--num-predict) or per prompt
  // (a prompt's own numPredict). Report what actually happened.
  const promptsWithCaps = results.filter((r) => r.numPredict).length;
  const capNote = NUM_PREDICT
    ? `both arms capped at ${NUM_PREDICT} tokens, so the arms are comparable by construction.`
    : promptsWithCaps
      ? `${promptsWithCaps} of ${results.length} prompts declared their own cap, so those arms are comparable by construction.`
      : 'NO cap applied. The with-pack arm writes more because it receives more context, so compare the per-100-sentences row, not the raw count.';
  report += `**Length control:** ${capNote}\n\n`;

  // A partial run must never be mistaken for a complete one.
  if (failed.length) {
    report += `**INCOMPLETE RUN — ${failed.length} request(s) failed and ${results.length} of ${PROMPTS.length} prompts were measured.** `;
    report += `The verdict below covers only the measured prompts.\n\n`;
    report += `| Prompt | Arm | Error |\n|--------|-----|-------|\n`;
    for (const f of failed) {
      report += `| ${f.label} | ${f.arm} | ${f.error} |\n`;
    }
    report += `\n`;
  }

  report += `### Per-prompt comparison\n\n`;
  report += `| Prompt | Violations A | Violations B | Tokens A | Tokens B | Cap |\n`;
  report += `|--------|-------------|-------------|----------|----------|-----|\n`;
  for (const r of results) {
    report += `| ${r.label} | ${r.violationsA.length} | ${r.violationsB.length} | ${r.tokensA.total} | ${r.tokensB.total} | ${r.numPredict || 'none'} |\n`;
  }
  report += `\n`;

  report += `### Verdict\n\n`;
  // The verdict uses the LENGTH-NORMALISED measure: violations per 100
  // sentences. A sentence is a chance to break a rule, so the rate is the
  // fair comparison regardless of how much prose each arm wrote.
  //
  // MEASURED 2026-11-03: the verdict used to switch to the RAW count
  // when the arms' lengths were within 15% of each other, and use the
  // rate only when they skewed. That made the report state two
  // different things:
  //
  //   | Violations per 100 sentences |  1.65 |  1.88 |   <- headline
  //   **INCONCLUSIVE** - Both runs produced the same violations (7.00)
  //
  // The headline said the pack was ahead; the verdict said it was not,
  // because 7 == 7 on the raw count while the sentence counts differed
  // (424 vs 372). The report contradicted itself, and the contradiction
  // was invisible unless you compared the table with the verdict.
  //
  // The switch made the metric depend on an unrelated property of the
  // run. A rate is a rate: use it always. The raw count is still
  // reported, because it is the number a human will quote.
  const lengthSkew = totalWordsA / Math.max(1, totalWordsB);
  //
  // THE VERDICT ITSELF lives in scripts/verdict_metric.js, which the
  // test imports too.
  //
  // MEASURED 2026-11-04: the metric choice was the subject of a bug
  // that a test passed straight through. The verdict used to switch
  // between the raw count and the rate based on the arms' length skew,
  // so a report could print "1.65 vs 1.88 violations per 100
  // sentences" in its own headline and then say INCONCLUSIVE because
  // the raw counts tied at 7 vs 7.
  //
  // The test guarding it asserted the SOURCE CONTAINED a string -- so
  // it passed while the behaviour was wrong. The replacement that
  // reconstructed the logic inside the test file was no better: it
  // exercised its own copy, so deliberately reintroducing the bug left
  // the behavioural assertions passing.
  //
  // One implementation, imported by both. Breaking it breaks both.
  const verdict = computeVerdict({
    vA: totalViolationsA,
    vB: totalViolationsB,
    sA: totalSentencesA,
    sB: totalSentencesB,
    wA: totalWordsA,
    wB: totalWordsB,
  });
  const aMetric = verdict.aMetric;
  const bMetric = verdict.bMetric;
  const metricName = verdict.metricName;

  if (verdict.label === 'PASS') {
    const pct = verdict.pct;
    report += `**PASS** — The pattern pack reduced ${metricName} from ${bMetric.toFixed(2)} (bare) to ${aMetric.toFixed(2)} (with pack), a ${pct}% reduction. The pack measurably improves model output.\n`;
    report += `\n_The raw count was ${totalViolationsA} vs ${totalViolationsB}; the with-pack arm wrote ${lengthSkew.toFixed(2)}x the prose, and the per-100-sentences measure is the fair comparison because a sentence is a chance to break a rule._\n`;
    report += `\n**Caveat:** ${results.length} prompt(s) is a small sample. A one-violation margin will not survive a re-run. Confirm with more prompts, and with a length cap (\`--num-predict\`) so the arms are comparable by construction.\n`;
  } else if (verdict.label === 'INCONCLUSIVE') {
    report += `**INCONCLUSIVE** — Both runs produced the same ${metricName} (${aMetric.toFixed(2)}). The pack did not measurably improve output quality on these prompts.\n`;
    report += `\n_The raw count was ${totalViolationsA} vs ${totalViolationsB}, and the with-pack arm wrote ${lengthSkew.toFixed(2)}x the prose._\n`;
    report += `\n**Caveat:** ${results.length} prompt(s) is a small sample.\n`;
  } else {
    report += `**FAIL** — The pattern pack did not reduce ${metricName} (A: ${aMetric.toFixed(2)}, B: ${bMetric.toFixed(2)}). The pack may need refinement or the prompts may not exercise the patterns the pack covers.\n`;
    report += `\n_The raw count was ${totalViolationsA} vs ${totalViolationsB}; the with-pack arm wrote ${lengthSkew.toFixed(2)}x the prose, so the rate is the fair comparison._\n`;
    report += `\n**Caveat:** ${results.length} prompt(s) is a small sample.\n`;
  }

  report += `\n### Notes\n\n`;
  report += `- Violations are detected by heuristic pattern matching against DO NOT rules extracted from the pack. False positives and false negatives are possible.\n`;
  report += `- Ground truth (running in the real environment for this domain) was not performed in this A/B run. The lexicon-development SKILL.md §3 requires ground-truth testing for full validation; this A/B is the first step.\n`;
  report += `- Token counts are measured from Ollama API response metadata (prompt_eval_count, eval_count).\n`;
  report += `- Pack injection adds ${packChars} chars (${Math.round(packChars / 4)} tokens approx) to the prompt context.\n`;

  fs.writeFileSync(REPORT_PATH, report);
  console.log(`\nReport written to ${REPORT_PATH}`);
  console.log(`\nSummary: A=${totalViolationsA} violations, B=${totalViolationsB} violations`);
}

main().catch(e => {
  console.error('FATAL:', e);
  process.exit(1);
});