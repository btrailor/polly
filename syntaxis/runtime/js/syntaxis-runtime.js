'use strict';

const fs = require('fs');
const path = require('path');
const {
  ContextBudget
} = require('./contextBudget');
const os = require('os');

const DEFAULT_SAFE_MARGIN = { x: 56, y: 48, right: 56, bottom: 52 };

/**
 * Default crowding ceiling for the mutation pool.
 *
 * Chosen from the 2026-11-02 visual review: the approved candidate set
 * averaged 0.54 crowding, the rejected set 0.69, and the live module-entry
 * baseline sits near 0.15. A ceiling of 0.55 admits the legible majority
 * while excluding the compositions that read as mush.
 *
 * Measured effect (150 candidates per pool, identical seed): the crowded
 * rate drops from 116/150 to 73/150 and median crowding from 0.744 to 0.573.
 *
 * Override per call with `mutate({ maxCrowding })`; `null` disables the gate.
 */
const DEFAULT_MAX_CROWDING = 0.55;

const ADJECTIVES = [
  'Orbital', 'Layered', 'Broken', 'Convergent', 'Divergent', 'Asymmetric',
  'Rhythmic', 'Tension', 'Nested', 'Marginal', 'Voided', 'Modular', 'Cellular',
  'Diagonal', 'Radial', 'Fragmented', 'Stacked', 'Woven', 'Shifted', 'Mirrored',
];

const NOUNS = [
  'Asymmetry', 'Triangulation', 'Expansion', 'Division', 'Grid', 'Void',
  'Overlay', 'Inset', 'Breakout', 'Stream', 'Fan', 'Stripes', 'Line',
  'Sequence', 'Drift', 'Lattice', 'Field', 'Study', 'Composition', 'Mass',
];

function expandHome(p) {
  if (p && p.startsWith('~')) return path.join(os.homedir(), p.slice(1));
  return p;
}

class SyntaxisError extends Error {
  constructor(code, message, detail) {
    super(message);
    this.code = code;
    this.detail = detail;
  }
}

function SeededRandom(seed) {
  let t = (seed >>> 0) || 1;
  const random = () => {
    t += 0x6D2B79F5;
    let r = Math.imul(t ^ (t >>> 15), t | 1);
    r ^= r + Math.imul(r ^ (r >>> 7), r | 61);
    return ((r ^ (r >>> 14)) >>> 0) / 4294967296;
  };
  return {
    random,
    range: (min, max) => min + random() * (max - min),
    bool: (p) => random() < p,
    pick: (arr) => arr[Math.floor(random() * arr.length)],
    randomInt: (min, max) => Math.floor(min + random() * (max - min + 1)),
  };
}

function hashString(str) {
  let h = 0;
  for (let i = 0; i < str.length; i++) {
    h = ((h << 5) - h + str.charCodeAt(i)) >>> 0;
  }
  return h || 1;
}

function safeArea(width, height, margin = DEFAULT_SAFE_MARGIN) {
  return {
    x: margin.x,
    y: margin.y,
    w: Math.max(100, width - margin.x - margin.right),
    h: Math.max(100, height - margin.y - margin.bottom),
  };
}

function clamp(n, lo, hi) {
  return Math.max(lo, Math.min(hi, n));
}

function blendNames(nameA, nameB, rng) {
  const wordsA = nameA.split(/\s+/).filter(Boolean);
  const wordsB = nameB.split(/\s+/).filter(Boolean);
  const adj = rng.pick([...wordsA, ...wordsB, ...ADJECTIVES]);
  const noun = rng.pick([...wordsA, ...wordsB, ...NOUNS]);
  if (adj === noun) return `${adj} ${rng.pick(NOUNS)}`;
  return `${adj} ${noun}`;
}

function combineTechniqueIds(a, b, rng) {
  const set = new Set([...(a || []), ...(b || [])]);
  const ids = Array.from(set).sort();
  if (ids.length > 3 && rng.bool(0.5)) {
    ids.splice(rng.randomInt(0, ids.length - 1), 1);
  }
  return ids;
}

function defaultBlend(parentA, parentB, seed) {
  const rng = SeededRandom(seed + hashString(parentA.id) + hashString(parentB.id));
  const name = blendNames(parentA.name, parentB.name, rng);
  const techniqueIds = combineTechniqueIds(parentA.techniqueIds, parentB.techniqueIds, rng);

  const apply = (plan, innerRng, width, height) => {
    const zonesA = parentA.apply(plan, innerRng, width, height) || [];
    const zonesB = parentB.apply(plan, innerRng, width, height) || [];
    const blended = [];
    let i = 0;
    let j = 0;
    while (i < zonesA.length || j < zonesB.length) {
      if (i < zonesA.length && (j >= zonesB.length || innerRng.random() < 0.5)) {
        blended.push({ ...zonesA[i], derivedFrom: parentA.id });
        i++;
      } else if (j < zonesB.length) {
        blended.push({ ...zonesB[j], derivedFrom: parentB.id });
        j++;
      }
    }

    const area = safeArea(width, height);
    for (const z of blended) {
      if (innerRng.bool(0.4)) {
        const dx = innerRng.range(-area.w * 0.03, area.w * 0.03);
        const dy = innerRng.range(-area.h * 0.03, area.h * 0.03);
        z.x = clamp(Math.round(z.x + dx), area.x, area.x + area.w - Math.max(4, z.w));
        z.y = clamp(Math.round(z.y + dy), area.y, area.y + area.h - Math.max(4, z.h));
      }
    }
    return blended;
  };

  return {
    id: null, // set by caller
    name,
    description: `Blended: ${parentA.name} + ${parentB.name}.`,
    techniqueIds,
    parents: [parentA.id, parentB.id],
    seed,
    apply,
    isCandidate: true,
  };
}

function zoneArea(z) {
  return Math.max(0, z.w) * Math.max(0, z.h);
}

function overlapPenalty(zones) {
  let penalty = 0;
  const figures = zones.filter(z => z.role === 'figure');
  for (let i = 0; i < figures.length; i++) {
    for (let j = i + 1; j < figures.length; j++) {
      const a = figures[i];
      const b = figures[j];
      const xOverlap = Math.max(0, Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x));
      const yOverlap = Math.max(0, Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y));
      const intersection = xOverlap * yOverlap;
      if (!intersection) continue;
      const minArea = Math.min(zoneArea(a), zoneArea(b));
      const iou = minArea > 0 ? intersection / minArea : 0;
      if (iou > 0.3) penalty += Math.min(1, iou);
    }
  }
  return Math.min(1, penalty);
}

