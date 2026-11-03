/**
 * Lexicon pack — canonical spatial-move modules.
 * Each move exposes name, description, techniqueIds, apply(plan, rng, width, height).
 */

'use strict';

const SAFE_MARGIN = { x: 56, y: 48, right: 56, bottom: 52 };

const TECHNIQUE_IDS = {
  asymmetric: '003',
  triangulation: '011',
  radial: '006',
  columnar: '023',
  modular: '002',
  void: '035',
  overlay: '016',
  inset: '012',
  breakout: '007',
  convergent: '028',
  divergent: '031',
  rhythmic: '027',
  tension: '034',
};

function safeArea(width, height) {
  return {
    x: SAFE_MARGIN.x,
    y: SAFE_MARGIN.y,
    w: Math.max(100, width - SAFE_MARGIN.x - SAFE_MARGIN.right),
    h: Math.max(100, height - SAFE_MARGIN.y - SAFE_MARGIN.bottom),
  };
}

function zone(type, x, y, w, h, role = 'figure', intensity = 0.5) {
  return { type, x: Math.round(x), y: Math.round(y), w: Math.round(w), h: Math.round(h), role, intensity };
}

function clamp(n, lo, hi) {
  return Math.max(lo, Math.min(hi, n));
}

const moves = {};

moves['asymmetric-balance'] = {
  name: 'Asymmetric Balance',
  description: 'Off-center mass with counterweight; visual weight is intentionally unequal.',
  techniqueIds: [TECHNIQUE_IDS.asymmetric, TECHNIQUE_IDS.tension],
  apply(plan, rng, width, height) {
    const area = safeArea(width, height);
    const bigW = area.w * rng.range(0.45, 0.65);
    const bigH = area.h * rng.range(0.55, 0.85);
    const left = rng.bool(0.5);
    const bx = left ? area.x + area.w * 0.04 : area.x + area.w - bigW - area.w * 0.04;
    const by = area.y + area.h * 0.06;
    const zones = [zone('mass', bx, by, bigW, bigH, 'figure', rng.range(0.6, 0.95))];

    const cwW = area.w * rng.range(0.12, 0.22);
    const cwH = area.h * rng.range(0.35, 0.55);
    const cx = left ? area.x + area.w - cwW - area.w * 0.06 : area.x + area.w * 0.06;
    const cy = area.y + (area.h - cwH) * rng.range(0.4, 0.7);
    zones.push(zone('column', cx, cy, cwW, cwH, 'accent', rng.range(0.4, 0.7)));

    zones.push(zone('bridge', area.x + area.w * 0.2, area.y + area.h * 0.45, area.w * 0.6, area.h * 0.06, 'guide', 0.35));
    return zones;
  },
};

moves.triangulation = {
  name: 'Triangulation',
  description: 'Three anchor zones form a triangular visual scaffold.',
  techniqueIds: [TECHNIQUE_IDS.triangulation, TECHNIQUE_IDS.convergent],
  apply(plan, rng, width, height) {
    const area = safeArea(width, height);
    const insetX = area.w * 0.12;
    const insetY = area.h * 0.12;
    const z1 = zone('node', area.x + insetX, area.y + insetY, area.w * 0.22, area.h * 0.22, 'figure', rng.range(0.5, 0.8));
    const z2 = zone('node', area.x + area.w - insetX - area.w * 0.22, area.y + insetY, area.w * 0.22, area.h * 0.22, 'figure', rng.range(0.5, 0.8));
    const z3 = zone('node', area.x + area.w / 2 - area.w * 0.12, area.y + area.h - insetY - area.h * 0.2, area.w * 0.24, area.h * 0.2, 'figure', rng.range(0.5, 0.8));
    return [z1, z2, z3, zone('triangle', area.x + area.w * 0.25, area.y + area.h * 0.25, area.w * 0.5, area.h * 0.5, 'guide', 0.25)];
  },
};

