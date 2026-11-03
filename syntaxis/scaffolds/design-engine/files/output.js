'use strict';

// Output module — export canvas to PNG or SVG.
// Uses a pluggable backend; falls back to JSON if no backend is available.

const fs = require('fs');

function exportPNG(canvas, outPath) {
  // Placeholder: write canvas state as JSON if no PNG backend is configured.
  // A real implementation would use `canvas` or `sharp` to rasterize.
  const json = JSON.stringify(canvas.toJSON(), null, 2);
  const file = outPath || 'output.json';
  fs.writeFileSync(file, json);
  return file;
}

function exportSVG(canvas, outPath) {
  const { width, height, pixels } = canvas.toJSON();
  const lines = [
    `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}">`
  ];

  for (const p of pixels) {
    if (p.type === 'rect') {
      const style = p.fill ? `fill="black"` : `fill="none" stroke="black"`;
      lines.push(`  <rect x="${p.x}" y="${p.y}" width="${p.w}" height="${p.h}" ${style} />`);
    } else if (p.type === 'circle') {
      const style = p.fill ? `fill="black"` : `fill="none" stroke="black"`;
      lines.push(`  <circle cx="${p.cx}" cy="${p.cy}" r="${p.r}" ${style} />`);
    } else if (p.type === 'line') {
      lines.push(`  <line x1="${p.x1}" y1="${p.y1}" x2="${p.x2}" y2="${p.y2}" stroke="black" />`);
    } else if (p.type === 'text') {
      lines.push(`  <text x="${p.x}" y="${p.y}">${escapeXml(p.text)}</text>`);
    }
  }

  lines.push('</svg>');
  const svg = lines.join('\n');
  const file = outPath || 'output.svg';
  fs.writeFileSync(file, svg);
  return file;
}

function escapeXml(str) {
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&apos;');
}

module.exports = { exportPNG, exportSVG };