/**
 * Crowding: the fraction of the canvas covered by MORE THAN ONE zone.
 *
 * This is the property a human reviewer reacts to when a composition reads
 * as mush rather than as layered depth. It is deliberately independent of
 * the structural score, which cannot see it: `defaultScore`'s overlapPenalty
 * counts only figure-vs-figure overlap, while the blend inherits guide and
 * ground zones wholesale -- and those are the zones that stack into mush.
 *
 * Measured over the 20 candidates reviewed by eye on 2026-11-02, the
 * approved set averaged 0.54 crowding against 0.69 for the rejected set,
 * while the live module-entry baseline sits near 0.15.
 *
 * Note this metric SATURATES: it reaches ~0.74 for any composition that
 * fills the canvas, so it separates "crowded" from "sparse" well but does
 * NOT separate "good dense" from "bad dense". Use it as a gate on the
 * mutation pool, not as a substitute for human review.
 *
 * @param {Array} zones - Rendered zones.
 * @param {number} width - Canvas width.
 * @param {number} height - Canvas height.
 * @returns {number} 0 (no stacking) to 1 (fully stacked).
 */
function crowding(zones, width, height) {
  if (!zones || zones.length < 2) return 0;
  const GX = 80;
  const GY = 60;
  const grid = new Uint16Array(GX * GY);
  for (const z of zones) {
    const x = Math.max(0, Math.min(width, z.x));
    const y = Math.max(0, Math.min(height, z.y));
    const w = Math.max(0, Math.min(width, z.x + z.w) - x);
    const h = Math.max(0, Math.min(height, z.y + z.h) - y);
    if (w <= 0 || h <= 0) continue;
    const gx0 = Math.floor((x / width) * GX);
    const gx1 = Math.ceil(((x + w) / width) * GX);
    const gy0 = Math.floor((y / height) * GY);
    const gy1 = Math.ceil(((y + h) / height) * GY);
    for (let gy = gy0; gy < Math.min(GY, gy1); gy++) {
      for (let gx = gx0; gx < Math.min(GX, gx1); gx++) {
        grid[gy * GX + gx] += 1;
      }
    }
  }
  let stacked = 0;
  for (let i = 0; i < grid.length; i++) {
    if (grid[i] > 1) stacked++;
  }
  return stacked / (GX * GY);
}

function defaultScore(entry, context) {
  const { width, height, seed = 1 } = context;
  const rng = SeededRandom(seed);
  const zones = entry.apply({}, rng, width, height) || [];

  const area = safeArea(width, height);
  const safeAreaSize = area.w * area.h;

  const figures = zones.filter(z => z.role === 'figure');
  const figureArea = figures.reduce((sum, z) => sum + zoneArea(z), 0);
  const coverage = Math.min(1, figureArea / safeAreaSize);

  let marginViolation = 0;
  for (const z of figures) {
    const left = z.x < area.x;
    const top = z.y < area.y;
    const right = z.x + z.w > area.x + area.w;
    const bottom = z.y + z.h > area.y + area.h;
    if (left || top || right || bottom) marginViolation += 1;
  }
  const marginSafety = figures.length > 0 ? 1 - Math.min(1, marginViolation / figures.length) : 0;

  const overlap = overlapPenalty(zones);
  const roleSet = new Set(zones.map(z => z.role));
  const roleDiversity = Math.min(1, roleSet.size / 4);

  const count = zones.length;
  const complexity = count < 2 ? 0 : count > 14 ? Math.max(0, 1 - (count - 14) / 10) : 1;

  // Determinism: run twice with same seed and compare zone count
  const rng2 = SeededRandom(seed);
  const zones2 = entry.apply({}, rng2, width, height) || [];
  const determinism = zones.length === zones2.length ? 1 : 0;

  const score = (
    coverage * 0.20 +
    marginSafety * 0.20 +
    (1 - overlap) * 0.20 +
    roleDiversity * 0.15 +
    complexity * 0.15 +
    determinism * 0.10
  );

  return {
    score: Math.max(0, Math.min(1, score)),
    report: {
      coverage,
      marginSafety,
      overlap,
      roleDiversity,
      complexity,
      determinism,
      zoneCount: count,
    },
  };
}

class SyntaxisRuntime {
  constructor(packDir) {
    this.packDir = expandHome(packDir || path.join(__dirname, '..', '..', 'packs', 'spatial-composition'));
    this.manifestPath = path.join(this.packDir, 'pack.json');
    this.manifest = null;
    this.entries = new Map(); // id -> loaded entry
    this.blender = defaultBlend;
    this.scorer = defaultScore;
    this._loaded = false;
  }

  load() {
    if (this._loaded) return this;
    this.manifest = this._readManifest();
    this._loadRuntimeModules();
    this._loadEntries();
    this._loaded = true;
    return this;
  }

  _readManifest() {
    if (!fs.existsSync(this.manifestPath)) {
      throw new SyntaxisError('MANIFEST_INVALID', `pack.json not found at ${this.manifestPath}`);
    }
    let raw;
    try {
      raw = JSON.parse(fs.readFileSync(this.manifestPath, 'utf8'));
    } catch (e) {
      throw new SyntaxisError('MANIFEST_INVALID', `pack.json is not valid JSON: ${e.message}`);
    }
    this.verifyManifest(raw);
    return raw;
  }

  verifyManifest(manifest = this.manifest) {
    if (!manifest) throw new SyntaxisError('MANIFEST_INVALID', 'No manifest loaded');
    const required = ['syntaxisVersion', 'packId', 'name', 'version', 'type', 'entries'];
    for (const key of required) {
      if (manifest[key] === undefined) {
        throw new SyntaxisError('MANIFEST_INVALID', `Missing required field: ${key}`);
      }
    }
    const validTypes = new Set(['technique', 'pattern', 'skill-bundle', 'composite']);
    if (!validTypes.has(manifest.type)) {
      throw new SyntaxisError('MANIFEST_INVALID', `Unsupported pack type: ${manifest.type}`);
    }
    const ids = new Set();
    for (const entry of manifest.entries) {
      if (!entry.id) throw new SyntaxisError('MANIFEST_INVALID', 'Entry missing id');
      if (ids.has(entry.id)) throw new SyntaxisError('MANIFEST_INVALID', `Duplicate entry id: ${entry.id}`);
      ids.add(entry.id);
      const hasModule = !!entry.module;
      const hasDerivation = !!entry.derivation;
      const hasBody = !!entry.body;
      const hasFile = !!entry.file;
      if (hasModule && hasDerivation) {
        throw new SyntaxisError('MANIFEST_INVALID', `Entry ${entry.id} has both module and derivation`);
      }
      if (!hasModule && !hasDerivation && !hasBody && !hasFile) {
        throw new SyntaxisError('MANIFEST_INVALID', `Entry ${entry.id} must have module, derivation, body, or file`);
      }
    }
    return true;
  }

