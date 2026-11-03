const { scopeMap } = require('/Users/brettgershon/.openclaw/workspace/projects/syntaxis/scripts/ab_check_runner.js');
const fs = require('fs');
const src = fs.readFileSync('/Users/brettgershon/.openclaw/workspace/main/scratch/runA.lua', 'utf8');
const scopes = scopeMap(src);
console.log('  line  scope                text');
scopes.forEach((s, i) => {
  const t = s.text.trim().slice(0, 44);
  if (s.scope !== 'redraw' && (t.includes('screen.') || t.includes('function') || t === 'end' || t.includes('while'))) {
    console.log(`  ${String(i + 1).padStart(4)}  ${String(s.scope).padEnd(20)} ${t}`);
  }
});
