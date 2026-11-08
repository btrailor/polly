#!/usr/bin/env node
/**
 * Apply a staged CORRECTION to a pack entry.
 *
 * WHY THIS EXISTS
 * ---------------
 * The pack's governance is `human-gated`, and the staging pipeline that
 * implements it can only ADD entries:
 *
 *   stage()    writes a NEW candidate file
 *   promote()  refuses an id that already exists --
 *              "Entry id X already exists in live pack"
 *
 * So a correction to an EXISTING entry -- which is what a measured failure
 * produces -- has no path through the pipeline. The first such correction
 * was the aleph-bees-operator entry, whose "Where things go" table omitted
 * the two files a model must CREATE. The corpus produced that failure in
 * 6 of 9 answers.
 *
 * This tool is that path.
 *
 * ── WHY THE CORRECTION FORMAT IS STRING REPLACEMENT, NOT A DIFF ───────────
 *
 * A pack pattern file stores its whole body as ONE JSON string value, so
 * the file is 12 lines regardless of how long the body is. A line-based
 * unified diff cannot address a position inside it -- `patch` reports
 * "malformed patch" because the hunk's line numbers refer to the JSON
 * wrapper, not the markdown.
 *
 * So a correction states EXACT STRINGS to find and what to replace them
 * with. That is strictly more precise than a diff for this shape: the
 * "find" text is quoted verbatim from the current body, so a correction
 * that has been overtaken by a later edit FAILS TO APPLY rather than
 * silently landing in the wrong place.
 *
 * ── THE SAFETY RULES ───────────────────────────────────────────────────────
 *
 *   1. Every replacement must find its search text EXACTLY ONCE, or the
 *      correction is refused. No "first match wins".
 *   2. The pack is backed up before anything is written.
 *   3. The rules sidecar and the installed skills are regenerated and
 *      verified afterwards, so the canonical and installed copies stay
 *      byte-identical.
 *   4. A failure restores from the backup.
 *
 * Usage:
 *   node scripts/apply-correction.js --pack packs/aleph-bees \
 *     --correction packs/aleph-bees/staging/CORRECTION-....md [--dry-run]
 */

'use strict';

const fs = require('fs');
const path = require('path');
const os = require('os');
const { spawnSync } = require('child_process');

const ROOT = path.join(__dirname, '..');

function arg(name, dflt) {
  const i = process.argv.indexOf(`--${name}`);
  if (i === -1) return dflt;
  const v = process.argv[i + 1];
  return (v === undefined || v.startsWith('--')) ? true : v;
}

/**
 * Parse a correction file.
 *
 * The format is a markdown document with fenced ```replace blocks:
 *
 *   ### <the file it applies to>
 *
 *   ```replace
 *   FIND:
 *   <the exact text to find>
 *
 *   REPLACE:
 *   <the text to put there>
 *   ```
 *
 * FIND and REPLACE bodies are taken verbatim, so the review artifact
 * shows exactly what will change.
 */