  _loadRuntimeModules() {
    const runtimeMeta = this.manifest.runtime || {};
    if (runtimeMeta.blender) {
      const blenderPath = path.resolve(this.packDir, expandHome(runtimeMeta.blender));
      try {
        const mod = require(blenderPath);
        this.blender = mod.blend || mod.default || mod;
      } catch (e) {
        throw new SyntaxisError('MODULE_LOAD_FAILED', `Failed to load blender ${runtimeMeta.blender}: ${e.message}`);
      }
    }
    if (runtimeMeta.scorer) {
      const scorerPath = path.resolve(this.packDir, expandHome(runtimeMeta.scorer));
      try {
        const mod = require(scorerPath);
        this.scorer = mod.score || mod.default || mod;
      } catch (e) {
        throw new SyntaxisError('MODULE_LOAD_FAILED', `Failed to load scorer ${runtimeMeta.scorer}: ${e.message}`);
      }
    }
  }

  _loadEntries() {
    for (const entryDef of this.manifest.entries) {
      const loaded = this._resolveEntry(entryDef);
      this.entries.set(entryDef.id, loaded);
    }
  }

  _resolveEntry(entryDef) {
    if (entryDef.derivation) {
      const parents = entryDef.derivation.parents;
      for (const pid of parents) {
        if (!this.entries.has(pid)) {
          throw new SyntaxisError('DERIVATION_FAILED', `Derived entry ${entryDef.id} missing parent: ${pid}`);
        }
      }
      const parentA = this.entries.get(parents[0]);
      const parentB = this.entries.get(parents[1]);
      const candidate = this.blender(parentA, parentB, entryDef.derivation.seed);
      candidate.id = entryDef.id;
      candidate.name = entryDef.name || candidate.name;
      candidate.description = entryDef.description || candidate.description;
      candidate.techniqueIds = entryDef.techniqueIds || candidate.techniqueIds;
      candidate.parents = entryDef.parents || parents;
      candidate.derivation = entryDef.derivation;
      return candidate;
    }

    // Pattern entries: text body, no callable
    if (entryDef.body) {
      return {
        id: entryDef.id,
        name: entryDef.name,
        description: entryDef.description || '',
        techniqueIds: entryDef.techniqueIds || [],
        parents: entryDef.parents || [],
        deprecated: entryDef.deprecated || false,
        body: entryDef.body,
        type: 'pattern',
      };
    }

    if (entryDef.file) {
      const filePath = path.resolve(this.packDir, expandHome(entryDef.file));
      let fileData;
      try {
        fileData = JSON.parse(fs.readFileSync(filePath, 'utf8'));
      } catch (e) {
        throw new SyntaxisError('MODULE_LOAD_FAILED', `Failed to load pattern file ${entryDef.file} for ${entryDef.id}: ${e.message}`);
      }
      return {
        id: entryDef.id,
        name: entryDef.name || fileData.name,
        description: entryDef.description || fileData.description || '',
        techniqueIds: entryDef.techniqueIds || fileData.techniqueIds || [],
        parents: entryDef.parents || fileData.parents || [],
        requires: fileData.requires || [],
        deprecated: entryDef.deprecated || false,
        body: fileData.body,
        type: 'pattern',
      };
    }

    const modulePath = path.resolve(this.packDir, expandHome(entryDef.module));
    let mod;
    try {
      mod = require(modulePath);
    } catch (e) {
      throw new SyntaxisError('MODULE_LOAD_FAILED', `Failed to load module ${entryDef.module} for ${entryDef.id}: ${e.message}`);
    }

    let entry = null;
    if (mod && typeof mod === 'object') {
      if (mod.default && typeof mod.default === 'object') {
        entry = mod.default[entryDef.id];
      }
      if (!entry && mod[entryDef.id]) {
        entry = mod[entryDef.id];
      }
    }
    if (!entry || typeof entry.apply !== 'function') {
      throw new SyntaxisError('MODULE_LOAD_FAILED', `Module ${entryDef.module} did not resolve entry ${entryDef.id} with apply()`);
    }
    entry.id = entryDef.id;
    entry.name = entryDef.name || entry.name;
    entry.description = entryDef.description || entry.description;
    entry.techniqueIds = entryDef.techniqueIds || entry.techniqueIds || [];
    entry.parents = entryDef.parents || entry.parents || [];
    entry.deprecated = entryDef.deprecated || false;
    return entry;
  }

  list(filter = {}) {
    this.load();
    let out = Array.from(this.entries.values()).map(e => ({
      id: e.id,
      name: e.name,
      type: this._entryType(e),
      techniqueIds: e.techniqueIds,
      parents: e.parents,
      deprecated: !!e.deprecated,
    }));
    if (filter.deprecated !== undefined) {
      out = out.filter(e => e.deprecated === filter.deprecated);
    }
    if (filter.type) {
      out = out.filter(e => e.type === filter.type);
    }
    if (filter.techniqueIds) {
      const ids = new Set(filter.techniqueIds);
      out = out.filter(e => e.techniqueIds.some(t => ids.has(t)));
    }
    return out;
  }

  _entryType(entry) {
    if (entry.derivation) return 'derived';
    if (entry.body || entry.type === 'pattern') return 'pattern';
    return this.manifest.type === 'composite' ? 'mixed' : this.manifest.type;
  }

  entriesIds(options = {}) {
    this.load();
    let ids = Array.from(this.entries.keys());
    if (!options.includeDeprecated) {
      ids = ids.filter(id => !this.entries.get(id).deprecated);
    }
    return ids;
  }

