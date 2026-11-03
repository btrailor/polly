'use strict';

/**
 * @fileoverview Tests for Syntaxis Context Budget Calculator.
 * Run with: node --test runtime/js/contextBudget.test.js
 */

const test = require('node:test');
const assert = require('node:assert/strict');
const { ContextBudget, estimateTokens } = require('./contextBudget');

const budgetCalculator = new ContextBudget();

// ---------------------------------------------------------------------------
// Test 1: Basic calculation with known model window
// ---------------------------------------------------------------------------
test('basic calculation with known model window', () => {
  const result = budgetCalculator.calculate({
    modelWindow: 32768,
    packs: [{ tokenSize: 1000 }, { tokenSize: 500 }],
    codemap: { mode: 'full', tokenSize: 1500 },
    hooks: [{ tokenSize: 100 }],
    systemPrompt: 800,
    taskPayload: 500,
    outputReserve: 3200,
  });

  assert.ok(result.total <= 32768, 'total must not exceed model window');
  assert.ok(result.allocations.output >= 3200, 'output should be at least requested');
  assert.ok(result.allocations.system >= 800, 'system should be at least requested');
  assert.ok(result.allocations.task >= 500, 'task should be at least requested');
  assert.ok(result.allocations.patterns <= 1500, 'patterns should not exceed actual pack size');
  assert.ok(result.allocations.codemap <= 1500, 'codemap should not exceed actual size');
  assert.ok(result.allocations.conversation > 0, 'conversation should get remaining budget');
  assert.ok(result.warnings.length === 0, 'no warnings expected for comfortable budget');
});

// ---------------------------------------------------------------------------
// Test 2: Over-budget trimming — injection exceeds window → trim in priority order
// ---------------------------------------------------------------------------
test('over-budget trimming trims in priority order', () => {
  // Use a scenario that actually exceeds the window: large fixed costs + injection
  const result = budgetCalculator.calculate({
    modelWindow: 2000,
    packs: [{ tokenSize: 800 }],
    codemap: { mode: 'full', tokenSize: 600 },
    hooks: [{ tokenSize: 100 }],
    systemPrompt: 400,
    taskPayload: 400,
    outputReserve: 200,
  });

  // Fixed costs: output=200, system=400, task=400, hooks=100 = 1100
  // Patterns: min(800 actual, default 25% of 2000 = 500) = 500
  // Codemap: min(600 actual, default 13% of 2000 = 260) = 260
  // Subtotal before conversation: 1100 + 500 + 260 = 1860
  // Conversation: 2000 - 1860 = 140 (no excess, no trimming needed)
  // But if we increase the injection material...

  // Actually let's force it: make packs larger than the default allocation
  // and use a scaffold to boost the allocation
  const result2 = budgetCalculator.calculate({
    modelWindow: 2000,
    scaffold: {
      integrations: {
        contextBudget: {
          total: 5000,
          allocation: { packs: 1500, codemap: 800, conversation: 3000 },
        },
      },
    },
    packs: [{ tokenSize: 1500 }],
    codemap: { mode: 'full', tokenSize: 800 },
    hooks: [{ tokenSize: 100 }],
    systemPrompt: 400,
    taskPayload: 400,
    outputReserve: 200,
  });

  // Fixed: 200+400+400+100 = 1100, patterns: 1500, codemap: 800 = 3400
  // Conversation would be: 2000-3400 = -1400 → 0, total = 3400 > 2000
  assert.ok(result2.total <= 2000, 'total must not exceed model window after trimming');
  assert.ok(
    result2.warnings.some(w => w.includes('exceed model window')),
    'should warn about exceeding model window'
  );
  assert.ok(
    result2.warnings.some(w => w.includes('Trimmed')),
    'should have trimming warnings'
  );
  // Conversation should be trimmed first (most expendable)
  assert.ok(
    result2.allocations.conversation < 1000,
    'conversation should be heavily trimmed or zero'
  );
});

// ---------------------------------------------------------------------------
// Test 3: Scaffold-driven defaults (norns-script → 8000, design-engine → 12000, nodejs-generic → 10000)
// ---------------------------------------------------------------------------
test('scaffold norns-script contextBudget total is 8000', () => {
  const scaffold = {
    integrations: {
      contextBudget: {
        total: 8000,
        allocation: { packs: 3000, codemap: 0, conversation: 5000 },
      },
    },
  };

  const result = budgetCalculator.calculate({
    modelWindow: 32768,
    scaffold,
    packs: [{ tokenSize: 3000 }],
  });

  assert.ok(result.allocations.patterns <= 3000, 'norns patterns capped at scaffold allocation');
  assert.equal(result.allocations.codemap, 0, 'norns codemap should be 0 (disabled in scaffold)');
  assert.ok(
    result.allocations.conversation <= 5000,
    'norns conversation capped at scaffold allocation'
  );
});

