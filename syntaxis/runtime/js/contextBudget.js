'use strict';

/**
 * @fileoverview Syntaxis Context Budget Calculator.
 *
 * Allocates tokens across injection sources (packs, codemaps, hooks, scaffold
 * context) to fit within a model's context window. Implements the spec at
 * specs/context-budgets.md.
 *
 * Trim order when over budget:
 *   conversation → codemap → patterns → task → system → output
 * (hooks are never trimmed)
 */

// Minimum floors — sources cannot be trimmed below these.
const MIN_TASK = 200;
const MIN_SYSTEM = 200;
const MIN_OUTPUT_RATIO = 0.10; // 10% of model window
const STARVATION_THRESHOLD = 100;

// Default allocation ratios when no scaffold is provided.
const DEFAULT_RATIOS = {
  output: 0.10,
  system: 0.05,
  task: 0.15,
  hooks: 0.02,
  patterns: 0.25,
  codemap: 0.13,
  // conversation gets the remainder
};

/**
 * Estimate token size of a string (rough: 1 token ≈ 4 chars).
 * @param {string} text
 * @returns {number}
 */
function estimateTokens(text) {
  if (!text) return 0;
  return Math.ceil(text.length / 4);
}

/**
 * Context budget calculator.
 */
class ContextBudget {
  /**
   * Calculate token allocations across injection sources.
   *
   * @param {object} config
   * @param {number} config.modelWindow - Total context window size in tokens.
   * @param {string} [config.domain] - Domain tag (e.g. 'norns', 'nodejs').
   * @param {object} [config.scaffold] - Scaffold manifest with contextBudget.
   * @param {string} [config.scaffoldId] - Scaffold id (for lookups by runtime).
   * @param {Array<object>} [config.packs] - Pack entries with tokenSize.
   * @param {object} [config.codemap] - { mode, tokenSize }.
   * @param {Array<object>} [config.hooks] - Hook descriptors with tokenSize.
   * @param {number} [config.systemPrompt] - Estimated system prompt tokens.
   * @param {number} [config.taskPayload] - Estimated task payload tokens.
   * @param {number} [config.outputReserve] - Desired output reserve tokens.
   * @returns {{allocations: object, total: number, warnings: string[]}}
   */
  calculate(config) {
    if (!config || typeof config.modelWindow !== 'number' || config.modelWindow <= 0) {
      throw new Error('calculate() requires config.modelWindow (positive number)');
    }

    const {
      modelWindow,
      domain,
      scaffold = null,
      packs = [],
      codemap = {},
      hooks = [],
      systemPrompt,
      taskPayload,
      outputReserve,
    } = config;

    const warnings = [];

    // --- Extract scaffold defaults ---
    const scaffoldBudget = scaffold?.integrations?.contextBudget || scaffold?.contextBudget || null;
    const scaffoldAlloc = scaffoldBudget?.allocation || null;
    const scaffoldTotal = scaffoldBudget?.total || null;

    // --- Determine actual material sizes ---
    const actualPacksTokens = packs.reduce((sum, p) => sum + (p.tokenSize || 0), 0);
    const actualCodemapTokens = (codemap && codemap.tokenSize) ? codemap.tokenSize : 0;
    const actualHooksTokens = hooks.reduce((sum, h) => sum + (h.tokenSize || 0), 0);

    // --- Step 1: Fixed costs (output, system, task) ---
    let output = outputReserve != null
      ? outputReserve
      : Math.floor(modelWindow * DEFAULT_RATIOS.output);
    output = Math.max(output, Math.floor(modelWindow * MIN_OUTPUT_RATIO));

    let system = systemPrompt != null
      ? systemPrompt
      : Math.floor(modelWindow * DEFAULT_RATIOS.system);
    system = Math.max(system, MIN_SYSTEM);

    let task = taskPayload != null
      ? taskPayload
      : Math.floor(modelWindow * DEFAULT_RATIOS.task);
    task = Math.max(task, MIN_TASK);

    // --- Step 2: Hooks (always reserved, never trimmed) ---
    let hooksAlloc = actualHooksTokens;

    // --- Step 3: Patterns allocation from scaffold or defaults ---
    let patterns;
    if (scaffoldAlloc && scaffoldAlloc.packs != null) {
      patterns = scaffoldAlloc.packs;
    } else {
      patterns = Math.floor(modelWindow * DEFAULT_RATIOS.patterns);
    }
    // Cap at actual pack material size
    patterns = Math.min(patterns, actualPacksTokens);

    // --- Step 4: Codemap allocation from scaffold or defaults ---
    let codemapAlloc;
    if (scaffoldAlloc && scaffoldAlloc.codemap != null) {
      codemapAlloc = scaffoldAlloc.codemap;
    } else {
      codemapAlloc = Math.floor(modelWindow * DEFAULT_RATIOS.codemap);
    }
    // Cap at actual codemap size
    codemapAlloc = Math.min(codemapAlloc, actualCodemapTokens);

    // --- Step 5: Conversation gets the remainder ---
    let fixedAndInjection = output + system + task + hooksAlloc + patterns + codemapAlloc;
    let conversation = Math.max(0, modelWindow - fixedAndInjection);

    // If scaffold specifies conversation allocation, use it as a cap
    if (scaffoldAlloc && scaffoldAlloc.conversation != null) {
      conversation = Math.min(conversation, scaffoldAlloc.conversation);
    }

    // --- Step 6: Trim if over budget ---
    let total = output + system + task + hooksAlloc + patterns + codemapAlloc + conversation;

    if (total > modelWindow) {
      const excess = total - modelWindow;
      warnings.push(
        `Total allocations (${total}) exceed model window (${modelWindow}). ` +
        `Trimming in priority order.`
      );

      // Trim order: conversation → codemap → patterns → task → system → output
      // (hooks are never trimmed)
      const trimTargets = [
        { name: 'conversation', value: () => conversation, set: (v) => { conversation = v; } },
        { name: 'codemap', value: () => codemapAlloc, set: (v) => { codemapAlloc = v; } },
        { name: 'patterns', value: () => patterns, set: (v) => { patterns = v; } },
        { name: 'task', value: () => task, set: (v) => { task = v; }, floor: MIN_TASK },
        { name: 'system', value: () => system, set: (v) => { system = v; }, floor: MIN_SYSTEM },
        { name: 'output', value: () => output, set: (v) => { output = v; }, floor: Math.floor(modelWindow * MIN_OUTPUT_RATIO) },
      ];

      let remaining = excess;
      for (const target of trimTargets) {
        if (remaining <= 0) break;
        const current = target.value();
        const floor = target.floor || 0;
        const trimmable = Math.max(0, current - floor);
        const trimmed = Math.min(trimmable, remaining);
        if (trimmed > 0) {
          target.set(current - trimmed);
          remaining -= trimmed;
          warnings.push(`Trimmed ${trimmed} tokens from ${target.name}.`);
        }
      }

      if (remaining > 0) {
        warnings.push(
          `Cannot fit within model window even after trimming. ` +
          `${remaining} tokens over. Consider a larger model window.`
        );
      }

      total = output + system + task + hooksAlloc + patterns + codemapAlloc + conversation;
    }

    // --- Step 7: Starvation warnings ---
    if (actualPacksTokens > 0 && patterns < STARVATION_THRESHOLD) {
      warnings.push(
        `patterns allocation (${patterns}) is below starvation threshold ` +
        `(${STARVATION_THRESHOLD}). Pack injection may be too thin to help.`
      );
    }
    if (actualCodemapTokens > 0 && codemapAlloc < STARVATION_THRESHOLD) {
      warnings.push(
        `codemap allocation (${codemapAlloc}) is below starvation threshold ` +
        `(${STARVATION_THRESHOLD}). Codemap may be too compact to be useful.`
      );
    }
    if (conversation < STARVATION_THRESHOLD && conversation > 0) {
      warnings.push(
        `conversation allocation (${conversation}) is below starvation threshold ` +
        `(${STARVATION_THRESHOLD}). Very little room for conversation history.`
      );
    }

    // --- Step 8: Tiny model window warning ---
    if (modelWindow < 2000) {
      warnings.push(
        `Model window (${modelWindow}) is too small for meaningful ` +
        `Syntaxis injection. Consider a larger model.`
      );
    }

    // --- Step 9: Scaffold total advisory ---
    if (scaffoldTotal != null) {
      const injectionTotal = patterns + codemapAlloc + conversation;
      if (injectionTotal < scaffoldTotal * 0.5) {
        warnings.push(
          `Injection total (${injectionTotal}) is less than 50% of ` +
          `scaffold recommended total (${scaffoldTotal}). ` +
          `Domain injection may be insufficient.`
        );
      }
    }

    const allocations = {
      patterns,
      codemap: codemapAlloc,
      system,
      conversation,
      task,
      output,
    };

    return {
      allocations,
      total,
      warnings,
    };
  }
}

module.exports = { ContextBudget, estimateTokens };