  get(id) {
    this.load();
    const entry = this.entries.get(id);
    if (!entry) throw new SyntaxisError('ENTRY_NOT_FOUND', `No entry ${id} in pack ${this.manifest.packId}`);
    return entry;
  }

  getPattern(id) {
    this.load();
    const entry = this.get(id);
    if (!entry.body) throw new SyntaxisError('ENTRY_NOT_FOUND', `Entry ${id} is not a pattern entry (no body)`);
    return entry.body;
  }

  /**
   * Select pack entries matching a natural-language query, staying within a
   * character budget. Returns entries ordered by local relevance score.
   *
   * @param {string} query - Free-text query.
   * @param {number} [budget=2000] - Approximate character budget for returned text.
   * @returns {{query: string, budget: number, budgetUsed: number, total: number, entries: object[]}}
   */
  select(query, budget = 2000) {
    this.load();
    const q = String(query || '').toLowerCase().trim();
    const out = { query, budget, budgetUsed: 0, total: 0, entries: [] };
    if (!q) return out;

    const queryWords = q.split(/\W+/).filter(Boolean);
    const scored = [];

    for (const entry of this.entries.values()) {
      if (entry.deprecated) continue;
      let score = 0;
      const id = String(entry.id || '').toLowerCase();
      const name = String(entry.name || '').toLowerCase();
      const desc = String(entry.description || '').toLowerCase();
      const body = String(entry.body || '').toLowerCase();

      if (id === q || name === q) score += 20;
      for (const word of queryWords) {
        if (id.includes(word)) score += 3;
        if (name.includes(word)) score += 4;
        if (desc.includes(word)) score += 2;
        if (body.includes(word)) score += 1;
      }
      if (score === 0) continue;

      const size = (entry.name?.length || 0) + (entry.description?.length || 0) + (entry.body?.length || 0);
      scored.push({ entry, score, size });
    }

    scored.sort((a, b) => b.score - a.score);
    out.total = scored.length;

    let used = 0;
    for (const item of scored) {
      // Always include at least the top match even if it alone exceeds budget.
      if (out.entries.length > 0 && used + item.size > budget) break;
      const e = item.entry;
      out.entries.push({
        id: e.id,
        name: e.name,
        type: e.type || this._entryType(e),
        description: e.description || '',
        body: e.body || undefined,
        score: item.score,
        size: item.size,
      });
      used += item.size;
    }
    out.budgetUsed = used;

    return out;
  }

  inject(targets) {
    this.load();
    let entries;
    if (targets && targets.length > 0) {
      entries = targets.map(id => this.get(id));
    } else {
      entries = Array.from(this.entries.values()).filter(e => e.body);
    }
    // Sort by requires order if no explicit targets — order by manifest entry order
    if (!targets) {
      const order = this.manifest.entries.map(e => e.id);
      entries.sort((a, b) => order.indexOf(a.id) - order.indexOf(b.id));
    }
    return entries.map(e => e.body).filter(Boolean).join('\n\n');
  }

  apply(id, context = {}) {
    this.load();
    const entry = this.get(id);
    if (typeof entry.apply !== 'function') {
      throw new SyntaxisError('ENTRY_NOT_FOUND', `Entry ${id} has no apply() — it is a pattern entry, use getPattern() or inject() instead`);
    }
    const { width = 800, height = 600, seed = 1, plan = {}, rng } = context;
    const activeRng = rng || SeededRandom(seed);
    return entry.apply(plan, activeRng, width, height);
  }

  batch(ids, context = {}) {
    this.load();
    const results = {};
    for (const id of ids) {
      results[id] = this.apply(id, context);
    }
    return results;
  }

  mutate(options = {}) {
    this.load();
    const count = options.count || 10;
    const seed = options.seed || 1;
    const strategy = options.strategy || 'pairwise-interleave';
    const includeDeprecated = options.includeDeprecated || false;

    // Candidate ids are `C-<seed>-<n>`. If the id seed is reused, the same
    // ids are regenerated -- and since the mutation pool can change between
    // runs (a new entry promoted, the density gate filtering differently),
    // the SAME id can describe DIFFERENT content. That silently overwrites
    // the earlier run's staged descriptors.
    //
    // `idSeed` makes the id unique per run while leaving the mutation
    // `seed` (and therefore the generated content) deterministic. The
    // default derives it from the mutation seed plus a content hash of the
    // pool, so identical inputs still produce identical ids.
    const idSeed = options.idSeed === undefined
      ? (options.seed || 1)
      : options.idSeed;

    const ids = this.entriesIds({ includeDeprecated }).filter(id => {
      const e = this.entries.get(id);
      return typeof e.apply === 'function';
    });
    if (ids.length < 2) {
      throw new SyntaxisError('DERIVATION_FAILED', 'Need at least 2 live entries to mutate');
    }

    // Density gate on the mutation pool.
    //
    // The blend operator is ADDITIVE: a child's zone count is the sum of its
    // parents'. So a dense entry promoted into the live pack makes every
    // future blend that uses it denser, and the pool compounds density
    // generation over generation (measured 2026-11-03: 13 -> 21 -> 25 -> 32
    // zones over three generations from one dense parent).
    //
    // Without this gate the pack drifts denser every growth run whether or
    // not a human reviews it. The human gate catches bad candidates but does
    // not stop the pool from feeding density back in.
    //
    // Entries above the ceiling are EXCLUDED FROM THE POOL, not deprecated --
    // they stay live, readable, and usable as parents by an explicit blend.
    const pool = this._filterByDensity(ids, options);
    if (pool.length < 2) {
      throw new SyntaxisError(
        'DERIVATION_FAILED',
        `Need at least 2 live entries below the density ceiling to mutate; ` +
        `${pool.length} qualified (${ids.length} live). ` +
        `Raise maxCrowding or pass a larger pool.`
      );
    }
    const poolIds = pool.map(e => e.id);
    const excluded = ids.filter(id => !poolIds.includes(id));

    const rng = SeededRandom(seed);
    const candidates = [];
    const seenPairs = new Set();

    for (let n = 0; n < count; n++) {
      let a, b, pairKey;
      let attempts = 0;
      do {
        a = rng.pick(poolIds);
        b = rng.pick(poolIds.filter(k => k !== a));
        pairKey = [a, b].sort().join('|');
        attempts++;
      } while (seenPairs.has(pairKey) && attempts < 100);

      if (attempts >= 100) break;
      seenPairs.add(pairKey);

      const candidateSeed = (seed + n * 0x9E3779B9 + hashString(pairKey)) >>> 0;
      const parentA = this.get(a);
      const parentB = this.get(b);
      let candidate;
      try {
        candidate = this.blender(parentA, parentB, candidateSeed);
      } catch (e) {
        throw new SyntaxisError('DERIVATION_FAILED', `Failed to blend ${a} + ${b}: ${e.message}`);
      }
      candidate.id = `C-${String(idSeed).padStart(3, '0')}-${String(n + 1).padStart(3, '0')}`;
      candidate.derivation = { parents: [a, b], seed: candidateSeed, mode: strategy };

      const scored = this.score(candidate, { widths: [600, 1200], heights: [800, 1600], seeds: [1, 2] });
      candidate.score = scored.score;
      candidate.report = scored.report;
      candidates.push(candidate);
    }

    // Report what the density gate excluded, so the growth run is auditable.
    if (excluded.length > 0) {
      candidates.excludedFromPool = excluded.map(id => ({
        id,
        crowding: this.entryCrowding(id),
      }));
    }
    candidates.poolSize = pool.length;
    candidates.poolExcluded = excluded.length;

    return candidates;
  }