moves['radial-expansion'] = {
  name: 'Radial Expansion',
  description: 'Energy radiates outward from a central nucleus into orbital zones.',
  techniqueIds: [TECHNIQUE_IDS.radial, TECHNIQUE_IDS.convergent],
  apply(plan, rng, width, height) {
    const area = safeArea(width, height);
    const cx = area.x + area.w / 2 + rng.range(-area.w * 0.08, area.w * 0.08);
    const cy = area.y + area.h / 2 + rng.range(-area.h * 0.08, area.h * 0.08);
    const coreR = Math.min(area.w, area.h) * rng.range(0.12, 0.22);
    const zones = [zone('nucleus', cx - coreR / 2, cy - coreR / 2, coreR, coreR, 'figure', rng.range(0.7, 1.0))];

    const orbitCount = rng.randomInt(3, 6);
    for (let i = 0; i < orbitCount; i++) {
      const angle = (i / orbitCount) * Math.PI * 2 + rng.range(-0.25, 0.25);
      const dist = coreR * rng.range(1.4, 2.6);
      const ow = area.w * rng.range(0.10, 0.20);
      const oh = area.h * rng.range(0.10, 0.20);
      const ox = cx + Math.cos(angle) * dist - ow / 2;
      const oy = cy + Math.sin(angle) * dist - oh / 2;
      zones.push(zone('orbit', clamp(ox, area.x, area.x + area.w - ow), clamp(oy, area.y, area.y + area.h - oh), ow, oh, 'accent', rng.range(0.35, 0.65)));
    }
    zones.push(zone('field', area.x, area.y, area.w, area.h, 'ground', 0.2));
    return zones;
  },
};

moves['columnar-division'] = {
  name: 'Columnar Division',
  description: 'Vertical columns subdivide the field into modular bands.',
  techniqueIds: [TECHNIQUE_IDS.columnar, TECHNIQUE_IDS.modular],
  apply(plan, rng, width, height) {
    const area = safeArea(width, height);
    const cols = rng.randomInt(2, 5);
    const gutter = area.w * rng.range(0.02, 0.04);
    const totalGutter = gutter * (cols - 1);
    const colW = (area.w - totalGutter) / cols;
    const zones = [];
    for (let c = 0; c < cols; c++) {
      const x = area.x + c * (colW + gutter);
      const hScale = rng.range(0.55, 0.95);
      const y = area.y + (area.h - area.h * hScale) * rng.range(0.0, 1.0);
      zones.push(zone('column', x, y, colW, area.h * hScale, 'figure', rng.range(0.45, 0.8)));
    }
    zones.push(zone('rule', area.x, area.y + area.h * 0.1, area.w, 1, 'guide', 0.2));
    return zones;
  },
};

moves['modular-grid'] = {
  name: 'Modular Grid',
  description: 'Rational modular subdivision into a grid of cells.',
  techniqueIds: [TECHNIQUE_IDS.modular, TECHNIQUE_IDS.rhythmic],
  apply(plan, rng, width, height) {
    const area = safeArea(width, height);
    const cols = rng.randomInt(2, 4);
    const rows = rng.randomInt(2, 4);
    const gutter = Math.min(area.w, area.h) * rng.range(0.015, 0.03);
    const cw = (area.w - gutter * (cols - 1)) / cols;
    const ch = (area.h - gutter * (rows - 1)) / rows;
    const zones = [];
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        const x = area.x + c * (cw + gutter);
        const y = area.y + r * (ch + gutter);
        const active = rng.bool(0.75);
        zones.push(zone('cell', x, y, cw, ch, active ? 'figure' : 'void', active ? rng.range(0.5, 0.85) : 0.25));
      }
    }
    return zones;
  },
};

