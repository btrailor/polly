#!/usr/bin/env node
'use strict';

/**
 * Render staged spatial-composition candidates (and their parents) as SVG zone maps
 * so a human reviewer can visually inspect what each technique produces.
 *
 * Usage:
 *   node scripts/render-staged-svgs.js
 *   node scripts/render-staged-svgs.js --width 1200 --height 1600 --seed 42
 */

const fs = require('fs');
const path = require('path');
const os = require('os');
const { SyntaxisRuntime, SeededRandom } = require('../runtime/js/syntaxis-runtime');

function expandHome(p) {
  if (p && p.startsWith('~')) return path.join(os.homedir(), p.slice(1));
  return p;
}

function parseArgs() {
  const args = process.argv.slice(2);
  const opts = { pack: '~/.openclaw/workspace/projects/syntaxis/packs/spatial-composition', width: 800, height: 600, seed: 1 };
  for (let i = 0; i < args.length; i++) {
    if (args[i] === '--pack') opts.pack = args[++i];
    else if (args[i] === '--width') opts.width = parseInt(args[++i], 10);
    else if (args[i] === '--height') opts.height = parseInt(args[++i], 10);
    else if (args[i] === '--seed') {
      // parseInt of an empty/non-numeric string is NaN, and NaN propagates
      // into SeededRandom below, producing non-deterministic renders. Fall
      // back to the default seed instead. Same fix as stage-and-review.js
      // (2026-11-16).
      const raw = args[++i];
      const parsed = parseInt(raw, 10);
      if (!Number.isFinite(parsed)) {
        console.error(`--seed "${raw}" is not a number; using default seed ${opts.seed}`);
      } else {
        opts.seed = parsed;
      }
    }
  }
  return opts;
}

// Color palette for zone roles
const ROLE_COLORS = {
  figure:   { fill: 'rgba(59, 130, 246, 0.35)', stroke: '#2563eb', label: '#1e3a5f' },
  accent:   { fill: 'rgba(168, 85, 247, 0.25)', stroke: '#9333ea', label: '#5b21b6' },
  guide:    { fill: 'rgba(234, 179, 8, 0.15)',  stroke: '#ca8a04', label: '#713f12' },
  ground:   { fill: 'rgba(156, 163, 175, 0.08)', stroke: '#9ca3af', label: '#4b5563' },
  void:     { fill: 'rgba(255, 255, 255, 0.02)', stroke: '#d1d5db', label: '#9ca3af' },
};

const TYPE_DASH = {
  mass: '', column: '', node: '', cell: '', overlay: '', inset: '',
  bridge: '4,3', breakout: '6,2', 'bleed-rule': '2,4', tension: '8,4',
  'tension-thin': '2,2', triangle: '5,3', orbit: '', nucleus: '',
  field: '', stripe: '', 'stream-node': '', focal: '', fan: '', origin: '',
};