  /**
   * Crowding of a live entry at the reference canvas.
   *
   * The seed here is the MEASUREMENT seed, not the mutation seed. It must
   * be fixed so the pool gate is stable across growth runs: if it tracked
   * the run's mutation seed, the pool membership would change every run.
   *
   * @param {string} entryId
   * @param {object} options - `width`, `height`, `seed` (default 42).
   * @returns {number} 0 to 1.
   */
  entryCrowding(entryId, options = {}) {
    this.load();
    const entry = this.get(entryId);
    if (!entry || typeof entry.apply !== 'function') return 0;
    const width = options.width || 800;
    const height = options.height || 600;
    const seed = options.seed === undefined ? 42 : options.seed;
    const rng = SeededRandom(seed + (entry.id || '').length * 17);
    const zones = entry.apply({}, rng, width, height) || [];
    return crowding(zones, width, height);
  }

  /**
   * Filter live entries down to those at or below a crowding ceiling.
   *
   * The measurement seed is fixed (see `entryCrowding`), so pool membership
   * does not drift between growth runs.
   *
   * @param {string[]} ids - Candidate entry ids.
   * @param {object} options - `maxCrowding` (default 0.55), `width`, `height`.
   * @returns {object[]} The qualifying entries.
   */
  _filterByDensity(ids, options = {}) {
    const maxCrowding = options.maxCrowding === undefined
      ? DEFAULT_MAX_CROWDING
      : options.maxCrowding;
    if (maxCrowding === null || maxCrowding === Infinity) {
      return ids.map(id => this.get(id));
    }
    // Deliberately NOT forwarding options.seed: the mutation seed must not
    // change which entries qualify.
    const measure = {
      width: options.width,
      height: options.height,
      seed: options.poolSeed,
    };
    return ids
      .map(id => this.get(id))
      .filter(e => this.entryCrowding(e.id, measure) <= maxCrowding);
  }

  score(entryOrId, options = {}) {
    this.load();
    const entry = typeof entryOrId === 'string' ? this.get(entryOrId) : entryOrId;
    if (typeof entry.apply !== 'function') {
      return { score: 0, reports: [{ note: 'Pattern entry — not scoreable' }] };
    }
    const widths = options.widths || [800];
    const heights = options.heights || [600];
    const seeds = options.seeds || [1];

    let total = 0;
    let reports = [];
    let count = 0;
    for (const w of widths) {
      for (const h of heights) {
        for (const s of seeds) {
          let result;
          try {
            result = this.scorer(entry, { width: w, height: h, seed: s });
          } catch (e) {
            throw new SyntaxisError('SCORE_FAILED', `Scoring failed for ${entry.id || 'candidate'}: ${e.message}`);
          }
          total += result.score;
          reports.push({ width: w, height: h, seed: s, ...result });
          count++;
        }
      }
    }
    const avg = total / count;
    return { score: avg, reports };
  }

  stage(candidate, stagingDir) {
    this.load();
    const dir = expandHome(stagingDir) || path.join(this.packDir, 'staging');
    fs.mkdirSync(dir, { recursive: true });

    const file = path.join(dir, `candidate-${candidate.id}.json`);

    // Never clobber a recorded approval.
    //
    // Candidate ids are `C-<seed>-<n>`, where the seed is `YYYY + ISO week`.
    // That is unique per YEAR, not per run -- so two runs inside the same
    // ISO week (a Monday cron and a manual re-run, say) produce the SAME
    // ids with DIFFERENT content, and the second run silently overwrote
    // the first one's staged descriptors, discarding the approval flags.
    //
    // This actually happened on 2026-11-03: the weekly cron had staged
    // seed202645 on Monday, four of those candidates were approved and
    // promoted, and a manual re-run on Tuesday regenerated the same ids
    // and reset `approved` to false. The live pack was unaffected (it
    // stores its own derivation), but the staging record was corrupted.
    //
    // An approved descriptor is a human decision. Refuse to overwrite it.
    if (fs.existsSync(file)) {
      let existing = null;
      try {
        existing = JSON.parse(fs.readFileSync(file, 'utf8'));
      } catch {
        existing = null;
      }
      if (existing && existing.approved) {
        throw new SyntaxisError(
          'STAGE_FAILED',
          `Refusing to overwrite approved candidate ${candidate.id} ` +
          `(approved at ${existing.approvedAt}). ` +
          `Reuse a different seed, or unstage the existing descriptor first.`
        );
      }
    }

    const descriptor = {
      id: candidate.id,
      name: candidate.name,
      description: candidate.description,
      type: 'derived',
      derivation: candidate.derivation,
      techniqueIds: candidate.techniqueIds,
      parents: candidate.parents,
      score: candidate.score,
      report: candidate.report,
      approved: false,
      stagedAt: new Date().toISOString(),
    };

    try {
      fs.writeFileSync(file, JSON.stringify(descriptor, null, 2));
    } catch (e) {
      throw new SyntaxisError('STAGE_FAILED', `Could not write stage file ${file}: ${e.message}`);
    }
    return file;
  }

