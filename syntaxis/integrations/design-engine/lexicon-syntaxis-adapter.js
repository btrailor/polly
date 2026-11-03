/**
 * Lexicon Syntaxis adapter for design-engine consumers.
 *
 * Backward-compatible drop-in replacement for the legacy
 * `~/.openclaw/workspace/sketches/lexicon-v7.1.js` module.
 *
 * It loads the Spatial Composition pack (formerly the Lexicon pack) through the Syntaxis
 * runtime and re-exposes the old short move keys, while also providing access to the
 * runtime if a consumer wants to use pack ids directly.
 */

'use strict';

const path = require('path');
const { SyntaxisRuntime } = require('../../runtime/js/syntaxis-runtime');
const packMoves = require('../../packs/spatial-composition/moves/index.js');

const PACK_DIR = path.resolve(__dirname, '../../packs/spatial-composition');
const runtime = new SyntaxisRuntime(PACK_DIR).load();

const ID_MAP = {
  asymmetric: 'asymmetric-balance',
  triangulation: 'triangulation',
  radial: 'radial-expansion',
  columnar: 'columnar-division',
  modular: 'modular-grid',
  void: 'dominant-void',
  overlay: 'layered-overlay',
  inset: 'nested-inset',
  breakout: 'margin-breakout',
  convergent: 'convergent-stream',
  divergent: 'divergent-fan',
  rhythmic: 'rhythmic-stripes',
  tension: 'tension-line',
};

const moves = {};
for (const [shortKey, longId] of Object.entries(ID_MAP)) {
  moves[shortKey] = {
    name: packMoves.moves[longId].name,
    description: packMoves.moves[longId].description,
    techniqueIds: packMoves.moves[longId].techniqueIds,
    apply(plan, rng, width, height) {
      return runtime.apply(longId, { plan, rng, width, height });
    },
  };
}

/**
 * Strategy/Placement → spatial-composition move dispatch table.
 * Same short keys as the legacy lexicon so existing design engines keep working.
 */
const dispatchTable = {
  symmetric: { modular: 4, triangulation: 2, inset: 2, columnar: 2 },
  asymmetric: { asymmetric: 4, tension: 2, breakout: 2 },
  radial: { radial: 5, convergent: 2, divergent: 1 },
  void: { void: 4, inset: 2, overlay: 1 },
  organic: { overlay: 3, divergent: 3, asymmetric: 2 },
  flow: { convergent: 4, rhythmic: 3, columnar: 1 },
  grid: { modular: 4, columnar: 3, rhythmic: 2 },
  monumental: { inset: 3, void: 2, triangulation: 2 },
};

function strategyMoveKeys(strategy, rng) {
  const map = dispatchTable[strategy] || dispatchTable.organic;
  const keys = Object.keys(map);
  const weights = keys.map(k => map[k]);
  const total = weights.reduce((a, b) => a + b, 0);
  let cursor = rng.random() * total;
  const primary = keys.find((k, i) => {
    cursor -= weights[i];
    return cursor <= 0;
  }) || keys[keys.length - 1];
  const secondary = rng.random() < 0.35 ? rng.pick(keys.filter(k => k !== primary)) : null;
  return secondary ? [primary, secondary] : [primary];
}

const Lexicon = {
  moves,
  TECHNIQUE_IDS: packMoves.TECHNIQUE_IDS,
  strategyMoveKeys,
  list() { return Object.values(moves).map(m => ({ name: m.name, techniqueIds: m.techniqueIds })); },
  runtime,
  ID_MAP,
};

module.exports = Lexicon;
