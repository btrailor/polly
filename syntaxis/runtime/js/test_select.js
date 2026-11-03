#!/usr/bin/env node
'use strict';

const path = require('path');
const { SyntaxisRuntime } = require('./syntaxis-runtime');

const PACK_DIR = path.resolve(__dirname, '..', '..', 'packs', 'spatial-composition');

async function main() {
  const runtime = new SyntaxisRuntime(PACK_DIR);
  runtime.load();

  const query = 'asymmetric balance composition';
  const budget = 500;
  const result = runtime.select(query, budget);

  console.log('\n=== SyntaxisRuntime.select() result ===');
  console.log(`query:    ${result.query}`);
  console.log(`budget:   ${result.budget}`);
  console.log(`budgetUsed: ${result.budgetUsed}`);
  console.log(`total matched: ${result.total}`);
  console.log(`returned: ${result.entries.length}`);

  const first = result.entries[0];
  console.log('\nTop entry:');
  console.log('  id:', first?.id);
  console.log('  name:', first?.name);
  console.log('  score:', first?.score);
  console.log('  size:', first?.size);
  console.log('  description:', first?.description);

  console.log('\nAll returned entries:');
  for (const e of result.entries) {
    console.log(`  - ${e.id} (${e.name}): score=${e.score}, size=${e.size}`);
  }

  // Assertions
  const assert = (cond, msg) => {
    if (!cond) throw new Error(`ASSERT FAIL: ${msg}`);
  };

  assert(result.entries.length > 0, 'expected at least one matching entry');
  assert(first.id === 'asymmetric-balance', `expected first entry asymmetric-balance, got ${first.id}`);
  assert(result.budgetUsed <= budget, `budgetUsed ${result.budgetUsed} exceeded budget ${budget}`);
  assert(result.total >= result.entries.length, 'total matched should be >= returned count');

  console.log('\nAll assertions passed.');
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