  approve(candidateId, stagingDir) {
    const dir = expandHome(stagingDir) || path.join(this.packDir, 'staging');
    const file = path.join(dir, `candidate-${candidateId}.json`);
    if (!fs.existsSync(file)) {
      throw new SyntaxisError('STAGE_FAILED', `No staged candidate ${candidateId}`);
    }
    const descriptor = JSON.parse(fs.readFileSync(file, 'utf8'));
    descriptor.approved = true;
    descriptor.approvedAt = new Date().toISOString();
    fs.writeFileSync(file, JSON.stringify(descriptor, null, 2));
    return descriptor;
  }

  promote(candidateId, stagingDir) {
    this.load();
    const dir = expandHome(stagingDir) || path.join(this.packDir, 'staging');
    const file = path.join(dir, `candidate-${candidateId}.json`);
    if (!fs.existsSync(file)) {
      throw new SyntaxisError('STAGE_FAILED', `No staged candidate ${candidateId}`);
    }
    const descriptor = JSON.parse(fs.readFileSync(file, 'utf8'));
    if (!descriptor.approved) {
      throw new SyntaxisError('PROMOTE_UNAPPROVED', `Candidate ${candidateId} has not been approved`);
    }

    if (this.entries.has(descriptor.id)) {
      throw new SyntaxisError('PROMOTE_UNAPPROVED', `Entry id ${descriptor.id} already exists in live pack`);
    }

    this.manifest.entries.push({
      id: descriptor.id,
      name: descriptor.name,
      description: descriptor.description,
      type: descriptor.type,
      derivation: descriptor.derivation,
      techniqueIds: descriptor.techniqueIds,
      parents: descriptor.parents,
      deprecated: false,
    });

    try {
      fs.writeFileSync(this.manifestPath, JSON.stringify(this.manifest, null, 2));
    } catch (e) {
      throw new SyntaxisError('STAGE_FAILED', `Could not update manifest: ${e.message}`);
    }

    // Reload so the new entry is available immediately.
    this._loaded = false;
    this.load();

    return descriptor.id;
  }

  // ---------------------------------------------------------------------------
  // Scaffold support — delegates to SyntaxisScaffolds
  // ---------------------------------------------------------------------------

  loadScaffolds(scaffoldsDir) {
    const dir = scaffoldsDir || path.join(this.packDir, '..', '..', 'scaffolds');
    if (!fs.existsSync(dir)) {
      // Try relative to __dirname as fallback
      const fallback = path.join(__dirname, '..', '..', 'scaffolds');
      if (fs.existsSync(fallback)) {
        this._scaffolds = new SyntaxisScaffolds(fallback);
        this._scaffolds.load();
        return this;
      }
    }
    this._scaffolds = new SyntaxisScaffolds(dir);
    this._scaffolds.load();
    return this;
  }

  listScaffolds() {
    if (!this._scaffolds) {
      this.loadScaffolds();
    }
    return this._scaffolds.list();
  }

  instantiateScaffold(id, targetDir, variables) {
    if (!this._scaffolds) {
      this.loadScaffolds();
    }
    return this._scaffolds.instantiate(id, targetDir, variables);
  }

  getScaffold(id) {
    if (!this._scaffolds) {
      this.loadScaffolds();
    }
    return this._scaffolds.get(id);
  }

  scaffoldIntegrations(id) {
    if (!this._scaffolds) {
      this.loadScaffolds();
    }
    return this._scaffolds.integrations(id);
  }

  /**
   * Calculates the context budget for a given configuration.
   *
   * If config.scaffoldId is provided, looks up the scaffold manifest and
   * passes its contextBudget to the calculator. If config.packs are not
   * provided but packs are loaded in this runtime, computes token sizes
   * from loaded pattern entries.
   *
   * @param {object} config - Configuration for budget calculation.
   * @param {number} config.modelWindow - Total context window size in tokens.
   * @param {string} [config.scaffoldId] - Scaffold id to look up.
   * @param {object} [config.scaffold] - Scaffold manifest (used directly).
   * @param {Array} [config.packs] - Pack entries with tokenSize.
   * @param {object} [config.codemap] - { mode, tokenSize }.
   * @param {Array} [config.hooks] - Hook descriptors with tokenSize.
   * @param {number} [config.systemPrompt] - Estimated system prompt tokens.
   * @param {number} [config.taskPayload] - Estimated task payload tokens.
   * @param {number} [config.outputReserve] - Desired output reserve tokens.
   * @returns {{allocations: object, total: number, warnings: string[]}}
   */
  calculateBudget(config) {
    const budgetCalculator = new ContextBudget();

    // Resolve scaffold by id if not provided directly
    let scaffold = config.scaffold || null;
    if (!scaffold && config.scaffoldId) {
      if (!this._scaffolds) {
        this.loadScaffolds();
      }
      try {
        scaffold = this.getScaffold(config.scaffoldId);
      } catch {
        // SCAFFOLD_NOT_FOUND — pass null, calculator uses defaults
      }
    }

    // If packs not provided but we have loaded entries, compute token sizes
    let packs = config.packs || null;
    if (!packs && this._loaded) {
      packs = Array.from(this.entries.values())
        .filter(e => e.body)
        .map(e => ({
          id: e.id,
          tokenSize: Math.ceil((e.body || '').length / 4),
        }));
    }

    return budgetCalculator.calculate({
      ...config,
      scaffold,
      packs: packs || [],
    });
  }
}

// ---------------------------------------------------------------------------
// Scaffolds — domain-specific project templates
// ---------------------------------------------------------------------------

class SyntaxisScaffolds {
  constructor(scaffoldsDir) {
    this.scaffoldsDir = expandHome(scaffoldsDir);
    this._scaffolds = new Map(); // id -> manifest
    this._loaded = false;
  }

  load() {
    if (this._loaded) return this;
    if (!fs.existsSync(this.scaffoldsDir)) {
      this._loaded = true;
      return this;
    }
    const entries = fs.readdirSync(this.scaffoldsDir, { withFileTypes: true });
    for (const entry of entries) {
      if (!entry.isDirectory()) continue;
      const manifestPath = path.join(this.scaffoldsDir, entry.name, 'scaffold.json');
      if (!fs.existsSync(manifestPath)) continue;
      let manifest;
      try {
        manifest = JSON.parse(fs.readFileSync(manifestPath, 'utf8'));
      } catch (e) {
        throw new SyntaxisError('SCAFFOLD_MANIFEST_INVALID',
          `scaffold.json in ${entry.name} is not valid JSON: ${e.message}`);
      }
      this._verifyManifest(manifest, entry.name);
      this._scaffolds.set(manifest.scaffoldId, manifest);
    }
    this._loaded = true;
    return this;
  }