function parseCorrection(md) {
  const edits = [];
  let currentTarget = null;

  // Attribute each block to the file named by the nearest preceding
  // heading that mentions a path.
  const lines = md.split('\n');
  const blockStarts = [];
  for (let i = 0; i < lines.length; i++) {
    if (/^`{3,}replace$/.test(lines[i])) blockStarts.push(i);
  }

  for (const start of blockStarts) {
    // Find the block's end.
    // A replace block may CONTAIN fenced code blocks (a correction
    // often quotes the real lines as an example). The block's own
    // terminator must therefore be distinguishable from a nested fence.
    //
    // Markdown's own rule is the right one: a fence opened with N
    // backticks is closed by a fence of N or more backticks, and a
    // SHORTER fence inside is content, not a terminator. So a replace
    // block that quotes code uses a longer outer fence:
    //
    //     ````replace
    //     REPLACE:
    //     ```
    //     \t$(APP_DIR)/src/ops/op_add.c \
    //     ```
    //     ````
    //
    // A 3-backtick block keeps its old behaviour (first 3-backtick
    // fence closes it), so existing corrections still apply.
    const openLen = (lines[start].match(/^`+/)[0]).length;
    const fenceRe = new RegExp('^`{' + openLen + ',}[^`]*$');
    let end = start + 1;
    while (end < lines.length && !fenceRe.test(lines[end])) end++;

    // The nearest preceding heading naming a file.
    let target = null;
    for (let k = start - 1; k >= 0; k--) {
      if (lines[k].startsWith('#')) {
        const m = lines[k].match(/`([^`]+\.json)`/);
        if (m) { target = m[1]; break; }
      }
    }
    if (!target) {
      throw new Error(
        'could not tell which file a replace block applies to -- the '
        + 'heading above it must name the file in backticks, e.g. '
        + '`packs/aleph-bees/patterns/aleph-bees-operator.json`'
      );
    }

    // Split the block into FIND and REPLACE.
    const body = lines.slice(start + 1, end);
    const findIdx = body.findIndex(l => l.trim() === 'FIND:');
    const replaceIdx = body.findIndex(l => l.trim() === 'REPLACE:');
    if (findIdx === -1 || replaceIdx === -1) {
      throw new Error('a replace block needs both a FIND: and a REPLACE: section');
    }
    if (replaceIdx < findIdx) {
      throw new Error('a replace block needs FIND: before REPLACE:');
    }
    // The section bodies are taken verbatim, minus the blank lines that
    // separate them from their headers. A trailing newline is NOT added:
    // the search text has to match the body EXACTLY, and a trailing
    // newline it does not have is the difference between a match and a
    // failure.
    const findText = body.slice(findIdx + 1, replaceIdx).join('\n');
    const replaceText = body.slice(replaceIdx + 1).join('\n');
    const trim = (t) => t.replace(/^\n+/, '').replace(/\n+$/, '');
    edits.push({
      target,
      find: trim(findText),
      replace: trim(replaceText),
    });
  }

  if (!edits.length) throw new Error('no ```replace blocks found in the correction');
  return edits;
}

/** Count non-overlapping occurrences of `needle` in `haystack`. */
function countOccurrences(haystack, needle) {
  if (!needle) return 0;
  let n = 0;
  let i = 0;
  while ((i = haystack.indexOf(needle, i)) !== -1) {
    n++;
    i += needle.length;
  }
  return n;
}

/**
 * Apply a replacement to a JSON file's body.
 *
 * The pack pattern files store their content in a `body` string. The
 * replacement is applied to that string, and the file is written back as
 * JSON. If the target is not a pattern file, the replacement is applied
 * to the whole file text instead.
 */
function applyToJson(absPath, edit, dryRun) {
  const raw = fs.readFileSync(absPath, 'utf-8');
  let doc;
  try {
    doc = JSON.parse(raw);
  } catch (e) {
    throw new Error(`${absPath} is not valid JSON: ${e.message}`);
  }

  const hasBody = doc && typeof doc.body === 'string';
  const subject = hasBody ? doc.body : raw;

  const found = countOccurrences(subject, edit.find);
  if (found !== 1) {
    throw new Error(
      `the search text was found ${found} time(s) in ${edit.target} -- it must `
      + 'appear EXACTLY ONCE. A correction that has been overtaken by a '
      + 'later edit fails here rather than landing in the wrong place.'
    );
  }

  const updated = subject.replace(edit.find, edit.replace);

  // A DRY RUN MUST NOT WRITE. The first version of this tool applied the
  // edits to disk and only skipped the sidecar and reinstall steps -- so
  // the "dry run" mutated the pack, and the SECOND edit then failed
  // because the first edit's search text no longer matched. A dry run
  // that changes the thing it is previewing is not a dry run.
  if (!dryRun) {
    if (hasBody) {
      doc.body = updated;
      fs.writeFileSync(absPath, JSON.stringify(doc, null, 2) + '\n');
    } else {
      fs.writeFileSync(absPath, updated);
    }
  }
  return { before: subject.length, after: updated.length };
}

function main() {
  const packDir = arg('pack', null);
  const correctionPath = arg('correction', null);
  const dryRun = !!arg('dry-run', false);

  if (!packDir || !correctionPath) {
    console.error('usage: node scripts/apply-correction.js --pack <dir> --correction <file.md> [--dry-run]');
    process.exit(2);
  }

  const absPack = path.resolve(ROOT, packDir);
  const absCorrection = path.resolve(ROOT, correctionPath);
  if (!fs.existsSync(absCorrection)) {
    console.error(`correction not found: ${correctionPath}`);
    process.exit(2);
  }

  const md = fs.readFileSync(absCorrection, 'utf-8');
  const edits = parseCorrection(md);

  console.log(`correction: ${correctionPath}`);
  console.log(`pack       : ${packDir}`);
  console.log(`edits      : ${edits.length}`);
  if (dryRun) console.log('DRY RUN — nothing will be written\n');

  // -- 1. back up ---------------------------------------------------------
  let backup = null;
  if (!dryRun) {
    backup = path.join(os.tmpdir(), `pack-backup-${Date.now()}`);
    fs.cpSync(absPack, backup, { recursive: true });
    console.log(`backup     : ${backup}`);
  }

  try {
    // -- 2. apply ---------------------------------------------------------
    for (const e of edits) {
      // The target is written relative to the REPO (the heading names a
      // repo-relative path), and must be inside the pack.
      const abs = path.resolve(ROOT, e.target);
      if (!abs.startsWith(absPack + path.sep)) {
        throw new Error(
          `the correction targets ${e.target}, which is outside the pack ${packDir}`
        );
      }
      if (!fs.existsSync(abs)) {
        throw new Error(`target file does not exist: ${e.target}`);
      }
      const r = applyToJson(abs, e, dryRun);
      console.log(`  applied : ${e.target}  (body ${r.before} -> ${r.after} chars)`);
    }

    if (dryRun) {
      console.log('\nDry run complete. Nothing was written.');
      return;
    }

    // -- 3. regenerate the rules sidecar -----------------------------------
    console.log('\nregenerating the rules sidecar...');
    const sr = spawnSync('python3', [
      path.join(ROOT, 'scripts/build_rules_sidecar.py'),
      '--pack', absPack, '--write',
    ], { encoding: 'utf-8' });
    if (sr.status !== 0) {
      throw new Error(`sidecar regeneration failed:\n${sr.stderr || sr.stdout}`);
    }
    const sidecarLine = (sr.stdout || '').trim().split('\n').filter(Boolean).slice(-1)[0];
    console.log(`  ${sidecarLine}`);

    // -- 4. reinstall the skills -------------------------------------------
    console.log('\nreinstalling the skills...');
    const fr = spawnSync('python3', [
      path.join(ROOT, 'scripts/fold_back.py'),
      '--pack', absPack, '--mode', 'replace',
    ], { encoding: 'utf-8' });
    if (fr.status !== 0) {
      throw new Error(`fold-back failed:\n${fr.stderr || fr.stdout}`);
    }
    const wrote = (fr.stdout || '').match(/written:\s*(\d+)/);
    console.log(`  written: ${wrote ? wrote[1] : '?'} skill(s)`);

    // -- 5. verify canonical vs installed ----------------------------------
    console.log('\nverifying canonical vs installed...');
    const vr = spawnSync('python3', [
      path.join(ROOT, 'scripts/fold_back.py'),
      '--pack', absPack, '--mode', 'check',
    ], { encoding: 'utf-8' });
    const same = (vr.stdout || '').match(/\[same\]/g) || [];
    const drift = (vr.stdout || '').match(/\[(new|drift|changed)\]/g) || [];
    console.log(`  in sync: ${same.length}   out of sync: ${drift.length}`);
    if (drift.length) {
      throw new Error('the installed copies drifted from the canonical pack');
    }

    console.log('\nCorrection applied and verified.');
    console.log(`backup: ${backup}`);
  } catch (e) {
    console.error('\nFAILED: ' + e.message);
    if (backup) {
      console.error(`restoring the pack from ${backup}...`);
      fs.rmSync(absPack, { recursive: true, force: true });
      fs.cpSync(backup, absPack, { recursive: true });
      console.error('the pack has been restored.');
    }
    process.exit(1);
  }
}

main();