moves['dominant-void'] = {
  name: 'Dominant Void',
  description: 'Large empty field with a small figure anchored at the margin.',
  techniqueIds: [TECHNIQUE_IDS.void, TECHNIQUE_IDS.inset],
  apply(plan, rng, width, height) {
    const area = safeArea(width, height);
    const figW = area.w * rng.range(0.18, 0.32);
    const figH = area.h * rng.range(0.18, 0.32);
    const anchor = rng.pick(['topLeft', 'topRight', 'bottomLeft', 'bottomRight']);
    let x, y;
    const pad = Math.min(area.w, area.h) * 0.05;
    switch (anchor) {
      case 'topLeft': x = area.x + pad; y = area.y + pad; break;
      case 'topRight': x = area.x + area.w - figW - pad; y = area.y + pad; break;
      case 'bottomLeft': x = area.x + pad; y = area.y + area.h - figH - pad; break;
      default: x = area.x + area.w - figW - pad; y = area.y + area.h - figH - pad;
    }
    return [
      zone('field', area.x, area.y, area.w, area.h, 'ground', 0.15),
      zone('inset', x, y, figW, figH, 'figure', rng.range(0.55, 0.9)),
    ];
  },
};

moves['layered-overlay'] = {
  name: 'Layered Overlay',
  description: 'Transparent overlapping planes create depth through transparency.',
  techniqueIds: [TECHNIQUE_IDS.overlay, TECHNIQUE_IDS.breakout],
  apply(plan, rng, width, height) {
    const area = safeArea(width, height);
    const zones = [zone('field', area.x, area.y, area.w, area.h, 'ground', 0.35)];
    const layers = rng.randomInt(2, 4);
    for (let i = 0; i < layers; i++) {
      const w = area.w * rng.range(0.4, 0.75);
      const h = area.h * rng.range(0.3, 0.6);
      const x = area.x + rng.range(0, area.w - w);
      const y = area.y + rng.range(0, area.h - h);
      zones.push(zone('overlay', x, y, w, h, i === 0 ? 'figure' : 'accent', rng.range(0.35, 0.7)));
    }
    return zones;
  },
};

moves['nested-inset'] = {
  name: 'Nested Inset',
  description: 'Concentric inset frames draw the eye toward a protected center.',
  techniqueIds: [TECHNIQUE_IDS.inset, TECHNIQUE_IDS.convergent],
  apply(plan, rng, width, height) {
    const area = safeArea(width, height);
    const zones = [];
    const depth = rng.randomInt(2, 5);
    let cx = area.x + area.w / 2;
    let cy = area.y + area.h / 2;
    let w = area.w * 0.85;
    let h = area.h * 0.85;
    for (let i = 0; i < depth; i++) {
      zones.push(zone('inset', cx - w / 2, cy - h / 2, w, h, i === depth - 1 ? 'figure' : 'ground', rng.range(0.25, 0.55)));
      const inset = rng.range(0.12, 0.22);
      cx += rng.range(-w * 0.03, w * 0.03);
      cy += rng.range(-h * 0.03, h * 0.03);
      w *= (1 - inset);
      h *= (1 - inset);
    }
    return zones;
  },
};

moves['margin-breakout'] = {
  name: 'Margin Breakout',
  description: 'One element escapes the safe area, activating the page edge.',
  techniqueIds: [TECHNIQUE_IDS.breakout, TECHNIQUE_IDS.tension],
  apply(plan, rng, width, height) {
    const area = safeArea(width, height);
    const zones = [zone('cell', area.x + area.w * 0.2, area.y + area.h * 0.2, area.w * 0.6, area.h * 0.6, 'figure', rng.range(0.6, 0.9))];

    const edge = rng.pick(['left', 'right', 'top', 'bottom']);
    const bw = edge === 'left' || edge === 'right' ? area.w * 0.18 : area.w * 0.55;
    const bh = edge === 'top' || edge === 'bottom' ? area.h * 0.18 : area.h * 0.55;
    let bx, by;
    switch (edge) {
      case 'left': bx = SAFE_MARGIN.x - bw * 0.55; by = area.y + (area.h - bh) / 2; break;
      case 'right': bx = area.x + area.w - bw * 0.45; by = area.y + (area.h - bh) / 2; break;
      case 'top': bx = area.x + (area.w - bw) / 2; by = SAFE_MARGIN.y - bh * 0.55; break;
      default: bx = area.x + (area.w - bw) / 2; by = area.y + area.h - bh * 0.45;
    }
    zones.push(zone('breakout', bx, by, bw, bh, 'accent', rng.range(0.5, 0.85)));
    zones.push(zone('bleed-rule', area.x, area.y, area.w, area.h, 'guide', 0.2));
    return zones;
  },
};