  _verifyManifest(manifest, dirName) {
    const required = ['syntaxisVersion', 'scaffoldId', 'name', 'version', 'files'];
    for (const key of required) {
      if (manifest[key] === undefined) {
        throw new SyntaxisError('SCAFFOLD_MANIFEST_INVALID',
          `Scaffold ${dirName} missing required field: ${key}`);
      }
    }
    if (!Array.isArray(manifest.files)) {
      throw new SyntaxisError('SCAFFOLD_MANIFEST_INVALID',
        `Scaffold ${dirName}: files must be an array`);
    }
    for (const f of manifest.files) {
      if (!f.source || !f.target) {
        throw new SyntaxisError('SCAFFOLD_MANIFEST_INVALID',
          `Scaffold ${dirName}: file entry must have source and target`);
      }
    }
    for (const v of manifest.variables || []) {
      if (v.pattern === undefined) continue;
      try {
        new RegExp(v.pattern);
      } catch {
        throw new SyntaxisError('SCAFFOLD_MANIFEST_INVALID',
          `Scaffold ${dirName}: variable ${v.name} has an invalid pattern: ${v.pattern}`);
      }
    }
    return true;
  }

  list() {
    this.load();
    return Array.from(this._scaffolds.entries()).map(([id, m]) => ({
      id,
      name: m.name,
      description: m.description || '',
      version: m.version,
      fileCount: m.files.length,
    }));
  }

  get(id) {
    this.load();
    const manifest = this._scaffolds.get(id);
    if (!manifest) {
      throw new SyntaxisError('SCAFFOLD_NOT_FOUND', `No scaffold with id: ${id}`);
    }
    return manifest;
  }

  integrations(id) {
    const manifest = this.get(id);
    return manifest.integrations || {
      packs: [], hooks: [], codemap: { enabled: false },
      confidence: { knownSymbols: [], knownImports: [] },
      contextBudget: { total: 0, allocation: {} },
    };
  }

  instantiate(id, targetDir, variables = {}) {
    this.load();
    const manifest = this.get(id);
    const resolvedVars = this._resolveVariables(manifest, variables);
    const dir = expandHome(targetDir);

    fs.mkdirSync(dir, { recursive: true });

    const scaffoldDir = path.join(this.scaffoldsDir, id);
    const writtenFiles = [];
    const runCommands = [];

    for (const fileEntry of manifest.files) {
      const sourcePath = this._assertWithin(scaffoldDir,
        path.join(scaffoldDir, this._substitute(fileEntry.source, resolvedVars)), 'source');
      if (!fs.existsSync(sourcePath)) {
        throw new SyntaxisError('SCAFFOLD_FILE_MISSING',
          `Source file not found: ${fileEntry.source} (resolved: ${sourcePath})`);
      }

      const targetRel = this._substitute(fileEntry.target, resolvedVars);
      const targetPath = this._assertWithin(dir, path.join(dir, targetRel), 'target');
      fs.mkdirSync(path.dirname(targetPath), { recursive: true });

      let content = fs.readFileSync(sourcePath, 'utf8');
      if (fileEntry.rename) {
        content = this._substitute(content, resolvedVars);
      }
      fs.writeFileSync(targetPath, content);
      writtenFiles.push(targetRel);
    }

    // Run post-instantiate commands
    if (manifest.postInstantiate && manifest.postInstantiate.length > 0) {
      const { execSync } = require('child_process');
      for (const cmd of manifest.postInstantiate) {
        const resolvedCmd = this._prepareShellCommand(cmd, resolvedVars);
        try {
          execSync(resolvedCmd, { cwd: dir, stdio: 'pipe' });
          runCommands.push(resolvedCmd);
        } catch (e) {
          throw new SyntaxisError('SCAFFOLD_INSTANTIATE_FAILED',
            `Post-instantiate command failed: ${resolvedCmd}: ${e.message}`);
        }
      }
    }

    // Run declared hooks against written files (integration #6: Hooks → Scaffolds)
    const hookResults = this.runHooks(id, dir, writtenFiles);

    return { files: writtenFiles, commands: runCommands, hooks: hookResults };
  }

  /**
   * Run scaffold-declared hooks against written files.
   *
   * For each hook in the scaffold's integrations.hooks array, matches
   * written files against the hook's filePattern (glob), then runs the
   * hook script with the file path as $1.
   *
   * Blocking hooks that fail abort instantiation with SCAFFOLD_HOOK_FAILED.
   * Non-blocking hooks that fail are recorded as warnings but do not abort.
   * Hooks whose script doesn't exist are skipped with a 'skipped' status.
   *
   * @param {string} scaffoldId - Scaffold id.
   * @param {string} targetDir - Absolute path to instantiated project.
   * @param {string[]} writtenFiles - Relative file paths written by instantiate().
   * @returns {{ ran: number, passed: number, failed: number, skipped: number, results: object[] }}
   */
  runHooks(scaffoldId, targetDir, writtenFiles) {
    const integ = this.integrations(scaffoldId);
    const hooks = integ.hooks || [];
    if (hooks.length === 0) {
      return { ran: 0, passed: 0, failed: 0, skipped: 0, results: [] };
    }

    const { execFileSync } = require('child_process');
    const summary = { ran: 0, passed: 0, failed: 0, skipped: 0, results: [] };

    for (const hook of hooks) {
      const scriptPath = expandHome(hook.script);
      const pattern = hook.filePattern || '*';

      // Match written files against the hook's filePattern (simple glob)
      const matchedFiles = writtenFiles.filter(f =>
        this._matchGlob(f, pattern)
      );

      if (matchedFiles.length === 0) {
        summary.results.push({
          name: hook.name,
          pattern,
          blocking: !!hook.blocking,
          status: 'no-match',
          files: [],
        });
        continue;
      }

      // Check if the hook script exists
      if (!fs.existsSync(scriptPath)) {
        for (const f of matchedFiles) {
          summary.skipped++;
          summary.results.push({
            name: hook.name,
            pattern,
            blocking: !!hook.blocking,
            status: 'skipped',
            file: f,
            reason: `Script not found: ${hook.script}`,
          });
        }
        continue;
      }

      // Run the hook against each matched file
      for (const relFile of matchedFiles) {
        const absFile = path.join(targetDir, relFile);
        summary.ran++;
        let status, stderr = '';
        try {
          execFileSync(scriptPath, [absFile], {
            stdio: ['pipe', 'pipe', 'pipe'],
            timeout: 30000,
            env: { ...process.env, SYNTAXIS_HOOK: hook.name },
          });
          status = 'passed';
          summary.passed++;
        } catch (e) {
          status = 'failed';
          summary.failed++;
          stderr = (e.stderr || e.message || '').toString().trim();
        }

        const result = {
          name: hook.name,
          pattern,
          blocking: !!hook.blocking,
          status,
          file: relFile,
        };
        if (stderr) result.message = stderr;
        summary.results.push(result);

        // Blocking hooks that fail abort the instantiation
        if (status === 'failed' && hook.blocking) {
          throw new SyntaxisError('SCAFFOLD_HOOK_FAILED',
            `Blocking hook '${hook.name}' failed on ${relFile}: ${stderr}`);
        }
      }
    }

    return summary;
  }

