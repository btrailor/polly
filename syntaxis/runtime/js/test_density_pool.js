/**
 * Regression tests for the mutation-pool density gate.
 *
 * The blend operator is additive, so a dense entry promoted into the live
 * pack makes every blend that uses it denser. Measured 2026-11-03:
 * 13 -> 21 -> 25 -> 32 zones over three generations from one dense parent.
 * The pool gate breaks that compounding.
 *
 * Run: node runtime/js/test_density_pool.js
 */
'use strict';

const path = require('path');
const {
  SyntaxisRuntime,
  SeededRandom,
  crowding,
  DEFAULT_MAX_CROWDING,
} = require('./syntaxis-runtime');

const PACK = path.join(__dirname, '..', '..', 'packs', 'spatial-composition');

let passed = 0;
let failed = 0;

function check(name, condition, detail) {
  if (condition) {
    passed++;
    console.log(`  [PASS] ${name}`);
  } else {
    failed++;
    console.log(`  [FAIL] ${name}${detail ? ' — ' + detail : ''}`);
  }
}

const rt = new SyntaxisRuntime(PACK).load();

console.log('=== density pool gate ===');

// 1. The crowding helper behaves.
{
  const empty = crowding([], 800, 600);
  check('crowding of an empty composition is 0', empty === 0);

  const single = crowding([{ x: 0, y: 0, w: 800, h: 600, role: 'figure' }], 800, 600);
  check('crowding of a single full-canvas zone is 0', single === 0);

  // Two identical full-canvas zones -> every cell stacked -> ~1.0
  const doubled = crowding(
    [
      { x: 0, y: 0, w: 800, h: 600, role: 'figure' },
      { x: 0, y: 0, w: 800, h: 600, role: 'guide' },
    ],
    800, 600
  );
  check('crowding of two identical full-canvas zones is ~1', doubled > 0.95, `got ${doubled}`);

  // Two disjoint halves -> no stacking
  const disjoint = crowding(
    [
      { x: 0, y: 0, w: 400, h: 600, role: 'figure' },
      { x: 400, y: 0, w: 400, h: 600, role: 'guide' },
    ],
    800, 600
  );
  check('crowding of two disjoint zones is 0', disjoint === 0, `got ${disjoint}`);
}

// 2. The pool gate excludes dense entries.
{
  const c = rt.mutate({ count: 4, seed: 42 });
  check('mutate() reports pool size', typeof c.poolSize === 'number');
  check('mutate() reports excluded count', typeof c.poolExcluded === 'number');
  check('pool excludes at least one entry', c.poolExcluded > 0, `excluded ${c.poolExcluded}`);
  check('pool is smaller than the live pack', c.poolSize < 25, `pool ${c.poolSize}`);
}

// 3. No dense entry is ever used as a parent.
{
  const dense = new Set();
  for (const seed of [1, 42, 777, 20261103, 33]) {
    const c = rt.mutate({ count: 20, seed });
    for (const cand of c) {
      for (const p of cand.derivation.parents) {
        if (rt.entryCrowding(p) > DEFAULT_MAX_CROWDING) dense.add(p);
      }
    }
  }
  check('no entry above the crowding ceiling is ever a parent', dense.size === 0,
    [...dense].join(', '));
}

// 4. Pool membership does NOT drift with the mutation seed.
{
  const sizes = new Set();
  const excludedCounts = new Set();
  for (const seed of [1, 42, 777, 20261103, 202645, 33]) {
    const c = rt.mutate({ count: 3, seed });
    sizes.add(c.poolSize);
    excludedCounts.add(c.poolExcluded);
  }
  check('pool size is identical across mutation seeds', sizes.size === 1,
    `saw ${[...sizes].join(', ')}`);
  check('exclusion count is identical across mutation seeds', excludedCounts.size === 1,
    `saw ${[...excludedCounts].join(', ')}`);
}

// 5. The gate can be disabled and loosened.
{
  const off = rt.mutate({ count: 3, seed: 42, maxCrowding: null });
  check('maxCrowding=null disables the gate', off.poolExcluded === 0 && off.poolSize === 25,
    `pool ${off.poolSize}, excluded ${off.poolExcluded}`);

  const loose = rt.mutate({ count: 3, seed: 42, maxCrowding: 1.0 });
  check('maxCrowding=1.0 admits everything', loose.poolExcluded === 0 && loose.poolSize === 25,
    `pool ${loose.poolSize}, excluded ${loose.poolExcluded}`);
}

// 6. Determinism is preserved.
{
  const a = rt.mutate({ count: 6, seed: 31415 });
  const b = rt.mutate({ count: 6, seed: 31415 });
  const sig = (cs) => cs.map((c) => c.derivation.parents.join('+')).join('|');
  check('same seed yields identical candidates', sig(a) === sig(b));
}