moves['convergent-stream'] = {
  name: 'Convergent Stream',
  description: 'Zones align along a diagonal or axis, pulling attention to a focal point.',
  techniqueIds: [TECHNIQUE_IDS.convergent, TECHNIQUE_IDS.rhythmic],
  apply(plan, rng, width, height) {
    const area = safeArea(width, height);
    const zones = [zone('field', area.x, area.y, area.w, area.h, 'ground', 0.15)];
    const steps = rng.randomInt(4, 7);
    const fromLeft = rng.bool(0.5);
    const startX = fromLeft ? area.x + area.w * 0.08 : area.x + area.w * 0.72;
    const endX = area.x + area.w * 0.5;
    const startY = area.y + area.h * 0.12;
    const endY = area.y + area.h * 0.78;
    const focalW = area.w * rng.range(0.22, 0.32);
    const focalH = area.h * rng.range(0.22, 0.32);
    const focalX = endX - focalW / 2;
    const focalY = endY - focalH / 2;
    for (let i = 0; i < steps; i++) {
      const t = i / (steps - 1);
      const x = startX + (endX - startX) * t + rng.range(-area.w * 0.06, area.w * 0.06);
      const y = startY + (endY - startY) * t + rng.range(-area.h * 0.05, area.h * 0.05);
      // Nodes start large and shrink as they approach the focal point
      const baseSize = Math.min(area.w, area.h) * rng.range(0.12, 0.20);
      const size = baseSize * (1 - t * 0.35);
      // Offset nodes so they don't overlap the focal zone
      const cx = x - size / 2;
      const cy = y - size / 2;
      zones.push(zone('stream-node', cx, cy, size, size, i === steps - 1 ? 'guide' : 'accent', rng.range(0.35, 0.65)));
    }
    zones.push(zone('focal', focalX, focalY, focalW, focalH, 'figure', rng.range(0.7, 0.95)));
    return zones;
  },
};

moves['divergent-fan'] = {
  name: 'Divergent Fan',
  description: 'A central impulse spreads outward into separated zones.',
  techniqueIds: [TECHNIQUE_IDS.divergent, TECHNIQUE_IDS.breakout],
  apply(plan, rng, width, height) {
    const area = safeArea(width, height);
    const cx = area.x + area.w / 2;
    const cy = area.y + area.h * 0.35;
    const zones = [zone('origin', cx - area.w * 0.08, cy - area.h * 0.08, area.w * 0.16, area.h * 0.16, 'figure', 0.85)];
    const arms = rng.randomInt(3, 6);
    for (let i = 0; i < arms; i++) {
      const angle = -Math.PI / 2 + (i / (arms - 1) - 0.5) * Math.PI * 0.75 + rng.range(-0.12, 0.12);
      const dist = area.h * rng.range(0.25, 0.45);
      const aw = area.w * rng.range(0.12, 0.22);
      const ah = area.h * rng.range(0.12, 0.22);
      const ax = cx + Math.cos(angle) * dist - aw / 2;
      const ay = cy + Math.sin(angle) * dist - ah / 2;
      zones.push(zone('fan', clamp(ax, area.x, area.x + area.w - aw), clamp(ay, area.y, area.y + area.h - ah), aw, ah, 'accent', rng.range(0.4, 0.7)));
    }
    return zones;
  },
};

