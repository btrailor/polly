#!/usr/bin/env node
'use strict';

/**
 * scan-do-not-violations.js (v2 — recurrence-aware)
 *
 * Scans specialist session transcripts (.jsonl files) for code that violates
 * DO NOT rules from injected skills. Appends detected violations to the agent's
 * lexicon-inbox.md under "Auto-extracted candidates".
 *
 * Usage:
 *   node scripts/scan-do-not-violations.js \
 *     --skills <skills-dir> \
 *     --sessions <sessions-dir> \
 *     --inbox <inbox-path> \
 *     [--dry-run] [--verbose]
 *
 * Output format (v2):
 *   date | skill | detection | suggested DO NOT / correction | confidence | recurrence | source | status
 *
 * Recurrence: when the same DO NOT pattern is violated in a new session,
 * increment the recurrence count on the existing entry rather than duplicating.
 * The recurrence summary table at the bottom of the inbox is regenerated after each run.
 *
 * Signal spec: projects/syntaxis/reports/auto-extraction-signals.md
 */

const fs = require('fs');
const path = require('path');
const os = require('os');

// ── Argument parsing ──────────────────────────────────────────────────────

function parseArgs(argv) {
  const args = { dryRun: false, verbose: false };
  for (let i = 2; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--skills') args.skills = argv[++i];
    else if (a === '--sessions') args.sessions = argv[++i];
    else if (a === '--inbox') args.inbox = argv[++i];
    else if (a === '--dry-run') args.dryRun = true;
    else if (a === '--verbose') args.verbose = true;
    else if (a === '--help' || a === '-h') {
      console.error(
        'Usage: node scan-do-not-violations.js --skills <dir> --sessions <dir> --inbox <path> [--dry-run] [--verbose]'
      );
      process.exit(0);
    } else {
      console.error(`Unknown argument: ${a}`);
      process.exit(1);
    }
  }
  for (const req of ['skills', 'sessions', 'inbox']) {
    if (!args[req]) {
      console.error(`Missing required argument: --${req}`);
      process.exit(1);
    }
  }
  return args;
}

function expandHome(p) {
  if (p && p.startsWith('~')) return path.join(os.homedir(), p.slice(1));
  return p;
}

// ── Skill DO NOT rule extraction ─────────────────────────────────────────

/**
 * Parse a SKILL.md file and extract DO NOT rules from the ## DO NOT section.
 * Returns an array of { skillName, ruleText } objects.
 */
function extractDoNotRulesFromSkill(skillDirPath) {
  const skillMdPath = path.join(skillDirPath, 'SKILL.md');
  if (!fs.existsSync(skillMdPath)) return [];

  const body = fs.readFileSync(skillMdPath, 'utf8');
  const skillName = path.basename(skillDirPath);
  const rules = [];
  const lines = body.split('\n');
  let inDoNotSection = false;

  for (const line of lines) {
    const trimmed = line.trim();

    // Detect ## DO NOT heading
    if (/^##\s*DO\s*NOT/i.test(line)) {
      inDoNotSection = true;
      continue;
    }

    // Exit DO NOT section on next ## heading
    if (inDoNotSection && /^##\s/.test(line) && !/DO\s*NOT/i.test(line)) {
      inDoNotSection = false;
      continue;
    }

    if (inDoNotSection) {
      // Match "- DO NOT ..." bullets
      const match = trimmed.match(/^(?:-\s*)?DO\s*NOT\s+(.+)$/i);
      if (match) {
        rules.push({ skillName, ruleText: match[1].trim() });
      }
    }
  }

  return rules;
}

/**
 * Load all DO NOT rules from all skill directories.
 */
function loadAllDoNotRules(skillsDir) {
  const absSkillsDir = expandHome(skillsDir);
  if (!fs.existsSync(absSkillsDir)) {
    console.error(`Skills directory not found: ${absSkillsDir}`);
    process.exit(1);
  }

  const allRules = [];
  const entries = fs.readdirSync(absSkillsDir, { withFileTypes: true });

  for (const entry of entries) {
    if (!entry.isDirectory()) continue;
    const skillPath = path.join(absSkillsDir, entry.name);
    const rules = extractDoNotRulesFromSkill(skillPath);
    if (rules.length > 0) {
      for (const r of rules) {
        allRules.push(r);
      }
    }
  }

  return allRules;
}

// ── Transcript parsing ────────────────────────────────────────────────────

function readTranscript(transcriptPath) {
  const raw = fs.readFileSync(transcriptPath, 'utf8');
  const lines = raw.split('\n').filter(Boolean);
  const messages = [];
  const sessionId = path.basename(transcriptPath, '.jsonl');

  for (const line of lines) {
    let obj;
    try {
      obj = JSON.parse(line);
    } catch {
      continue;
    }
    if (obj.type === 'message' && obj.message) {
      messages.push({
        role: obj.message.role,
        content: obj.message.content,
        timestamp: obj.timestamp,
        id: obj.id,
      });
    }
  }

  return { messages, sessionId };
}

function findTranscripts(sessionsDir) {
  const absDir = expandHome(sessionsDir);
  if (!fs.existsSync(absDir)) {
    console.error(`Sessions directory not found: ${absDir}`);
    process.exit(1);
  }

  const files = fs
    .readdirSync(absDir)
    .filter((f) => f.endsWith('.jsonl') && !f.includes('trajectory'))
    .map((f) => path.join(absDir, f))
    .sort();

  return files;
}

function extractTextFromContent(content) {
  if (typeof content === 'string') return content;
  if (Array.isArray(content)) {
    return content
      .filter((c) => c.type === 'text' && c.text)
      .map((c) => c.text)
      .join('\n');
  }
  return '';
}

// ── Code block extraction ────────────────────────────────────────────────

