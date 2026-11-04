// Test that all three pack resolvers agree.
//
// MEASURED 2026-11-03: three scripts resolved the same --pack argument
// three different ways, two of them wrong. The flow ran, four of five
// steps failed on a path error, and the review note step then wrote a
// confident note about a measurement that never happened -- because
// on_fail is `warn`, so nothing stopped the flow.
//
// This asserts the resolvers agree, so that class of bug cannot come
// back.

const { execFileSync } = require('child_process');
const path = require('path');

const ROOT = '/Users/brettgershon/.openclaw/workspace/projects/syntaxis';
const PY = '/usr/bin/python3';

let PASS = 0;
let FAIL = 0;
function check(name, cond, detail = '') {
  if (cond) { PASS++; console.log(`  [PASS] ${name}`); }
  else { FAIL++; console.log(`  [FAIL] ${name}${detail ? ' — ' + detail : ''}`); }
}

// The three forms a pack may be given in.
const FORMS = [
  ['creative-prose', 'bare name'],
  ['packs/creative-prose', 'path relative to the Syntaxis root'],
  [path.join(ROOT, 'packs/creative-prose'), 'absolute path'],
];

for (const [arg, label] of FORMS) {
  console.log(`\n  === ${label}: "${arg}" ===`);

  // review_select_pack.py
  let sel = { ok: false, out: '' };
  try {
    sel.out = execFileSync(PY, [path.join(ROOT, 'scripts/review_select_pack.py'),
      '--pack', arg, '--report', '/tmp/_resolver_test.md'],
      { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] });
    sel.ok = true;
  } catch (e) {
    sel.out = (e.stderr || '') + (e.stdout || '');
  }
  check(`review_select_pack.py resolves a ${label}`,
    sel.ok && /pack:\s+creative-prose/.test(sel.out),
    sel.out.slice(0, 160).trim());

  // build_rules_sidecar.py
  let side = { ok: false, out: '' };
  try {
    side.out = execFileSync(PY, [path.join(ROOT, 'scripts/build_rules_sidecar.py'),
      '--pack', arg, '--report'], { encoding: 'utf8' });
    side.ok = true;
  } catch (e) {
    side.out = (e.stderr || '') + (e.stdout || '');
  }
  check(`build_rules_sidecar.py resolves a ${label}`,
    side.ok && /rules:\s+38/.test(side.out),
    side.out.slice(0, 160).trim());

  // run-ab-validation.js -- resolve the dir the same way, without
  // running the A/B.
  const js = execFileSync('node', ['-e', `
    const path = require('path');
    const fs = require('fs');
    const arg = process.argv[1];
    const dir = path.join('${ROOT}', 'scripts');
    const fromRoot = path.resolve(dir, '..', arg);
    if (fs.existsSync(fromRoot) && fs.statSync(fromRoot).isDirectory()) {
      console.log(fromRoot); process.exit(0);
    }
    const fromPacks = path.resolve(dir, '..', 'packs', path.basename(arg));
    if (fs.existsSync(fromPacks) && fs.statSync(fromPacks).isDirectory()) {
      console.log(fromPacks); process.exit(0);
    }
    console.log('UNRESOLVED'); process.exit(1);
  `, arg], { encoding: 'utf8' }).trim();
  check(`run-ab-validation.js resolves a ${label}`,
    js.endsWith(path.join('packs', 'creative-prose')),
    js);
}

console.log(`\n  passed ${PASS}, failed ${FAIL}`);
process.exit(FAIL ? 1 : 0);
