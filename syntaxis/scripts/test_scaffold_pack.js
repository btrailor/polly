#!/usr/bin/env node
'use strict';

/**
 * Test the pack scaffold.
 *
 * WHY THIS IS PROTECTED
 *
 * Procedure §1 says "spin up a new pack" and lists eight steps. Six of
 * them are mechanical, and doing them by hand means each new pack is
 * shaped slightly differently from the last one -- which is how the
 * norns pack ended up with a rule sidecar and creative-prose did not.
 *
 * The scaffold does the mechanical part. The tests here hold three
 * things:
 *
 *   1. It produces a pack the RUNTIME LOADS. A scaffold that writes
 *      files the runtime cannot read is worse than no scaffold.
 *
 *   2. It does not INVENT content. The rule bodies are placeholders,
 *      because a rule grounded in nothing is worse than no rule. A
 *      scaffold that filled them with plausible-sounding prose would
 *      produce a pack that teaches something nobody decided.
 *
 *   3. It reads the specialist's inbox correctly. The first version
 *      parsed the norns inbox's header block and produced nine sections
 *      named after markdown bold.
 *
 * Run: node scripts/test_scaffold_pack.js
 */

const fs = require('fs');
const os = require('os');
const path = require('path');
const { execFileSync } = require('child_process');

const ROOT = path.resolve(__dirname, '..');
const SCRIPT = path.join(ROOT, 'scripts', 'scaffold_pack.js');

let PASS = 0;
let FAIL = 0;
function check(name, condition, detail = '') {
  if (condition) { PASS++; console.log(`  [PASS] ${name}`); }
  else { FAIL++; console.log(`  [FAIL] ${name}${detail ? ' — ' + detail : ''}`); }
}

/**
 * Scaffold into a TEMPORARY packs directory, so the test never leaves a
 * pack behind and never collides with a real one.
 *
 * The script derives the packs directory from its own location, so the
 * test copies the script into a temp tree that mirrors the repo layout.
 */
function scaffoldInTemp(args) {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'scaffold-'));
  fs.mkdirSync(path.join(tmp, 'scripts'), { recursive: true });
  fs.mkdirSync(path.join(tmp, 'packs'), { recursive: true });
  fs.copyFileSync(SCRIPT, path.join(tmp, 'scripts', 'scaffold_pack.js'));
  // The runtime is needed for the load test.
  fs.mkdirSync(path.join(tmp, 'runtime', 'js'), { recursive: true });
  for (const f of fs.readdirSync(path.join(ROOT, 'runtime', 'js'))) {
    if (f.endsWith('.js')) {
      fs.copyFileSync(path.join(ROOT, 'runtime', 'js', f), path.join(tmp, 'runtime', 'js', f));
    }
  }
  const out = execFileSync('node',
    [path.join(tmp, 'scripts', 'scaffold_pack.js'), ...args],
    { encoding: 'utf8' });
  return { tmp, out, packDir: path.join(tmp, 'packs') };
}

console.log('=== the scaffold produces a loadable pack ===\n');