function zonesToSVG(zones, width, height, title, subtitle) {
  const margin = { x: 56, y: 48, right: 56, bottom: 52 };
  const safeX = margin.x, safeY = margin.y;
  const safeW = width - margin.x - margin.right;
  const safeH = height - margin.y - margin.bottom;

  let svg = `<?xml version="1.0" encoding="UTF-8"?>\n`;
  svg += `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${width} ${height}" width="${width}" height="${height}">\n`;
  svg += `  <defs>\n`;
  svg += `    <pattern id="safe-area-grid" width="20" height="20" patternUnits="userSpaceOnUse">\n`;
  svg += `      <path d="M 20 0 L 0 0 0 20" fill="none" stroke="rgba(0,0,0,0.04)" stroke-width="0.5"/>\n`;
  svg += `    </pattern>\n`;
  svg += `  </defs>\n`;

  // Background
  svg += `  <rect width="${width}" height="${height}" fill="#fafafa"/>\n`;
  svg += `  <rect width="${width}" height="${height}" fill="url(#safe-area-grid)"/>\n`;

  // Safe area boundary
  svg += `  <rect x="${safeX}" y="${safeY}" width="${safeW}" height="${safeH}" fill="none" stroke="#e5e7eb" stroke-width="1" stroke-dasharray="8,4"/>\n`;

  // Title
  svg += `  <text x="${width / 2}" y="28" text-anchor="middle" font-family="system-ui, -apple-system, sans-serif" font-size="16" font-weight="600" fill="#111827">${title}</text>\n`;
  if (subtitle) {
    svg += `  <text x="${width / 2}" y="44" text-anchor="middle" font-family="system-ui, -apple-system, sans-serif" font-size="11" fill="#6b7280">${subtitle}</text>\n`;
  }

  // Zones
  for (const z of zones) {
    const colors = ROLE_COLORS[z.role] || ROLE_COLORS.guide;
    const dash = TYPE_DASH[z.type] || '';
    const opacity = 0.3 + (z.intensity || 0.5) * 0.5;

    svg += `  <rect x="${z.x}" y="${z.y}" width="${z.w}" height="${z.h}" `;
    svg += `fill="${colors.fill}" stroke="${colors.stroke}" stroke-width="1.5" `;
    if (dash) svg += `stroke-dasharray="${dash}" `;
    svg += `opacity="${opacity.toFixed(2)}"/>\n`;

    // Label
    const labelText = `${z.type}`;
    if (z.w > 40 && z.h > 20) {
      svg += `  <text x="${z.x + 4}" y="${z.y + 12}" font-family="system-ui, -apple-system, sans-serif" font-size="9" fill="${colors.label}" opacity="0.7">${labelText}</text>\n`;
    }
  }

  // Legend
  let ly = height - 16;
  svg += `  <text x="${width - 56}" y="${ly}" text-anchor="end" font-family="system-ui, -apple-system, sans-serif" font-size="9" fill="#9ca3af">${zones.length} zones</text>\n`;

  svg += `</svg>\n`;
  return svg;
}

function renderTechnique(runtime, entryId, width, height, seed) {
  const entry = runtime.get(entryId);
  const rng = SeededRandom(seed + entryId.length * 17);
  const zones = entry.apply({}, rng, width, height) || [];
  return { name: entry.name, description: entry.description, zones };
}

// Build a runtime-resolvable entry for a staged candidate by blending
// its parents using the derivation info from the staging descriptor.
function loadStagedCandidate(runtime, descriptor) {
  const { SyntaxisRuntime: _R, defaultBlend } = require('../runtime/js/syntaxis-runtime');
  const parents = descriptor.parents || descriptor.derivation?.parents || [];
  if (parents.length < 2) throw new Error(`Candidate ${descriptor.id} needs 2 parents`);
  const parentA = runtime.get(parents[0]);
  const parentB = runtime.get(parents[1]);
  const blendSeed = descriptor.derivation?.seed || 1;

  // Use the same defaultBlend the runtime uses
  const candidate = (runtime.blender || defaultBlend)(parentA, parentB, blendSeed);
  candidate.id = descriptor.id;
  candidate.name = descriptor.name || candidate.name;
  candidate.description = descriptor.description || candidate.description;
  candidate.techniqueIds = descriptor.techniqueIds || candidate.techniqueIds;
  candidate.parents = parents;
  candidate.derivation = descriptor.derivation;
  return candidate;
}

function renderEntry(entry, width, height, seed) {
  const rng = SeededRandom(seed + (entry.id || '').length * 17);
  const zones = entry.apply({}, rng, width, height) || [];
  return { name: entry.name, description: entry.description, zones };
}

