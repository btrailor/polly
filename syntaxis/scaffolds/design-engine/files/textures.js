'use strict';

// Texture manager for the design engine.
// Handles loading, caching, and applying textures to canvas regions.

const fs = require('fs');
// eslint-disable-next-line no-unused-vars
const path = require('path');

class TextureManager {
  constructor() {
    this.cache = new Map();
    this.loaded = [];
  }

  // Load a texture from a file path
  load(name, filePath) {
    if (this.cache.has(name)) return this.cache.get(name);
    if (!fs.existsSync(filePath)) {
      throw new Error(`Texture not found: ${filePath}`);
    }
    const data = {
      name,
      path: filePath,
      size: fs.statSync(filePath).size,
      loadedAt: Date.now()
    };
    this.cache.set(name, data);
    this.loaded.push(name);
    return data;
  }

  // Unload a texture
  unload(name) {
    this.cache.delete(name);
    this.loaded = this.loaded.filter(n => n !== name);
  }

  // Apply a texture to a canvas region (placeholder — real implementation
  // would composite pixels)
  apply(canvas, name, x, y, w, h) {
    if (!this.cache.has(name)) {
      throw new Error(`Texture not loaded: ${name}`);
    }
    canvas.drawImage(x, y, w, h, this.cache.get(name).path);
  }

  // List loaded textures
  list() {
    return this.loaded.slice();
  }

  // Clear all textures
  clear() {
    this.cache.clear();
    this.loaded = [];
  }
}

module.exports = { TextureManager };