{
  const { tmp, out, packDir } = scaffoldInTemp([
    '--pack-id', 'test-pack', '--name', 'Test Pack', '--type', 'pattern',
  ]);
  const packDirPath = path.join(packDir, 'test-pack');

  check('it writes pack.json', fs.existsSync(path.join(packDirPath, 'pack.json')));
  check('it writes validation.json', fs.existsSync(path.join(packDirPath, 'validation.json')));
  check('it writes patterns/', fs.existsSync(path.join(packDirPath, 'patterns')));

  const manifest = JSON.parse(fs.readFileSync(path.join(packDirPath, 'pack.json'), 'utf8'));
  check('the manifest has the required fields',
    manifest.packId === 'test-pack'
    && manifest.type === 'pattern'
    && Array.isArray(manifest.entries)
    && manifest.governance.reviewPolicy === 'human-gated',
    JSON.stringify(Object.keys(manifest)));

  // THE LOAD TEST. A scaffold that writes files the runtime cannot read
  // is worse than no scaffold.
  const loadScript = `
    const { SyntaxisRuntime } = require(${JSON.stringify(path.join(tmp, 'runtime', 'js', 'syntaxis-runtime.js'))});
    const rt = new SyntaxisRuntime(${JSON.stringify(packDirPath)}).load();
    console.log('ENTRIES=' + rt.manifest.entries.length);
    console.log('CHARS=' + rt.inject().length);
  `;
  let loaded = false;
  let detail = '';
  try {
    const r = execFileSync('node', ['-e', loadScript], { encoding: 'utf8' });
    loaded = /ENTRIES=\d+/.test(r) && Number(/ENTRIES=(\d+)/.exec(r)[1]) > 0;
    detail = r.trim();
  } catch (e) {
    detail = (e.stderr || e.message || '').slice(0, 160);
  }
  check('the runtime LOADS the scaffolded pack', loaded, detail);

  console.log('\n=== it does not invent content ===\n');

  // The rule bodies are PLACEHOLDERS. A rule grounded in nothing is
  // worse than no rule -- it teaches something nobody decided, and the
  // A/B would measure the scaffold's guess rather than the pack.
  const patternFiles = fs.readdirSync(path.join(packDirPath, 'patterns'));
  check('it writes a pattern file per entry',
    patternFiles.length === manifest.entries.length,
    `${patternFiles.length} file(s) for ${manifest.entries.length} entries`);

  let allPlaceholder = true;
  let anyRealRule = null;
  for (const f of patternFiles) {
    const p = JSON.parse(fs.readFileSync(path.join(packDirPath, 'patterns', f), 'utf8'));
    const body = p.body || '';
    if (!/TODO/.test(body)) allPlaceholder = false;
    // A DO NOT rule that is NOT a placeholder would be invented content.
    const rules = (body.match(/DO NOT/g) || []).length;
    if (rules > 0 && !/DO NOT\s*\.\s*TODO/i.test(body)) {
      const m = /^- .*DO NOT.*$/m.exec(body);
      if (m && !/TODO/.test(m[0])) anyRealRule = m[0].slice(0, 60);
    }
  }
  check('every pattern body is a placeholder', allPlaceholder,
    'a pattern body was written with real content');
  check('it writes no invented DO NOT rules', anyRealRule === null,
    `invented: ${anyRealRule}`);

  const validation = JSON.parse(fs.readFileSync(path.join(packDirPath, 'validation.json'), 'utf8'));
  check('the validation config has a prompt slot per entry',
    validation.prompts.length === manifest.entries.length);
  check('the prompts are placeholders',
    validation.prompts.every((p) => /TODO/.test(p.prompt || '')));
  check('it writes no invented checks',
    Array.isArray(validation.checks) && validation.checks.length === 0);

  console.log('\n=== it says what is still missing ===\n');

  check('it reports the pack is NOT done',
    /NOT DONE/.test(out),
    'the scaffold must not imply the pack is finished');
  check('it names the rule bodies as outstanding',
    /rule bodies/.test(out));
  check('it names the checks as outstanding',
    /checks/.test(out));
  check('it names the sidecar as outstanding',
    /rules\.json/.test(out));
  check('it names the ground truth as outstanding',
    /ground[- ]truth/i.test(out));

  fs.rmSync(tmp, { recursive: true, force: true });
}

console.log('\n=== it reads the specialist inbox correctly ===\n');

