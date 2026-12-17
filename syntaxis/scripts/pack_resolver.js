#!/usr/bin/env node
'use strict';

/**
 * pack_resolver.js — the JS side of the ONE-RESOLVER rule.
 *
 * WHY THIS FILE EXISTS
 *
 * MEASURED 2026-11-03: three scripts resolved the same `--pack` argument
 * three different ways, two of them wrong.
 *
 *   review_select_pack.py    SYN / args.pack          -> syntaxis/creative-prose
 *   build_rules_sidecar.py  SYN / args.pack          -> syntaxis/creative-prose
 *   run-ab-validation.js     path.resolve(cwd, pack)  -> packs/creative-prose
 *
 * The packs live in `packs/`. So a bare name resolved to a directory
 * that does not exist, and every step failed with a path error that had
 * nothing to do with the pack being unreviewable.
 *
 * The Python side was fixed first (scripts/pack_resolver.py). This file
 * is the JS equivalent, with the SAME resolution order, so the two
 * cannot drift:
 *
 *   1. an absolute path            -> used as-is
 *   2. a path relative to the root -> used as-is
 *   3. a bare pack name            -> packs/<name>
 *
 * If none match, the MOST LIKELY intended path is returned so the error
 * message names the place it looked, rather than a generic ENOENT.
 *
 * Usage:
 *   const { resolvePack, resolvePackArg } = require('./pack_resolver.js');
 *   const dir = resolvePack('aleph-bees');
 *
 *   node scripts/pack_resolver.js aleph-bees        # print the resolved dir
 *   node scripts/pack_resolver.js --json aleph-bees # machine-readable
 */

const fs = require('fs');
const path = require('path');

const ROOT = path.resolve(__dirname, '..');
const PACKS_DIR = path.join(ROOT, 'packs');

function isDir(p) {
  try {
    return fs.statSync(p).isDirectory();
  } catch (e) {
    return false;
  }
}

/**
 * Resolve a pack name or path to its directory.
 *
 * @param {string} pack   bare name, root-relative path, or absolute path
 * @param {object} [opts] { root, packsDir } — for testing
 * @returns {string} an absolute path to the pack directory
 */
function resolvePack(pack, opts = {}) {
  const root = opts.root || ROOT;
  const packsDir = opts.packsDir || path.join(root, 'packs');

  if (!pack) return packsDir;

  const p = String(pack);

  // 1. Absolute path: used as-is. Not existence-checked, matching the
  //    Python resolver — an absolute path is an explicit instruction.
  if (path.isAbsolute(p)) return path.resolve(p);

  // 2. Relative to the Syntaxis root: `packs/aleph-bees`.
  const fromRoot = path.resolve(root, p);
  if (isDir(fromRoot)) return fromRoot;

  // 3. A bare pack name: `aleph-bees` -> `packs/aleph-bees`.
  const fromPacks = path.resolve(packsDir, path.basename(p));
  if (isDir(fromPacks)) return fromPacks;

  // Nothing matched. Return the most likely intended path so the error
  // message names the place it looked.
  if (path.basename(p) === p) return fromPacks;
  return fromRoot;
}

/**
 * Resolve a pack and report whether it actually exists.
 *
 * @returns {{dir: string, exists: boolean, id: string|null}}
 */
function resolvePackArg(pack, opts = {}) {
  const dir = resolvePack(pack, opts);
  const exists = isDir(dir);
  return {
    dir,
    exists,
    id: exists ? path.basename(dir) : null,
  };
}

/**
 * The pack id declared by the pack's own manifest, falling back to the
 * directory name. `pack.json` is authoritative when present.
 */
function packIdOf(packDir) {
  const manifest = path.join(packDir, 'pack.json');
  if (fs.existsSync(manifest)) {
    try {
      const pkg = JSON.parse(fs.readFileSync(manifest, 'utf8'));
      if (pkg.packId) return pkg.packId;
    } catch (e) { /* fall through to the directory name */ }
  }
  return path.basename(packDir);
}

if (require.main === module) {
  const argv = process.argv.slice(2);
  const json = argv.includes('--json');
  const arg = argv.find((a) => !a.startsWith('--'));
  if (!arg) {
    console.error('Usage: node scripts/pack_resolver.js [--json] <pack-name-or-path>');
    process.exit(2);
  }
  const r = resolvePackArg(arg);
  if (json) {
    console.log(JSON.stringify({ input: arg, ...r }, null, 2));
  } else {
    console.log(r.dir);
  }
  if (!r.exists) {
    console.error(`pack not found: ${arg} (looked in ${r.dir})`);
    process.exit(1);
  }
}

module.exports = { resolvePack, resolvePackArg, packIdOf, ROOT, PACKS_DIR };