function main() {
  const opts = parseArgs();
  const packDir = expandHome(opts.pack);
  const runtime = new SyntaxisRuntime(packDir).load();
  const { width, height, seed } = opts;

  const stagingDir = path.join(packDir, 'staging');
  const outputDir = path.join(packDir, 'review', 'renders');
  fs.mkdirSync(outputDir, { recursive: true });

  // Find all staged candidates
  const stagedFiles = fs.readdirSync(stagingDir)
    .filter(f => f.startsWith('candidate-') && f.endsWith('.json'))
    .sort();

  if (stagedFiles.length === 0) {
    console.log('No staged candidates found.');
    process.exit(0);
  }

  console.log(`Rendering ${stagedFiles.length} staged candidates at ${width}×${height} (seed=${seed})...`);

  const rendered = [];

  for (const file of stagedFiles) {
    const descriptor = JSON.parse(fs.readFileSync(path.join(stagingDir, file), 'utf8'));
    const candidateId = descriptor.id;
    const candidateName = descriptor.name;
    const parents = descriptor.parents || [];

    // Render the candidate itself — use live entry if promoted, otherwise reconstruct from staging
    try {
      let entry;
      const liveIds = runtime.entriesIds({ includeDeprecated: true });
      if (liveIds.includes(candidateId)) {
        entry = runtime.get(candidateId);
      } else {
        entry = loadStagedCandidate(runtime, descriptor);
      }
      const result = renderEntry(entry, width, height, seed);
      const subtitle = `Score: ${descriptor.score?.toFixed(3) || 'N/A'} · Parents: ${parents.join(' + ')} · Seed: ${descriptor.derivation?.seed || seed}`;
      const svg = zonesToSVG(result.zones, width, height, candidateName, subtitle);
      const outPath = path.join(outputDir, `${candidateId}.svg`);
      fs.writeFileSync(outPath, svg);
      console.log(`  ✓ ${candidateId} "${candidateName}" → ${outPath}`);
      rendered.push({ id: candidateId, name: candidateName, path: outPath, parentNames: [] });
    } catch (e) {
      console.error(`  ✗ ${candidateId}: ${e.message}`);
    }

    // Render each parent for comparison
    for (const parentId of parents) {
      if (!runtime.entriesIds().includes(parentId)) continue;
      const parentEntry = runtime.get(parentId);
      try {
        const result = renderTechnique(runtime, parentId, width, height, seed);
        const subtitle = `Parent of ${candidateName}`;
        const svg = zonesToSVG(result.zones, width, height, parentEntry.name, subtitle);
        const outPath = path.join(outputDir, `${candidateId}--parent-${parentId}.svg`);
        // Don't overwrite if already rendered for another candidate
        if (!fs.existsSync(outPath)) {
          fs.writeFileSync(outPath, svg);
          console.log(`  ↳ parent ${parentId} "${parentEntry.name}" → ${outPath}`);
        }
      } catch (e) {
        console.error(`  ✗ parent ${parentId}: ${e.message}`);
      }
    }
  }

  // Build an index HTML
  let html = `<!DOCTYPE html>\n<html lang="en">\n<head>\n`;
  html += `<meta charset="UTF-8">\n`;
  html += `<meta name="viewport" content="width=device-width, initial-scale=1.0">\n`;
  html += `<title>Spatial Composition Staged Candidates — Visual Review</title>\n`;
  html += `<style>\n`;
  html += `  body { font-family: system-ui, -apple-system, sans-serif; max-width: 1200px; margin: 0 auto; padding: 24px; background: #fafafa; color: #111827; }\n`;
  html += `  h1 { font-size: 22px; margin-bottom: 8px; }\n`;
  html += `  .meta { color: #6b7280; font-size: 13px; margin-bottom: 32px; }\n`;
  html += `  .candidate { margin-bottom: 48px; border: 1px solid #e5e7eb; border-radius: 8px; padding: 20px; background: white; }\n`;
  html += `  .candidate h2 { font-size: 18px; margin: 0 0 4px; }\n`;
  html += `  .candidate .info { display: flex; gap: 24px; font-size: 13px; color: #4b5563; margin-bottom: 16px; }\n`;
  html += `  .candidate .info span { white-space: nowrap; }\n`;
  html += `  .comparison { display: grid; grid-template-columns: 1fr; gap: 16px; }\n`;
  html += `  @media (min-width: 768px) { .comparison { grid-template-columns: 1fr 1fr 1fr; gap: 12px; } }\n`;
  html += `  .comparison figure { margin: 0; }\n`;
  html += `  .comparison figcaption { font-size: 12px; color: #6b7280; margin-top: 4px; text-align: center; }\n`;
  html += `  .comparison img { width: 100%; border: 1px solid #e5e7eb; border-radius: 4px; }\n`;
  html += `  .approve-box { margin-top: 16px; padding: 12px; background: #f9fafb; border-radius: 6px; font-size: 13px; }\n`;
  html += `  .score-bar { height: 6px; border-radius: 3px; background: #e5e7eb; margin-top: 4px; overflow: hidden; }\n`;
  html += `  .score-fill { height: 100%; border-radius: 3px; }\n`;
  html += `</style>\n</head>\n<body>\n`;
  html += `<h1>Spatial Composition Staged Candidates — Visual Review</h1>\n`;
  html += `<p class="meta">Rendered at ${width}×${height}, seed ${seed} · ${new Date().toLocaleString()}</p>\n`;

  for (const file of stagedFiles) {
    const descriptor = JSON.parse(fs.readFileSync(path.join(stagingDir, file), 'utf8'));
    const cid = descriptor.id;
    const parents = descriptor.parents || [];
    const score = descriptor.score || 0;
    const scoreColor = score >= 0.75 ? '#16a34a' : score >= 0.65 ? '#ca8a04' : '#dc2626';

    html += `<div class="candidate">\n`;
    html += `  <h2>${descriptor.name} <code style="font-size:13px;color:#9ca3af">${cid}</code></h2>\n`;
    html += `  <div class="info">\n`;
    html += `    <span>Score: <strong style="color:${scoreColor}">${score.toFixed(3)}</strong></span>\n`;
    html += `    <span>Parents: ${parents.join(' + ')}</span>\n`;
    html += `    <span>Seed: ${descriptor.derivation?.seed || '—'}</span>\n`;
    html += `    <span>Techniques: ${(descriptor.techniqueIds || []).join(', ')}</span>\n`;
    html += `  </div>\n`;
    html += `  <div class="score-bar"><div class="score-fill" style="width:${score * 100}%;background:${scoreColor}"></div></div>\n`;
    html += `  <div class="comparison">\n`;

    // Parents first
    for (const pid of parents) {
      const parentPath = path.join(outputDir, `${cid}--parent-${pid}.svg`);
      const rel = path.relative(path.dirname(outputDir), parentPath);
      html += `    <figure>\n`;
      html += `      <img src="${rel}" alt="${pid}" />\n`;
      html += `      <figcaption>Parent: ${pid}</figcaption>\n`;
      html += `    </figure>\n`;
    }

    // Candidate
    const candPath = path.join(outputDir, `${cid}.svg`);
    const relC = path.relative(path.dirname(outputDir), candPath);
    html += `    <figure>\n`;
    html += `      <img src="${relC}" alt="${cid}" />\n`;
    html += `      <figcaption><strong>Candidate: ${descriptor.name}</strong></figcaption>\n`;
    html += `    </figure>\n`;

    html += `  </div>\n`;
    html += `  <div class="approve-box">\n`;
    html += `    <label><input type="checkbox"> Approve "${descriptor.name}" — check to promote after review</label>\n`;
    html += `  </div>\n`;
    html += `</div>\n`;
  }

  html += `</body>\n</html>\n`;

  const indexPath = path.join(outputDir, 'index.html');
  fs.writeFileSync(indexPath, html);
  console.log(`\nIndex: ${indexPath}`);
  console.log(`\nOpen the index.html in a browser to review all candidates side-by-side with their parents.`);
}

main();