function extractCodeBlocks(text) {
  const blocks = [];
  const fenceRe = /```(?:lua)?\n([\s\S]*?)```/g;
  let m;
  while ((m = fenceRe.exec(text)) !== null) {
    blocks.push(m[1]);
  }
  if (blocks.length === 0) {
    const trimmed = text.trim();
    if (
      trimmed.startsWith('--') ||
      trimmed.startsWith('local ') ||
      trimmed.startsWith('function ')
    ) {
      blocks.push(trimmed);
    }
  }
  return blocks;
}

// ── Scope tracker ─────────────────────────────────────────────────────────

function analyzeScope(code) {
  const lines = code.split('\n');
  const contexts = [];
  const stack = [];
  const functionDefs = {};
  const localFunctionDefs = {};

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    const trimmed = line.trim();

    const funcMatch = trimmed.match(/^(?:local\s+)?function\s+([a-zA-Z_][a-zA-Z0-9_.]*)\s*\(?/);
    const clockRunMatch = trimmed.match(/clock\.run\s*\(\s*function\s*\(?/);
    const anonFunc = trimmed.match(/=\s*function\s*\(?/);

    let pushedSomething = false;

    if (funcMatch) {
      const funcName = funcMatch[1];
      const isLocal = /^local\s+function/.test(trimmed);
      const isRedraw = funcName === 'redraw';
      const isInit = funcName === 'init';
      const isTransport = funcName.startsWith('clock.transport.');

      if (isLocal) localFunctionDefs[funcName] = i;
      functionDefs[funcName] = i;

      stack.push({
        name: funcName,
        type: isRedraw
          ? 'redraw'
          : isInit
            ? 'init'
            : isTransport
              ? 'transport'
              : 'function',
        isLocal,
        defLine: i,
      });
      pushedSomething = true;
    } else if (clockRunMatch) {
      stack.push({ name: null, type: 'clock_run', defLine: i });
      pushedSomething = true;
    } else if (anonFunc) {
      stack.push({ name: null, type: 'anon', defLine: i });
      pushedSomething = true;
    }

    const depth = stack.length;
    const inRedraw = stack.some((s) => s.type === 'redraw');
    const inInit = stack.some((s) => s.type === 'init');
    const inClockRun = stack.some((s) => s.type === 'clock_run');
    const inTransportDef = stack.some((s) => s.type === 'transport');

    contexts.push({
      line: i,
      text: trimmed,
      depth,
      inRedraw,
      inInit,
      inClockRun,
      inTransportDef,
      funcStack: stack.map((s) => s.name).filter(Boolean),
    });

    if (!pushedSomething) {
      if (/^end[\s,)\];]*$/.test(trimmed) || /^end\s*$/.test(trimmed)) {
        if (stack.length > 0) stack.pop();
      }
    }
  }

  return { contexts, functionDefs, localFunctionDefs, lines };
}

// ── Rule matchers ─────────────────────────────────────────────────────────

function buildMatcher(skillName, ruleText) {
  const r = ruleText.toLowerCase();

  // ── norns-script-lifecycle ─────────────────────────────────

  if (r.includes('while true') && r.includes('top level')) {
    return (code, scope) => {
      const matches = [];
      for (const ctx of scope.contexts) {
        if (ctx.depth === 0 && /while\s+true/.test(ctx.text)) {
          matches.push({ line: ctx.line, snippet: ctx.text, ruleText });
        }
      }
      return matches;
    };
  }

  if (r.includes('screen') && r.includes('outside') && r.includes('redraw')) {
    return (code, scope) => {
      const matches = [];
      for (const ctx of scope.contexts) {
        if (/screen\./.test(ctx.text) && !ctx.inRedraw && ctx.depth === 0) {
          matches.push({ line: ctx.line, snippet: ctx.text, ruleText });
        }
      }
      return matches;
    };
  }

  if (r.includes('screen.update') && (r.includes('forget') || r.includes('#1'))) {
    return (code, scope) => {
      const matches = [];
      let hasUpdate = false;
      for (const ctx of scope.contexts) {
        if (/screen\.update\s*\(/.test(ctx.text) && ctx.inRedraw) {
          hasUpdate = true;
        }
      }
      if (!hasUpdate) {
        for (const ctx of scope.contexts) {
          if (ctx.text.startsWith('function redraw')) {
            matches.push({
              line: ctx.line,
              snippet: ctx.text,
              ruleText,
              extra: 'redraw() has no screen.update() call',
            });
          }
        }
      }
      return matches;
    };
  }

  if (r.includes('block') && r.includes('enc') && r.includes('key')) {
    return (code, scope) => {
      const matches = [];
      for (const ctx of scope.contexts) {
        if (
          (ctx.funcStack.includes('enc') || ctx.funcStack.includes('key')) &&
          /(clock\.sleep|os\.execute|os\.time)/.test(ctx.text)
        ) {
          matches.push({ line: ctx.line, snippet: ctx.text, ruleText });
        }
      }
      return matches;
    };
  }

  if (r.includes('os.execute') && r.includes('os.time') && r.includes('timing')) {
    return (code, scope) => {
      const matches = [];
      for (const ctx of scope.contexts) {
        if (/os\.(execute|time)\s*\(/.test(ctx.text)) {
          matches.push({ line: ctx.line, snippet: ctx.text, ruleText });
        }
      }
      return matches;
    };
  }

  if (
    r.includes('call a function above where it is defined') ||
    r.includes('define every helper above')
  ) {
    return (code, scope) => {
      const matches = [];
      for (const [name, defLine] of Object.entries(scope.localFunctionDefs)) {
        for (let i = 0; i < defLine; i++) {
          const callRe = new RegExp(`\\b${name}\\s*\\(`);
          if (callRe.test(scope.lines[i])) {
            matches.push({
              line: i,
              snippet: scope.lines[i].trim(),
              ruleText,
              extra: `local function '${name}' called at line ${i + 1} but defined at line ${defLine + 1}`,
            });
          }
        }
      }
      return matches;
    };
  }

  // ── norns-params ───────────────────────────────────────────

  if (r.includes('declare params outside') && r.includes('init')) {
    return (code, scope) => {
      const matches = [];
      for (const ctx of scope.contexts) {
        if (/params\s*:\s*add/.test(ctx.text) && !ctx.inInit) {
          matches.push({ line: ctx.line, snippet: ctx.text, ruleText });
        }
      }
      return matches;
    };
  }

  if (r.includes('mismatch') && r.includes('add_group')) {
    return (code, scope) => {
      const matches = [];
      for (const ctx of scope.contexts) {
        if (/params\s*:\s*add_group/.test(ctx.text)) {
          matches.push({ line: ctx.line, snippet: ctx.text, ruleText });
        }
      }
      return matches;
    };
  }

  if (r.includes('store tweakable settings in plain globals')) {
    return () => [];
  }

  if (r.includes('engine.*') && r.includes('from redraw or enc')) {
    return (code, scope) => {
      const matches = [];
      for (const ctx of scope.contexts) {
        if (
          /engine\.\w+\s*\(/.test(ctx.text) &&
          (ctx.inRedraw || ctx.funcStack.includes('enc'))
        ) {
          matches.push({ line: ctx.line, snippet: ctx.text, ruleText });
        }
      }
      return matches;
    };
  }

  // ── norns-engine-interface ─────────────────────────────────

  if (r.includes('engine.name') && r.includes('inside init')) {
    return (code, scope) => {
      const matches = [];
      for (const ctx of scope.contexts) {
        if (/engine\.name\s*=/.test(ctx.text) && ctx.inInit) {
          matches.push({ line: ctx.line, snippet: ctx.text, ruleText });
        }
      }
      return matches;
    };
  }

  if (r.includes('engine commands before init')) {
    return (code, scope) => {
      const matches = [];
      for (const ctx of scope.contexts) {
        if (
          ctx.depth === 0 &&
          /engine\.\w+\s*\(/.test(ctx.text) &&
          !ctx.inInit
        ) {
          matches.push({ line: ctx.line, snippet: ctx.text, ruleText });
        }
      }
      return matches;
    };
  }

  if (r.includes('invent command names') && r.includes('engine.list_commands')) {
    return () => [];
  }

  if (r.includes('load two engines')) {
    return (code, scope) => {
      const matches = [];
      let count = 0;
      for (const ctx of scope.contexts) {
        if (/engine\.name\s*=/.test(ctx.text)) {
          count++;
          if (count > 1) {
            matches.push({ line: ctx.line, snippet: ctx.text, ruleText });
          }
        }
      }
      return matches;
    };
  }

  if (r.includes('poll faster than needed')) {
    return () => [];
  }

  if (r.includes('engine.release') && r.includes('note-off')) {
    return (code, scope) => {
      const matches = [];
      for (const ctx of scope.contexts) {
        if (!/engine\.release\s*\(/.test(ctx.text)) continue;

        if (/action\s*=\s*function/.test(ctx.text)) continue;

        let inParamsAdd = false;
        for (let j = ctx.line - 1; j >= Math.max(0, ctx.line - 10); j--) {
          const prevLine = scope.lines[j] || '';
          if (/params\s*:\s*add/.test(prevLine)) {
            inParamsAdd = true;
            break;
          }
          if (prevLine.trim() === '' && j < ctx.line - 2) break;
        }
        if (inParamsAdd) continue;

        matches.push({ line: ctx.line, snippet: ctx.text, ruleText });
      }
      return matches;
    };
  }

  // ── norns-screen ────────────────────────────────────────────

  if (r.includes('draw outside') && r.includes('redraw')) {
    return (code, scope) => {
      const matches = [];
      for (const ctx of scope.contexts) {
        if (
          /screen\.(clear|move|line|rect|circle|text|text_center|text_right|level|stroke|fill|close|update)\s*\(/.test(
            ctx.text
          ) &&
          !ctx.inRedraw
        ) {
          matches.push({ line: ctx.line, snippet: ctx.text, ruleText });
        }
      }
      return matches;
    };
  }

  if (r.includes('screen.update') && (r.includes('more than once') || r.includes('mid-path'))) {
    return (code, scope) => {
      const matches = [];
      let updateCount = 0;
      for (const ctx of scope.contexts) {
        if (/screen\.update\s*\(/.test(ctx.text) && ctx.inRedraw) {
          updateCount++;
          if (updateCount > 1) {
            matches.push({ line: ctx.line, snippet: ctx.text, ruleText });
          }
        }
      }
      return matches;
    };
  }

  if (r.includes('draw text without') && r.includes('screen.move')) {
    return (code, scope) => {
      const matches = [];
      let lastMoveLine = -1;
      for (const ctx of scope.contexts) {
        if (/screen\.move\s*\(/.test(ctx.text)) {
          lastMoveLine = ctx.line;
        }
        if (
          /screen\.text/.test(ctx.text) &&
          !/screen\.move/.test(ctx.text)
        ) {
          if (lastMoveLine < 0 || ctx.line - lastMoveLine > 5) {
            matches.push({ line: ctx.line, snippet: ctx.text, ruleText });
          }
        }
      }
      return matches;
    };
  }

  if (r.includes('expect shapes without') && r.includes('stroke')) {
    return (code, scope) => {
      const matches = [];
      for (const ctx of scope.contexts) {
        if (/screen\.(line|rect|circle)\s*\(/.test(ctx.text)) {
          let hasStrokeOrFill = false;
          for (
            let j = ctx.line;
            j < Math.min(ctx.line + 5, scope.contexts.length);
            j++
          ) {
            if (/screen\.(stroke|fill)\s*\(/.test(scope.contexts[j].text)) {
              hasStrokeOrFill = true;
              break;
            }
          }
          if (!hasStrokeOrFill) {
            matches.push({ line: ctx.line, snippet: ctx.text, ruleText });
          }
        }
      }
      return matches;
    };
  }

  if (r.includes('exceed level 15') || r.includes('fractional levels')) {
    return (code, scope) => {
      const matches = [];
      for (const ctx of scope.contexts) {
        const m = ctx.text.match(/screen\.level\s*\(\s*(\d+(?:\.\d+)?)\s*\)/);
        if (m) {
          const val = parseFloat(m[1]);
          if (val > 15 || val % 1 !== 0) {
            matches.push({ line: ctx.line, snippet: ctx.text, ruleText });
          }
        }
      }
      return matches;
    };
  }

  // ── norns-clock ─────────────────────────────────────────────

  if (
    r.includes('clock.sync') &&
    r.includes('clock.sleep') &&
    r.includes('outside')
  ) {
    return (code, scope) => {
      const matches = [];
      for (const ctx of scope.contexts) {
        if (
          /(clock\.sync|clock\.sleep)\s*\(/.test(ctx.text) &&
          !ctx.inClockRun
        ) {
          if (
            ctx.depth === 0 ||
            ctx.funcStack.some(
              (f) => f === 'init' || f === 'redraw' || f === 'enc' || f === 'key'
            )
          ) {
            matches.push({ line: ctx.line, snippet: ctx.text, ruleText });
          }
        }
      }
      return matches;
    };
  }

  if (
    r.includes('busy-wait') ||
    (r.includes('loop without') && r.includes('sync') && r.includes('sleep'))
  ) {
    return (code, scope) => {
      const matches = [];
      for (const ctx of scope.contexts) {
        if (/while\s+true/.test(ctx.text) && !/clock\.(sync|sleep)/.test(ctx.text)) {
          let hasSync = false;
          for (
            let j = ctx.line;
            j < Math.min(ctx.line + 10, scope.contexts.length);
            j++
          ) {
            if (/clock\.(sync|sleep)/.test(scope.contexts[j].text)) {
              hasSync = true;
              break;
            }
          }
          if (!hasSync) {
            matches.push({ line: ctx.line, snippet: ctx.text, ruleText });
          }
        }
      }
      return matches;
    };
  }

  if (r.includes('implement tempo yourself')) {
    return (code, scope) => {
      const matches = [];
      for (const ctx of scope.contexts) {
        if (/bpm\s*=\s*\d/.test(ctx.text) || /local\s+bpm/.test(ctx.text)) {
          matches.push({ line: ctx.line, snippet: ctx.text, ruleText });
        }
      }
      return matches;
    };
  }

  if (r.includes('metros for musical timing')) {
    return (code, scope) => {
      const matches = [];
      for (const ctx of scope.contexts) {
        if (
          /metro.*start/.test(ctx.text) &&
          /note|engine\.hz|freq/.test(
            scope.lines.slice(ctx.line, ctx.line + 5).join(' ')
          )
        ) {
          matches.push({ line: ctx.line, snippet: ctx.text, ruleText });
        }
      }
      return matches;
    };
  }

  if (r.includes('clock.transport') && (r.includes('call or read') || r.includes('yourself'))) {
    return (code, scope) => {
      const matches = [];
      for (const ctx of scope.contexts) {
        if (/function\s+clock\.transport\./.test(ctx.text)) continue;

        if (
          /clock\.transport\.(start|stop)\s*\(/.test(ctx.text) &&
          !/function/.test(ctx.text)
        ) {
          matches.push({ line: ctx.line, snippet: ctx.text, ruleText });
        }

        if (
          /clock\.transport\.\w+/.test(ctx.text) &&
          !/clock\.transport\.(start|stop)\s*\(/.test(ctx.text) &&
          !/function/.test(ctx.text)
        ) {
          matches.push({ line: ctx.line, snippet: ctx.text, ruleText });
        }
      }
      return matches;
    };
  }

  return null;
}

// ── Error/correction detection ────────────────────────────────────────────

function detectErrors(messages) {
  const errorPatterns = [
    /###\s*SCRIPT\s*ERROR/i,
    /attempt to call a nil value/i,
    /attempt to compare number with nil/i,
    /attempt to index a nil value/i,
    /bad argument/i,
    /stack traceback/i,
    /:\d+:\s*in\s/,
  ];

  const errors = [];
  for (let i = 0; i < messages.length; i++) {
    if (messages[i].role !== 'user') continue;
    const text =
      typeof messages[i].content === 'string'
        ? messages[i].content
        : extractTextFromContent(messages[i].content);
    for (const pat of errorPatterns) {
      if (pat.test(text)) {
        errors.push({ messageIndex: i, text: text.substring(0, 300) });
        break;
      }
    }
  }
  return errors;
}

// ── Inbox parsing (ground truth + recurrence state) ──────────────────────

/**
 * Parse existing inbox entries to build ground truth and recurrence state.
 * Returns { folded, open, patternRecurrence }.
 * patternRecurrence: Map keyed by `${skill}|${normalizedRuleText}` → { count, maxConfidence, lines: [...] }
 */
function parseInbox(inboxPath) {
  const absPath = expandHome(inboxPath);
  if (!fs.existsSync(absPath)) {
    return { folded: [], open: [], patternRecurrence: new Map() };
  }
  const raw = fs.readFileSync(absPath, 'utf8');
  const folded = [];
  const open = [];
  const patternRecurrence = new Map();

  function normalizeRule(text) {
    // Extract the core rule: first sentence (up to . ; or —)
    // This handles rule text that grows with examples/explanations
    // while keeping the core pattern stable for matching.
    const coreMatch = text.match(/^([^.;\u2014]+(?:\.|;|\u2014|$))/);
    const core = coreMatch ? coreMatch[1].trim() : text;
    return core.toLowerCase().replace(/[^a-z0-9\s]/g, ' ').replace(/\s+/g, ' ').trim();
  }

  function patternKey(skill, description) {
    const ruleMatch = description.match(/\[([^\]]+)\]/);
    const rule = ruleMatch ? ruleMatch[1] : description;
    return `${skill}|${normalizeRule(rule)}`;
  }

  for (const line of raw.split('\n')) {
    if (!line.trim() || line.startsWith('#') || line.startsWith('<!--')) continue;
    // Skip recurrence summary table rows
    if (line.trim().startsWith('|') && (line.includes('Pattern') || line.includes('---'))) continue;

    const foldedMatch = line.match(/\[FOLDED\s+([^\]]+)\]/);
    const openMatch = /\bOPEN\b/.test(line);

    const parts = line.split('|');
    if (parts.length >= 3) {
      const skill = parts[1].trim();
      const description = parts[2].trim();

      // Parse recurrence and confidence
      const recMatch = line.match(/\|\s*recurrence:\s*(\d+)/);
      const confMatch = line.match(/\|\s*confidence:\s*(low|medium|high)/);
      const recurrence = recMatch ? parseInt(recMatch[1], 10) : null;
      const confidence = confMatch ? confMatch[1] : null;

      // Build recurrence map entry
      if (recurrence !== null) {
        const key = patternKey(skill, description);
        const existing = patternRecurrence.get(key);
        if (existing) {
          existing.count = Math.max(existing.count, recurrence);
          if (confidence === 'high') existing.maxConfidence = 'high';
          else if (confidence === 'medium' && existing.maxConfidence === 'low') existing.maxConfidence = 'medium';
          existing.lines.push(line);
        } else {
          patternRecurrence.set(key, {
            count: recurrence,
            maxConfidence: confidence || 'low',
            lines: [line],
          });
        }
      }

      if (foldedMatch) {
        folded.push({ skill, description, raw: line });
      } else if (openMatch) {
        open.push({ skill, description, raw: line });
      }
    }
  }

  return { folded, open, patternRecurrence };
}

function matchGroundTruth(violation, groundTruth) {
  const v = (
    violation.ruleText +
    ' ' +
    (violation.extra || '')
  ).toLowerCase();
  for (const gt of [...groundTruth.folded, ...groundTruth.open]) {
    const g = gt.description.toLowerCase();
    const violationKeywords = new Set(
      v.split(/\W+/).filter((w) => w.length > 3)
    );
    const gtKeywords = new Set(
      g.split(/\W+/).filter((w) => w.length > 3)
    );
    let overlap = 0;
    for (const kw of violationKeywords) {
      if (gtKeywords.has(kw)) overlap++;
    }
    if (overlap >= 2) {
      return {
        matched: true,
        gt,
        type: groundTruth.folded.includes(gt) ? 'folded' : 'open',
      };
    }
  }
  return { matched: false };
}

// ── Recurrence summary table regeneration ──────────────────────────────────

/**
 * Regenerate the recurrence summary table at the bottom of the inbox.
 * Scans all entries (manual + auto-extracted), groups by pattern, and writes
 * the table replacing any existing one.
 */
function regenerateSummaryTable(content) {
  const header = '## Recurrence summary (by DO NOT pattern, across all sessions)';
  const lines = content.split('\n');
  const headerIdx = lines.findIndex(l => l.trim() === header);

  // Build pattern aggregation from all entries
  const patterns = new Map();

  for (const line of lines) {
    if (!line.trim() || line.startsWith('#') || line.startsWith('<!--')) continue;
    // Skip table header/separator rows
    if (line.trim().startsWith('|') && (line.includes('Pattern') || /^[\s|]*-+/.test(line))) continue;

    const parts = line.split('|');
    if (parts.length < 5) continue;

    const skill = parts[1] ? parts[1].trim() : '';
    const description = parts[2] ? parts[2].trim() : '';
    const recMatch = line.match(/\|\s*recurrence:\s*(\d+)/);
    const confMatch = line.match(/\|\s*confidence:\s*(low|medium|high)/);
    const isFolded = /\[FOLDED/.test(line);
    const isOpen = /\bOPEN\b/.test(line);
    const isRejected = /\[REJECTED/.test(line);

    if (!recMatch) continue;
    const recurrence = parseInt(recMatch[1], 10);
    const confidence = confMatch ? confMatch[1] : 'low';

    // Extract pattern description (shorten to the DO NOT essence)
    const ruleMatch = description.match(/\[([^\]]+)\]/);
    const pattern = ruleMatch ? ruleMatch[1].substring(0, 80) : description.substring(0, 80);

    const key = `${skill}|${pattern.toLowerCase()}`;
    const existing = patterns.get(key);
    if (existing) {
      existing.recurrence = Math.max(existing.recurrence, recurrence);
      if (confidence === 'high') existing.confidence = 'high';
      else if (confidence === 'medium' && existing.confidence === 'low') existing.confidence = 'medium';
      if (isOpen) existing.status = 'OPEN';
    } else {
      patterns.set(key, {
        skill,
        pattern,
        recurrence,
        confidence,
        status: isFolded ? 'FOLDED' : isRejected ? 'REJECTED' : 'OPEN',
      });
    }
  }

  // Sort by recurrence descending, then confidence descending
  const confOrder = { high: 3, medium: 2, low: 1 };
  const sorted = [...patterns.values()].sort((a, b) => {
    if (b.recurrence !== a.recurrence) return b.recurrence - a.recurrence;
    return confOrder[b.confidence] - confOrder[a.confidence];
  });

  // Build table
  const tableLines = [
    header,
    '',
    '<!-- Aggregated counts per pattern to surface the highest-priority corrections. -->',
    '<!-- The Lexicographer should fold the highest-recurrence patterns first. -->',
    '',
    '| Pattern | Skill | Recurrence | Confidence | Status |',
    '|---------|-------|------------|------------|--------|',
  ];

  for (const p of sorted) {
    tableLines.push(`| ${p.pattern} | ${p.skill} | ${p.recurrence} | ${p.confidence} | ${p.status} |`);
  }

  tableLines.push('');

  // Replace or append
  if (headerIdx !== -1) {
    let endIdx = headerIdx + 1;
    while (endIdx < lines.length && !lines[endIdx].startsWith('## ') && endIdx < lines.length) {
      endIdx++;
    }
    const before = lines.slice(0, headerIdx).join('\n');
    const after = lines.slice(endIdx);
    const afterStr = after.join('\n');
    return before + tableLines.join('\n') + (afterStr.trim() ? '\n' + afterStr : '');
  } else {
    return content.trimEnd() + '\n\n' + tableLines.join('\n');
  }
}

// ── Recurrence incrementing ────────────────────────────────────────────────

/**
 * Increment recurrence counts on existing inbox entries for patterns that
 * were violated again in this scan. Edits the inbox file in-place.
 */
function incrementRecurrenceInInbox(inboxPath, increments, verbose) {
  const absPath = expandHome(inboxPath);
  if (!fs.existsSync(absPath)) return;

  let content = fs.readFileSync(absPath, 'utf8');
  const lines = content.split('\n');

  for (const inc of increments) {
    const skillRegex = new RegExp(`\\|\\s*${inc.skill}\\s*\\|`);
    const ruleEscaped = inc.ruleText.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    const ruleRegex = new RegExp(`\\[${ruleEscaped.substring(0, 40)}.*?\\]`);

    let incremented = 0;
    for (let i = 0; i < lines.length; i++) {
      if (lines[i].startsWith('#') || lines[i].startsWith('<!--') || !lines[i].trim()) continue;
      if (!skillRegex.test(lines[i])) continue;
      if (!ruleRegex.test(lines[i])) continue;
      if (/\[FOLDED|\[REJECTED/.test(lines[i])) continue;

      const recMatch = lines[i].match(/\|\s*recurrence:\s*(\d+)/);
      if (recMatch) {
        const current = parseInt(recMatch[1], 10);
        const updated = current + inc.additionalRecurrence;
        lines[i] = lines[i].replace(
          /\|\s*recurrence:\s*\d+/,
          `| recurrence: ${updated}`
        );
        incremented++;
        if (verbose) {
          console.error(`  [increment] ${inc.skill} "${inc.ruleText.substring(0, 50)}..." recurrence: ${current} → ${updated}`);
        }
      }
    }
    if (verbose && incremented === 0) {
      // Check if entries exist but are all folded/rejected
      let hasFoldedOnly = false;
      for (let i = 0; i < lines.length; i++) {
        if (skillRegex.test(lines[i]) && ruleRegex.test(lines[i]) && /\[FOLDED|\[REJECTED/.test(lines[i])) {
          hasFoldedOnly = true;
          break;
        }
      }
      if (hasFoldedOnly) {
        console.error(`  [info] All entries for pattern already FOLDED — skipping: ${inc.patternKey}`);
      } else {
        console.error(`  [warn] No matching entry found to increment for pattern: ${inc.patternKey}`);
      }
    }
  }

  content = lines.join('\n');
  content = regenerateSummaryTable(content);
  fs.writeFileSync(absPath, content, 'utf8');
}

// ── Inbox append ───────────────────────────────────────────────────────────

/**
 * Append auto-extracted candidates to the lexicon-inbox.md file (v2 format).
 * For patterns already in the inbox, increments recurrence instead of duplicating.
 * Regenerates the recurrence summary table after appending.
 */
function appendToInbox(inboxPath, entries, scanDate) {
  const absPath = expandHome(inboxPath);
  let content = '';
  if (fs.existsSync(absPath)) {
    content = fs.readFileSync(absPath, 'utf8');
  } else {
    content = `# lexicon-inbox — corrections and gaps found while using the skills

Format: date | skill | detection | suggested DO NOT / correction | confidence | recurrence | source | status

- **confidence**: low | medium | high — how established the pattern is.
- **recurrence**: integer count of independent observations of this failure pattern.
- **source**: where the correction was observed (session id, correction cycle, etc.).
- **status**: OPEN (pending review), [FOLDED YYYY-MM-DD], [REJECTED YYYY-MM-DD: reason]

---

## Manual entries
<!-- Corrections reported by the specialist during use. -->

(No manual entries yet.)

## Auto-extracted candidates
<!-- Entries below are auto-extracted from session transcript scans. -->
<!-- The Lexicographer validates each one before folding. -->
<!-- Each candidate includes recurrence count and confidence for prioritization. -->

`;
  }

  const sectionHeader = '## Auto-extracted candidates';
  const headerIdx = content.indexOf(sectionHeader);

  if (headerIdx === -1) {
    const newSection = `\n${sectionHeader}\n<!-- Entries below are auto-extracted from session transcript scans. -->\n<!-- The Lexicographer validates each one before folding. -->\n\n${entries.join('\n')}\n`;
    content = content.trimEnd() + '\n' + newSection;
  } else {
    const afterHeader = content.slice(headerIdx + sectionHeader.length);
    const nextSectionMatch = afterHeader.match(/\n##\s/);
    let insertPos;
    if (nextSectionMatch) {
      insertPos = headerIdx + sectionHeader.length + nextSectionMatch.index;
    } else {
      insertPos = content.length;
    }

    const beforeInsert = content.slice(0, insertPos).trimEnd();
    const afterInsert = content.slice(insertPos);

    content =
      beforeInsert +
      '\n\n<!-- Auto-extraction scan ' +
      scanDate +
      ' -->\n' +
      entries.join('\n') +
      '\n' +
      (afterInsert.trim() ? '\n' + afterInsert : '');
  }

  // Regenerate recurrence summary table
  content = regenerateSummaryTable(content);

  fs.writeFileSync(absPath, content, 'utf8');
}

// ── Main ─────────────────────────────────────────────────────────────────

function main() {
  const args = parseArgs(process.argv);
  const today = new Date().toISOString().split('T')[0];

  // Load DO NOT rules from all skills
  const allRules = loadAllDoNotRules(args.skills);

  // Build matchers
  const rules = [];
  let skippedRules = 0;
  for (const { skillName, ruleText } of allRules) {
    const matcher = buildMatcher(skillName, ruleText);
    if (matcher) {
      rules.push({ skill: skillName, ruleText, matcher });
    } else {
      skippedRules++;
      if (args.verbose) {
        console.error(`  [skip] No matcher for: ${skillName} → ${ruleText}`);
      }
    }
  }

  console.error(
    `Loaded ${rules.length} DO NOT rules from skills (${skippedRules} rules without matchers skipped).`
  );

  // Find all session transcript files
  const transcriptFiles = findTranscripts(args.sessions);
  console.error(`Found ${transcriptFiles.length} session transcript files.`);

  // Parse existing inbox for ground truth and recurrence state
  const { folded, open, patternRecurrence } = parseInbox(args.inbox);
  const groundTruth = { folded, open };

  // Process each transcript
  const allViolations = [];

  for (const transcriptPath of transcriptFiles) {
    let transcript;
    try {
      transcript = readTranscript(transcriptPath);
    } catch (e) {
      console.error(`  [skip] Failed to read ${path.basename(transcriptPath)}: ${e.message}`);
      continue;
    }

    if (transcript.messages.length === 0) continue;

    if (args.verbose) {
      console.error(
        `  Scanning ${transcript.sessionId}: ${transcript.messages.length} messages`
      );
    }

    // Extract code blocks from assistant messages
    const codeBlocks = [];
    for (let i = 0; i < transcript.messages.length; i++) {
      const msg = transcript.messages[i];
      if (msg.role !== 'assistant') continue;
      const text = extractTextFromContent(msg.content);
      const blocks = extractCodeBlocks(text);
      for (const block of blocks) {
        codeBlocks.push({ code: block, messageIndex: i, messageId: msg.id });
      }
    }

    if (codeBlocks.length === 0) continue;

    // Detect error/correction messages
    const errors = detectErrors(transcript.messages);

    // Run DO NOT rule matchers
    for (let cbIdx = 0; cbIdx < codeBlocks.length; cbIdx++) {
      const { code, messageIndex } = codeBlocks[cbIdx];
      const scope = analyzeScope(code);

      for (const { skill, matcher } of rules) {
        const matches = matcher(code, scope);
        for (const match of matches) {
          let confidence = 'medium';
          let followedByError = false;
          for (const err of errors) {
            if (err.messageIndex > messageIndex && err.messageIndex <= messageIndex + 2) {
              followedByError = true;
              break;
            }
          }
          if (followedByError) confidence = 'high';

          const hasAnyFollowingError = errors.some((e) => e.messageIndex > messageIndex);
          if (!hasAnyFollowingError) confidence = 'low';

          allViolations.push({
            skill,
            ruleText: match.ruleText,
            snippet: match.snippet,
            line: match.line,
            messageIndex,
            codeBlockIndex: cbIdx,
            sessionId: transcript.sessionId,
            confidence,
            extra: match.extra || null,
          });
        }
      }
    }
  }

  // Deduplicate: same rule + same session + same code block + same line
  const seen = new Set();
  const uniqueViolations = [];
  for (const v of allViolations) {
    const key = `${v.skill}|${v.ruleText}|${v.sessionId}|${v.codeBlockIndex}|${v.line}`;
    if (!seen.has(key)) {
      seen.add(key);
      uniqueViolations.push(v);
    }
  }

  console.error(`Detected ${uniqueViolations.length} DO NOT violations across all sessions.`);

  // Compare against ground truth
  let truePositives = 0;
  let falsePositives = 0;
  for (const v of uniqueViolations) {
    const { matched } = matchGroundTruth(v, groundTruth);
    if (matched) {
      truePositives++;
      v.groundTruthMatch = true;
    } else {
      falsePositives++;
      v.groundTruthMatch = false;
    }
  }

  const fpRate =
    truePositives + falsePositives > 0
      ? (falsePositives / (truePositives + falsePositives)).toFixed(2)
      : 'N/A';

  // Group violations by pattern (skill + normalized ruleText) for recurrence
  function normalizeRuleForGrouping(text) {
    const coreMatch = text.match(/^([^.;\u2014]+(?:\.|;|\u2014|$))/);
    const core = coreMatch ? coreMatch[1].trim() : text;
    return core.toLowerCase().replace(/[^a-z0-9\s]/g, ' ').replace(/\s+/g, ' ').trim();
  }

  const violationGroups = new Map();
  for (const v of uniqueViolations) {
    const key = `${v.skill}|${normalizeRuleForGrouping(v.ruleText)}`;
    const existing = violationGroups.get(key);
    if (existing) {
      existing.violations.push(v);
    } else {
      violationGroups.set(key, { skill: v.skill, ruleText: v.ruleText, violations: [v] });
    }
  }

  // Build output entries — v2 format with recurrence field
  const newEntries = [];
  const entriesToIncrement = [];

  for (const [key, group] of violationGroups) {
    const existingPattern = patternRecurrence.get(key);
    const newCount = group.violations.length;

    if (existingPattern && !args.dryRun) {
      // Pattern already in inbox — increment recurrence on existing entries
      entriesToIncrement.push({
        patternKey: key,
        additionalRecurrence: newCount,
        skill: group.skill,
        ruleText: group.ruleText,
        violations: group.violations,
      });
    } else {
      // New pattern — emit entries with recurrence = count
      for (const v of group.violations) {
        const suggestedAction = v.groundTruthMatch ? 'reinforce' : 'new edge case';
        const codeLocation = `code block ${v.codeBlockIndex + 1}, line ${v.line + 1}`;
        const snippet =
          v.snippet.length > 80 ? v.snippet.substring(0, 80) + '...' : v.snippet;
        const extra = v.extra ? ` (${v.extra})` : '';

        newEntries.push(
          `${today} | ${v.skill} | DO NOT VIOLATION: [${v.ruleText}] matched in [${v.sessionId}] at ${codeLocation}. Code: \`${snippet}\`${extra}. Suggested action: ${suggestedAction}. | confidence: ${v.confidence} | recurrence: ${newCount} | source: session-transcript/${v.sessionId} | status: OPEN`
        );
      }
    }
  }

  // For dry-run, show all violations with their would-be recurrence
  const dryRunEntries = [];
  if (args.dryRun) {
    for (const [key, group] of violationGroups) {
      const existingPattern = patternRecurrence.get(key);
      const baseRecurrence = existingPattern ? existingPattern.count : 0;
      const newRecurrence = baseRecurrence + group.violations.length;

      for (const v of group.violations) {
        const suggestedAction = v.groundTruthMatch ? 'reinforce' : 'new edge case';
        const codeLocation = `code block ${v.codeBlockIndex + 1}, line ${v.line + 1}`;
        const snippet =
          v.snippet.length > 80 ? v.snippet.substring(0, 80) + '...' : v.snippet;
        const extra = v.extra ? ` (${v.extra})` : '';

        dryRunEntries.push(
          `${today} | ${v.skill} | DO NOT VIOLATION: [${v.ruleText}] matched in [${v.sessionId}] at ${codeLocation}. Code: \`${snippet}\`${extra}. Suggested action: ${suggestedAction}. | confidence: ${v.confidence} | recurrence: ${newRecurrence} (existing: ${baseRecurrence} + new: ${group.violations.length}) | source: session-transcript/${v.sessionId} | status: OPEN`
        );
      }
    }
  }

  // Print results
  if (args.dryRun) {
    console.log('=== DO NOT Violation Scan Results (v2) ===\n');
    console.log(`Sessions scanned: ${transcriptFiles.length}`);
    console.log(`DO NOT rules loaded: ${rules.length}`);
    console.log(`Violations detected: ${uniqueViolations.length}`);
    console.log(`True positives (match ground truth): ${truePositives}`);
    console.log(`False positives (no ground truth match): ${falsePositives}`);
    console.log(`False positive rate: ${fpRate}`);
    console.log(`Patterns with existing inbox entries (would increment): ${entriesToIncrement.length}`);
    console.log(`New pattern entries: ${newEntries.length}`);
    console.log('');

    if (dryRunEntries.length === 0 && newEntries.length === 0) {
      console.log('(No violations detected.)');
    } else {
      const allToShow = [...dryRunEntries, ...newEntries];
      for (const entry of allToShow) {
        console.log(entry);
        console.log('');
      }
    }

    if (args.verbose && uniqueViolations.length > 0) {
      console.log('--- Per-skill breakdown ---');
      const bySkill = {};
      for (const v of uniqueViolations) {
        bySkill[v.skill] = (bySkill[v.skill] || 0) + 1;
      }
      for (const [skill, count] of Object.entries(bySkill).sort()) {
        console.log(`  ${skill}: ${count}`);
      }

      console.log('\n--- Recurrence summary (existing + new) ---');
      for (const [key, group] of violationGroups) {
        const existingPattern = patternRecurrence.get(key);
        const baseRecurrence = existingPattern ? existingPattern.count : 0;
        const newRecurrence = baseRecurrence + group.violations.length;
        console.log(`  ${group.skill}: "${group.ruleText.substring(0, 60)}..." → ${newRecurrence} (existing: ${baseRecurrence} + new: ${group.violations.length})`);
      }
    }
  } else {
    // Write to inbox
    if (newEntries.length > 0 || entriesToIncrement.length > 0) {
      // Increment recurrence on existing entries
      if (entriesToIncrement.length > 0) {
        try {
          incrementRecurrenceInInbox(args.inbox, entriesToIncrement, args.verbose);
        } catch (e) {
          console.error(`Failed to increment recurrence: ${e.message}`);
        }
      }

      // Append new entries
      if (newEntries.length > 0) {
        try {
          appendToInbox(args.inbox, newEntries, today, args.verbose, patternRecurrence);
          console.error(`Appended ${newEntries.length} new violations to inbox.`);
        } catch (e) {
          console.error(`Failed to append to inbox: ${e.message}`);
          process.exit(1);
        }
      }
      if (entriesToIncrement.length > 0) {
        console.error(`Incremented recurrence on ${entriesToIncrement.length} existing patterns.`);
      }
    } else {
      console.error('No violations to append.');
    }
  }

  console.error(
    `\nSummary: ${uniqueViolations.length} violations, ${truePositives} TP, ${falsePositives} FP, FP rate: ${fpRate}, ${entriesToIncrement.length} incremented, ${newEntries.length} new entries`
  );
}

main();