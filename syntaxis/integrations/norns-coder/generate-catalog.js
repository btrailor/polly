#!/usr/bin/env node
'use strict';

const fs = require('fs');
const path = require('path');
const { SyntaxisRuntime } = require('../../runtime/js/syntaxis-runtime');

const PACK_DIR = path.resolve(__dirname, '../../packs/spatial-composition');
const OUTPUT = path.resolve(__dirname, 'spatial-composition-catalog.json');

const runtime = new SyntaxisRuntime(PACK_DIR).load();

const catalog = {
  syntaxisVersion: runtime.manifest.syntaxisVersion,
  packId: runtime.manifest.packId,
  packVersion: runtime.manifest.version,
  generatedAt: new Date().toISOString(),
  sampleContext: { width: 600, height: 800, seed: 1 },
  entries: [],
};

for (const entryDef of runtime.manifest.entries) {
  const sample = runtime.apply(entryDef.id, catalog.sampleContext);
  catalog.entries.push({
    id: entryDef.id,
    name: entryDef.name,
    description: entryDef.description,
    type: entryDef.type,
    techniqueIds: entryDef.techniqueIds || [],
    parents: entryDef.parents || [],
    deprecated: !!entryDef.deprecated,
    derivation: entryDef.derivation || null,
    sample,
  });
}

fs.writeFileSync(OUTPUT, JSON.stringify(catalog, null, 2));
console.log(`Wrote ${catalog.entries.length} entries to ${OUTPUT}`);