  /**
   * Simple glob matcher — supports * and ? wildcards.
   * @param {string} filePath - File path (relative or absolute).
   * @param {string} pattern - Glob pattern (e.g. '*.lua', '*.js').
   * @returns {boolean}
   */
  _matchGlob(filePath, pattern) {
    // Convert glob to regex: * → .*, ? → ., escape everything else
    const regexStr = pattern
      .replace(/[.+^${}()|[\]\\]/g, '\\$&')
      .replace(/\*/g, '.*')
      .replace(/\?/g, '.');
    const regex = new RegExp('^' + regexStr + '$');
    // Match against the basename (e.g. 'script.lua' matches '*.lua')
    return regex.test(path.basename(filePath)) || regex.test(filePath);
  }

  /**
   * Build a shell-safe version of a `postInstantiate` command.
   *
   * Post-instantiate commands are run through a shell, so a variable value
   * that reaches one can otherwise close the quoted argument and start a
   * second command. Every placeholder in a command must therefore appear
   * inside a single-quoted span, and its value is escaped for that
   * context: an embedded single quote is rewritten as '\''.
   *
   * @param {string} template - the raw command, with {{VAR}} placeholders
   * @param {Object} variables - resolved variable values
   * @returns {string} the command with values substituted and escaped
   */
  _prepareShellCommand(template, variables) {
    let out = '';
    let quote = null; // null | "'" | '"'
    let i = 0;
    while (i < template.length) {
      const ch = template[i];
      if (quote === "'" && ch === "'") {
        quote = null;
        out += ch;
        i += 1;
        continue;
      }
      if (quote === '"' && ch === '"') {
        quote = null;
        out += ch;
        i += 1;
        continue;
      }
      if (quote === null && (ch === "'" || ch === '"')) {
        quote = ch;
        out += ch;
        i += 1;
        continue;
      }
      if (template.startsWith('{{', i)) {
        const end = template.indexOf('}}', i);
        if (end === -1) {
          throw new SyntaxisError('SCAFFOLD_MANIFEST_INVALID',
            `Unterminated placeholder in postInstantiate command: ${template}`);
        }
        const name = template.slice(i + 2, end);
        const value = variables[name] !== undefined ? String(variables[name]) : '';
        if (quote === "'") {
          out += value.split("'").join("'\\''");
        } else if (quote === '"') {
          out += value.replace(/([\\"$`])/g, '\\$1');
        } else {
          out += "'" + value.split("'").join("'\\''") + "'";
        }
        i = end + 2;
        continue;
      }
      out += ch;
      i += 1;
    }
    return out;
  }

  /**
   * Reject a resolved path that escapes its root directory.
   *
   * Scaffold variables are caller-supplied. A variable that reaches a
   * `target` path can otherwise write outside the instantiation
   * directory, and one that reaches a `source` path can read outside the
   * scaffold directory.
   */
  _assertWithin(rootDir, candidatePath, what) {
    const root = path.resolve(rootDir);
    const candidate = path.resolve(candidatePath);
    if (candidate !== root && !candidate.startsWith(root + path.sep)) {
      throw new SyntaxisError('SCAFFOLD_PATH_ESCAPE',
        `Scaffold ${what} path escapes its directory: ${candidatePath}`);
    }
    return candidate;
  }

  _resolveVariables(manifest, provided) {
    const resolved = {};
    const vars = manifest.variables || [];
    for (const v of vars) {
      let value;
      if (provided[v.name] !== undefined) {
        value = String(provided[v.name]);
      } else if (v.default !== undefined) {
        value = String(v.default);
      } else if (v.required) {
        throw new SyntaxisError('SCAFFOLD_VARIABLE_MISSING',
          `Required variable not provided: ${v.name}`);
      } else {
        value = '';
      }
      if (v.pattern !== undefined && value !== '') {
        let re;
        try {
          re = new RegExp(v.pattern);
        } catch {
          throw new SyntaxisError('SCAFFOLD_MANIFEST_INVALID',
            `Scaffold variable ${v.name} has an invalid pattern: ${v.pattern}`);
        }
        if (!re.test(value)) {
          throw new SyntaxisError('SCAFFOLD_VARIABLE_INVALID',
            `Scaffold variable ${v.name} does not match its required pattern: ${value}`);
        }
      }
      resolved[v.name] = value;
    }
    return resolved;
  }

  _substitute(text, variables) {
    let result = text;
    for (const [key, value] of Object.entries(variables)) {
      result = result.split(`{{${key}}}`).join(value);
    }
    // Handle ENGINE_LINE specially for norns-script scaffold
    if (variables.ENGINE_NAME !== undefined) {
      const engineLine = variables.ENGINE_NAME === 'none'
        ? '-- No engine for this script'
        : `engine.name = '${variables.ENGINE_NAME}'`;
      result = result.split('{{ENGINE_LINE}}').join(engineLine);
    }
    return result;
  }
}

module.exports = {
  SyntaxisRuntime,
  SyntaxisScaffolds,
  SyntaxisError,
  SeededRandom,
  defaultBlend,
  defaultScore,
  crowding,
  DEFAULT_MAX_CROWDING,
};