{
  // A synthetic specialist inbox, in the norns format -- including the
  // header block that the first parser read as skill names.
  const tmpHome = fs.mkdtempSync(path.join(os.tmpdir(), 'specialist-'));
  const specDir = path.join(tmpHome, 'workspace-test-specialist');
  fs.mkdirSync(specDir, { recursive: true });
  fs.writeFileSync(path.join(specDir, 'lexicon-inbox.md'), [
    '# lexicon-inbox — corrections and gaps found while using the test skills',
    '',
    'Format: `date | skill | detection | suggested DO NOT / correction | confidence | recurrence | source | status`',
    '',
    '- **confidence**: low | medium | high — how established the pattern is',
    '- **recurrence**: integer count of independent observations of this failure pattern.',
    '- **source**: where the correction was observed (session id, correction cycle, etc.).',
    '- **status**: OPEN (pending review), [FOLDED YYYY-MM-DD], [REJECTED YYYY-MM-DD: reason]',
    '',
    '---',
    '',
    '- 2026-11-05 | test-clock | A failure. | Correction: fixed the thing. | confidence: low | recurrence: 1 | source: s | status: OPEN',
    '- 2026-11-05 | test-clock | Another. | Correction: fixed it again. | confidence: low | recurrence: 1 | source: s | status: OPEN',
    '- 2026-11-05 | test-engine | A failure. | Correction: renamed it. | confidence: low | recurrence: 1 | source: s | status: OPEN',
    '',
  ].join('\n'));

  // The scaffold derives the specialist path from the HOME directory,
  // so the test points HOME at the temp tree.
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'scaffold-'));
  fs.mkdirSync(path.join(tmp, 'scripts'), { recursive: true });
  fs.mkdirSync(path.join(tmp, 'packs'), { recursive: true });
  fs.copyFileSync(SCRIPT, path.join(tmp, 'scripts', 'scaffold_pack.js'));

  const out = execFileSync('node',
    [path.join(tmp, 'scripts', 'scaffold_pack.js'),
      '--pack-id', 'from-inbox', '--name', 'From Inbox', '--type', 'pattern',
      '--specialist', specDir],
    { encoding: 'utf8' });

  const manifest = JSON.parse(
    fs.readFileSync(path.join(tmp, 'packs', 'from-inbox', 'pack.json'), 'utf8'));
  const ids = manifest.entries.map((e) => e.id);

  check('it derives sections from the specialist inbox',
    ids.length === 2, `got ${ids.length}: ${ids.join(', ')}`);
  check('the section names are the SKILLS, not the header',
    ids.includes('test-clock') && ids.includes('test-engine'),
    `got: ${ids.join(', ')}`);
  check('no section is named after a markdown header',
    !ids.some((i) => /[*]/.test(i) || /confidence|recurrence|source|status/i.test(i)),
    `got: ${ids.join(', ')}`);
  check('the header block did not become a section',
    ids.length === 2, 'the header block produced extra sections');

  fs.rmSync(tmp, { recursive: true, force: true });
  fs.rmSync(tmpHome, { recursive: true, force: true });
}

console.log('\n=== it refuses to clobber ===\n');

{
  const { tmp, packDir } = scaffoldInTemp([
    '--pack-id', 'dup-pack', '--name', 'Dup', '--type', 'pattern',
  ]);
  let refused = false;
  try {
    execFileSync('node',
      [path.join(tmp, 'scripts', 'scaffold_pack.js'),
        '--pack-id', 'dup-pack', '--name', 'Dup', '--type', 'pattern'],
      { encoding: 'utf8', stdio: 'pipe' });
  } catch (e) {
    refused = /already exists/.test((e.stdout || '') + (e.stderr || ''));
  }
  check('it refuses to overwrite an existing pack', refused,
    'the second scaffold of the same id should fail');
  fs.rmSync(tmp, { recursive: true, force: true });
}

console.log('\n=== it validates its arguments ===\n');

{
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'scaffold-'));
  fs.mkdirSync(path.join(tmp, 'scripts'), { recursive: true });
  fs.mkdirSync(path.join(tmp, 'packs'), { recursive: true });
  fs.copyFileSync(SCRIPT, path.join(tmp, 'scripts', 'scaffold_pack.js'));

  const run = (args) => {
    try {
      execFileSync('node', [path.join(tmp, 'scripts', 'scaffold_pack.js'), ...args],
        { encoding: 'utf8', stdio: 'pipe' });
      return { ok: true };
    } catch (e) {
      return { ok: false, msg: (e.stdout || '') + (e.stderr || '') };
    }
  };

  check('it rejects a missing --pack-id', !run(['--name', 'X']).ok);
  check('it rejects a missing --name', !run(['--pack-id', 'x']).ok);
  check('it rejects a bad --type',
    !run(['--pack-id', 'x', '--name', 'X', '--type', 'nonsense']).ok);
  check('it rejects a non-kebab-case --pack-id',
    !run(['--pack-id', 'Not Kebab', '--name', 'X']).ok);

  fs.rmSync(tmp, { recursive: true, force: true });
}

console.log(`\n  passed ${PASS}, failed ${FAIL}`);
if (FAIL > 0) process.exit(1);