moves['rhythmic-stripes'] = {
  name: 'Rhythmic Stripes',
  description: 'Repeated bands create visual tempo across the field.',
  techniqueIds: [TECHNIQUE_IDS.rhythmic, TECHNIQUE_IDS.modular],
  apply(plan, rng, width, height) {
    const area = safeArea(width, height);
    const zones = [];
    const horizontal = rng.bool(0.5);
    const count = rng.randomInt(horizontal ? 4 : 3, horizontal ? 9 : 7);
    const gap = horizontal ? (area.h - area.h * 0.2) / count : (area.w - area.w * 0.2) / count;
    const start = horizontal ? area.y + area.h * 0.1 : area.x + area.w * 0.1;
    for (let i = 0; i < count; i++) {
      const pos = start + i * gap;
      const thickness = gap * rng.range(0.35, 0.75);
      const intensity = 0.35 + (i % 2) * 0.25 + rng.range(-0.05, 0.05);
      if (horizontal) {
        zones.push(zone('stripe', area.x + area.w * 0.05, pos, area.w * 0.9, thickness, 'figure', clamp(intensity, 0.25, 0.85)));
      } else {
        zones.push(zone('stripe', pos, area.y + area.h * 0.05, thickness, area.h * 0.9, 'figure', clamp(intensity, 0.25, 0.85)));
      }
    }
    return zones;
  },
};

moves['tension-line'] = {
  name: 'Tension Line',
  description: 'A thin line of force cuts across larger masses.',
  techniqueIds: [TECHNIQUE_IDS.tension, TECHNIQUE_IDS.asymmetric],
  apply(plan, rng, width, height) {
    const area = safeArea(width, height);
    const zones = [zone('field', area.x, area.y, area.w, area.h, 'ground', 0.4)];

    const diagonal = rng.bool(0.6);
    if (diagonal) {
      const x1 = area.x + rng.range(0, area.w * 0.25);
      const y1 = area.y + area.h * 0.15;
      const x2 = area.x + area.w - rng.range(0, area.w * 0.25);
      const y2 = area.y + area.h * 0.85;
      const thickness = Math.min(area.w, area.h) * rng.range(0.015, 0.035);
      const bx = Math.min(x1, x2);
      const by = Math.min(y1, y2);
      const bw = Math.max(thickness, Math.abs(x2 - x1));
      const bh = Math.max(thickness, Math.abs(y2 - y1));
      zones.push(zone('tension', bx, by, bw, bh, 'guide', 0.7));
    } else {
      const horizontal = rng.bool(0.5);
      if (horizontal) {
        zones.push(zone('tension', area.x, area.y + area.h * rng.range(0.35, 0.65), area.w, Math.max(1, area.h * 0.03), 'guide', 0.7));
      } else {
        zones.push(zone('tension', area.x + area.w * rng.range(0.35, 0.65), area.y, Math.max(1, area.w * 0.03), area.h, 'guide', 0.7));
      }
    }
    zones.push(zone('node', area.x + area.w * 0.55, area.y + area.h * 0.15, area.w * 0.3, area.h * 0.25, 'figure', 0.75));
    zones.push(zone('node', area.x + area.w * 0.1, area.y + area.h * 0.6, area.w * 0.35, area.h * 0.3, 'figure', 0.65));
    return zones;
  },
};

const dispatchTable = {
  symmetric: { 'modular-grid': 4, triangulation: 2, 'nested-inset': 2, 'columnar-division': 2 },
  asymmetric: { 'asymmetric-balance': 4, 'tension-line': 2, 'margin-breakout': 2 },
  radial: { 'radial-expansion': 5, 'convergent-stream': 2, 'divergent-fan': 1 },
  void: { 'dominant-void': 4, 'nested-inset': 2, 'layered-overlay': 1 },
  organic: { 'layered-overlay': 3, 'divergent-fan': 3, 'asymmetric-balance': 2 },
  flow: { 'convergent-stream': 4, 'rhythmic-stripes': 3, 'columnar-division': 1 },
  grid: { 'modular-grid': 4, 'columnar-division': 3, 'rhythmic-stripes': 2 },
  monumental: { 'nested-inset': 3, 'dominant-void': 2, triangulation: 2 },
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

function list() {
  return Object.entries(moves).map(([id, m]) => ({ id, name: m.name, techniqueIds: m.techniqueIds }));
}

module.exports = {
  moves,
  TECHNIQUE_IDS,
  dispatchTable,
  strategyMoveKeys,
  list,
  default: moves,
};
