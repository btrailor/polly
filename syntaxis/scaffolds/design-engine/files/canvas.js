'use strict';

// Canvas abstraction for the design engine.
// Provides a simple drawing API that can be backed by different renderers.

class Canvas {
  constructor(width, height) {
    this.width = width;
    this.height = height;
    this.pixels = []; // array of draw operations for later rendering
    this.clear();
  }

  clear() {
    this.pixels = [];
  }

  drawRect(x, y, w, h, opts = {}) {
    this.pixels.push({ type: 'rect', x, y, w, h, ...opts });
  }

  drawCircle(cx, cy, r, opts = {}) {
    this.pixels.push({ type: 'circle', cx, cy, r, ...opts });
  }

  drawLine(x1, y1, x2, y2, opts = {}) {
    this.pixels.push({ type: 'line', x1, y1, x2, y2, ...opts });
  }

  drawText(x, y, text, opts = {}) {
    this.pixels.push({ type: 'text', x, y, text, ...opts });
  }

  drawImage(x, y, w, h, src, opts = {}) {
    this.pixels.push({ type: 'image', x, y, w, h, src, ...opts });
  }

  // Get safe area (with margins)
  safeArea(margin = { x: 56, y: 48, right: 56, bottom: 52 }) {
    return {
      x: margin.x,
      y: margin.y,
      w: Math.max(100, this.width - margin.x - margin.right),
      h: Math.max(100, this.height - margin.y - margin.bottom)
    };
  }

  // Serialize for export
  toJSON() {
    return {
      width: this.width,
      height: this.height,
      pixels: this.pixels
    };
  }
}

function createCanvas(width, height) {
  return new Canvas(width, height);
}

module.exports = { Canvas, createCanvas };