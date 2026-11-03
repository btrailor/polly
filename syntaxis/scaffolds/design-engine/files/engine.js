'use strict';

// {{PROJECT_NAME}} — design engine
// Generated from the Syntaxis design-engine scaffold.
// The spatial-composition technique pack is pre-wired for this scaffold.

const path = require('path');
const { createCanvas } = require('./canvas');
const { exportPNG, exportSVG } = require('./output');
const { TextureManager } = require('./textures');

// Load config
const config = require('../config.json');

// Syntaxis integration: load spatial-composition pack if available
let syntaxis = null;
try {
  const { SyntaxisRuntime } = require(path.join(
    process.env.HOME || process.env.USERPROFILE,
    '.openclaw/workspace/projects/syntaxis/runtime/js/syntaxis-runtime'
  ));
  syntaxis = new SyntaxisRuntime(config.syntaxis.packDir);
  syntaxis.load();
} catch (e) {
  // Syntaxis not available — engine still works without it
  console.warn('Syntaxis pack not loaded:', e.message);
}

class DesignEngine {
  constructor(opts = {}) {
    this.width = opts.width || config.canvas.width;
    this.height = opts.height || config.canvas.height;
    this.canvas = createCanvas(this.width, this.height);
    this.textures = new TextureManager();
    this.layers = [];
    this.techniques = [];
  }

  // Apply a spatial-composition technique by id
  applyTechnique(techniqueId, plan = {}) {
    if (!syntaxis) throw new Error('Syntaxis pack not loaded');
    const zones = syntaxis.apply(techniqueId, {
      width: this.width,
      height: this.height,
      seed: plan.seed || 1,
      plan
    });
    this.layers.push({ technique: techniqueId, zones });
    return zones;
  }

  // List available techniques from the pack
  listTechniques() {
    if (!syntaxis) return [];
    return syntaxis.list({ deprecated: false });
  }

  // Render all layers to the canvas
  render() {
    for (const layer of this.layers) {
      for (const zone of layer.zones) {
        this.canvas.drawRect(zone.x, zone.y, zone.w, zone.h, {
          fill: zone.role === 'figure',
          stroke: zone.role === 'guide'
        });
      }
    }
    return this.canvas;
  }

  // Export the canvas to a file
  export(format = 'png', outPath) {
    this.render();
    if (format === 'png') return exportPNG(this.canvas, outPath);
    if (format === 'svg') return exportSVG(this.canvas, outPath);
    throw new Error('Unknown export format: ' + format);
  }

  // Clear all layers
  clear() {
    this.layers = [];
    this.canvas.clear();
  }
}

// CLI entry point
if (require.main === module) {
  const engine = new DesignEngine();

  if (process.argv.includes('--render') || process.argv.includes('--export')) {
    // Apply a default technique if available
    const techniques = engine.listTechniques();
    if (techniques.length > 0) {
      engine.applyTechnique(techniques[0].id, { seed: 42 });
    }
    const outPath = path.join(process.cwd(), 'output.png');
    engine.export('png', outPath);
    console.log('Exported to', outPath);
  } else {
    console.log('{{PROJECT_NAME}} design engine');
    console.log('Canvas:', engine.width + 'x' + engine.height);
    console.log('Techniques available:', engine.listTechniques().length);
  }
}

module.exports = { DesignEngine };