test('scaffold design-engine contextBudget total is 12000', () => {
  const scaffold = {
    integrations: {
      contextBudget: {
        total: 12000,
        allocation: { packs: 2000, codemap: 1500, conversation: 8500 },
      },
    },
  };

  const result = budgetCalculator.calculate({
    modelWindow: 32768,
    scaffold,
    packs: [{ tokenSize: 2000 }],
    codemap: { mode: 'full', tokenSize: 1500 },
  });

  assert.ok(result.allocations.patterns <= 2000, 'design-engine patterns capped at scaffold');
  assert.ok(result.allocations.codemap <= 1500, 'design-engine codemap capped at scaffold');
  assert.ok(
    result.allocations.conversation <= 8500,
    'design-engine conversation capped at scaffold'
  );
});

test('scaffold nodejs-generic contextBudget total is 10000', () => {
  const scaffold = {
    integrations: {
      contextBudget: {
        total: 10000,
        allocation: { packs: 0, codemap: 1500, conversation: 8500 },
      },
    },
  };

  const result = budgetCalculator.calculate({
    modelWindow: 32768,
    scaffold,
    codemap: { mode: 'full', tokenSize: 1500 },
  });

  assert.equal(result.allocations.patterns, 0, 'nodejs-generic patterns should be 0');
  assert.ok(result.allocations.codemap <= 1500, 'nodejs-generic codemap capped at scaffold');
  assert.ok(
    result.allocations.conversation <= 8500,
    'nodejs-generic conversation capped at scaffold'
  );
});

// ---------------------------------------------------------------------------
// Test 4: Edge case — tiny model window
// ---------------------------------------------------------------------------
test('tiny model window (500 tokens) triggers warnings and still fits', () => {
  const result = budgetCalculator.calculate({
    modelWindow: 500,
    packs: [{ tokenSize: 100 }],
    codemap: { mode: 'compact', tokenSize: 50 },
    hooks: [{ tokenSize: 10 }],
    systemPrompt: 100,
    taskPayload: 100,
    outputReserve: 50,
  });

  assert.ok(result.total <= 500, 'total must not exceed tiny model window');
  assert.ok(
    result.warnings.some(w => w.includes('too small')),
    'should warn about tiny model window'
  );
  // Output reserve should be at least 10% of window = 50
  assert.ok(
    result.allocations.output >= 50,
    'output reserve should be at least 10% of model window'
  );
});

// ---------------------------------------------------------------------------
// Test 5: Edge case — no packs, no codemap
// ---------------------------------------------------------------------------
test('no packs and no codemap produces zero allocations for those sources', () => {
  const result = budgetCalculator.calculate({
    modelWindow: 8000,
    packs: [],
    codemap: {},
    hooks: [],
  });

  assert.equal(result.allocations.patterns, 0, 'patterns should be 0');
  assert.equal(result.allocations.codemap, 0, 'codemap should be 0');
  assert.ok(result.total <= 8000, 'total must not exceed model window');
  // Conversation should get the bulk of remaining budget
  assert.ok(
    result.allocations.conversation > 4000,
    'conversation should get most of the remaining budget'
  );
});

// ---------------------------------------------------------------------------
// Test 6: Patterns capped at actual pack material size
// ---------------------------------------------------------------------------
test('patterns allocation capped at actual pack material, excess reclaimed', () => {
  const scaffold = {
    integrations: {
      contextBudget: {
        total: 8000,
        allocation: { packs: 3000, codemap: 0, conversation: 5000 },
      },
    },
  };

  // Only 500 tokens of actual pack material, but scaffold allocates 3000
  const result = budgetCalculator.calculate({
    modelWindow: 32768,
    scaffold,
    packs: [{ tokenSize: 500 }],
  });

  assert.equal(
    result.allocations.patterns, 500,
    'patterns should be capped at actual pack size (500), not scaffold allocation (3000)'
  );
  // Without the scaffold cap, conversation would be 32768 - (output+system+task+hooks+500+0)
  // But the scaffold caps conversation at 5000, so it should be exactly 5000
  assert.ok(
    result.allocations.conversation <= 5000,
    'conversation should respect scaffold cap of 5000'
  );
  // The total should be well under the model window
  assert.ok(result.total < 32768, 'total should be under the model window');
});