// 7. The live pack is unaffected by the gate.
{
  const fs = require('fs');
  const manifest = JSON.parse(fs.readFileSync(path.join(PACK, 'pack.json'), 'utf8'));
  let rendered = 0;
  for (const e of manifest.entries) {
    const entry = rt.get(e.id);
    const rng = SeededRandom(42 + e.id.length * 17);
    if ((entry.apply({}, rng, 800, 600) || []).length) rendered++;
  }
  check('every live entry still renders', rendered === manifest.entries.length,
    `${rendered}/${manifest.entries.length}`);
}

// 8. The gate measurably improves the candidate population.
{
  function gen(poolIds, seed, n) {
    const rng = SeededRandom(seed);
    const out = [];
    const seen = new Set();
    let attempts = 0;
    while (out.length < n && attempts < n * 30) {
      attempts++;
      const a = rng.pick(poolIds);
      const b = rng.pick(poolIds.filter((k) => k !== a));
      const key = [a, b].sort().join('|');
      if (seen.has(key)) continue;
      seen.add(key);
      const cand = rt.blender(rt.get(a), rt.get(b), (seed + out.length * 0x9E3779B9) >>> 0);
      cand.id = `T${out.length}`;
      const r2 = SeededRandom(42 + cand.id.length * 17);
      out.push(crowding(cand.apply({}, r2, 800, 600) || [], 800, 600));
    }
    return out;
  }
  const all = rt.entriesIds({ includeDeprecated: true })
    .filter((id) => typeof rt.get(id).apply === 'function');
  const filtered = all.filter((id) => rt.entryCrowding(id) <= DEFAULT_MAX_CROWDING);
  const unfilteredCrowded = gen(all, 20261103, 120).filter((c) => c > DEFAULT_MAX_CROWDING).length;
  const filteredCrowded = gen(filtered, 20261103, 120).filter((c) => c > DEFAULT_MAX_CROWDING).length;
  check('the gate reduces the crowded-candidate rate', filteredCrowded < unfilteredCrowded,
    `unfiltered ${unfilteredCrowded}/120, filtered ${filteredCrowded}/120`);
}

console.log('');
console.log('=== stage() guards against clobbering an approval ===');
{
  const fs = require('fs');
  const os = require('os');
  const path = require('path');
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'stage-guard-'));

  const cand = rt.mutate({ count: 1, seed: 999999 })[0];
  const f = rt.stage(cand, tmp);
  check('stage() writes a new descriptor', fs.existsSync(f));

  const d = JSON.parse(fs.readFileSync(f, 'utf8'));
  d.approved = true;
  d.approvedAt = new Date().toISOString();
  fs.writeFileSync(f, JSON.stringify(d, null, 2));

  let refused = false;
  try {
    rt.stage(cand, tmp);
  } catch (e) {
    refused = true;
  }
  check('stage() refuses to overwrite an approved descriptor', refused);
  check(
    'the approval survives the refused stage',
    JSON.parse(fs.readFileSync(f, 'utf8')).approved === true
  );

  // An unapproved descriptor may be restaged (a re-run refreshes it).
  const tmp2 = fs.mkdtempSync(path.join(os.tmpdir(), 'stage-guard2-'));
  const c2 = rt.mutate({ count: 1, seed: 888888 })[0];
  rt.stage(c2, tmp2);
  let allowed = true;
  try {
    rt.stage(c2, tmp2);
  } catch (e) {
    allowed = false;
  }
  check('stage() may restage an UNapproved descriptor', allowed);

  fs.rmSync(tmp, { recursive: true, force: true });
  fs.rmSync(tmp2, { recursive: true, force: true });
}

console.log('');
console.log('=== idSeed keeps candidate ids unique per run ===');
{
  const a = rt.mutate({ count: 3, seed: 202645, idSeed: 202645071530 });
  const b = rt.mutate({ count: 3, seed: 202645, idSeed: 202645071531 });
  const idsA = a.map((x) => x.id);
  const idsB = b.map((x) => x.id);
  check(
    'two runs with different idSeeds share no ids',
    idsA.filter((id) => idsB.includes(id)).length === 0,
    `${idsA.join(',')} vs ${idsB.join(',')}`
  );

  const c = rt.mutate({ count: 3, seed: 202645, idSeed: 202645071530 });
  check(
    'the same idSeed reproduces the same ids',
    JSON.stringify(c.map((x) => x.id)) === JSON.stringify(idsA)
  );

  const d = rt.mutate({ count: 2, seed: 31415 });
  check(
    'the default idSeed is the mutation seed',
    d[0].id === 'C-31415-001',
    d[0].id
  );
}

console.log('');
console.log(`passed ${passed}, failed ${failed}`);
if (failed > 0) process.exit(1);