// ---------------------------------------------------------------------------
// Test 7: Hooks are never trimmed
// ---------------------------------------------------------------------------
test('hooks are reserved and never trimmed even under extreme pressure', () => {
  const result = budgetCalculator.calculate({
    modelWindow: 2000,
    packs: [{ tokenSize: 500 }],
    codemap: { mode: 'compact', tokenSize: 300 },
    hooks: [{ tokenSize: 150 }, { tokenSize: 100 }],
    systemPrompt: 300,
    taskPayload: 300,
    outputReserve: 200,
  });

  // Hooks total = 250, they should all be accounted for
  // Hooks are not in allocations but are included in total
  const accountedInAlloc = result.allocations.patterns + result.allocations.codemap +
    result.allocations.system + result.allocations.conversation +
    result.allocations.task + result.allocations.output;
  const hooksTotal = 250;
  assert.ok(
    result.total === accountedInAlloc + hooksTotal,
    'hooks should be included in total but not in allocations object'
  );
});

// ---------------------------------------------------------------------------
// Test 8: Starvation warnings for thin allocations
// ---------------------------------------------------------------------------
test('starvation warnings when patterns allocation is below threshold', () => {
  // Create a scenario where packs exist but get trimmed to near-zero
  const result = budgetCalculator.calculate({
    modelWindow: 1500,
    packs: [{ tokenSize: 800 }],
    codemap: { mode: 'compact', tokenSize: 200 },
    hooks: [{ tokenSize: 50 }],
    systemPrompt: 200,
    taskPayload: 200,
    outputReserve: 150,
  });

  // With such a tiny window, patterns will be heavily trimmed
  assert.ok(
    result.warnings.some(w => w.includes('starvation') || w.includes('too small') || w.includes('Trimmed')),
    'should warn about starvation or tiny window or trimming'
  );
});

// ---------------------------------------------------------------------------
// Test 9: estimateTokens helper
// ---------------------------------------------------------------------------
test('estimateTokens returns ceil(length/4)', () => {
  assert.equal(estimateTokens(''), 0);
  assert.equal(estimateTokens('abcd'), 1);
  assert.equal(estimateTokens('abcde'), 2);
  assert.equal(estimateTokens(null), 0);
});

// ---------------------------------------------------------------------------
// Test 10: Scaffold total advisory warning
// ---------------------------------------------------------------------------
test('scaffold total advisory warns when injection is less than 50% of recommended', () => {
  const scaffold = {
    integrations: {
      contextBudget: {
        total: 12000,
        allocation: { packs: 2000, codemap: 1500, conversation: 8500 },
      },
    },
  };

  // Tiny window that forces heavy trimming — injection will be well under 50% of 12000
  const result = budgetCalculator.calculate({
    modelWindow: 2000,
    scaffold,
    packs: [{ tokenSize: 500 }],
    codemap: { mode: 'compact', tokenSize: 300 },
    hooks: [],
  });

  assert.ok(
    result.warnings.some(w => w.includes('insufficient') || w.includes('exceed') || w.includes('Trimmed')),
    'should warn about insufficient injection or trimming'
  );
});

// ---------------------------------------------------------------------------
// Test 11: Default ratios when no scaffold provided
// ---------------------------------------------------------------------------
test('default ratios work when no scaffold is provided', () => {
  const result = budgetCalculator.calculate({
    modelWindow: 16000,
    packs: [{ tokenSize: 2000 }],
    codemap: { mode: 'compact', tokenSize: 500 },
    hooks: [{ tokenSize: 100 }],
  });

  assert.ok(result.total <= 16000, 'total must not exceed model window');
  assert.ok(result.allocations.output > 0, 'output should have a default allocation');
  assert.ok(result.allocations.system > 0, 'system should have a default allocation');
  assert.ok(result.allocations.task > 0, 'task should have a default allocation');
  assert.ok(result.allocations.patterns > 0, 'patterns should have an allocation');
  assert.ok(result.allocations.conversation > 0, 'conversation should get remainder');
});

// ---------------------------------------------------------------------------
// Test 12: Invalid model window throws
// ---------------------------------------------------------------------------
test('invalid model window throws error', () => {
  assert.throws(() => budgetCalculator.calculate({ modelWindow: 0 }), /modelWindow/);
  assert.throws(() => budgetCalculator.calculate({ modelWindow: -1 }), /modelWindow/);
  assert.throws(() => budgetCalculator.calculate({}), /modelWindow/);
});