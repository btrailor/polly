const fs = require('fs');
const src = fs.readFileSync('/Users/brettgershon/.openclaw/workspace/main/scratch/runA.lua', 'utf8');
const lines = src.split('\n');

const countTokens = (line, re) => (line.match(re) || []).length;
const delta = (line) => {
  const fn = countTokens(line, /\bfunction\b/g);
  const ends = countTokens(line, /\bend\b/g);
  const thens = countTokens(line, /\bthen\b/g);
  const dos = countTokens(line, /\bdo\b/g);
  const untils = countTokens(line, /\buntil\b/g);
  return { fn, ends, thens, dos, untils, net: fn + thens + dos - ends - untils };
};

console.log('  line  fn end then do until  net   text');
[13,14,15,16,17,26,27,28,39,40,41,48,49,50,51,58,59,60,61].forEach((n) => {
  const line = lines[n - 1] || '';
  const d = delta(line);
  console.log(`  ${String(n).padStart(4)}  ${String(d.fn).padStart(2)} ${String(d.ends).padStart(3)} ${String(d.thens).padStart(4)} ${String(d.dos).padStart(3)} ${String(d.untils).padStart(6)} ${String(d.net).padStart(4)}   ${line.trim().slice(0, 34)}`);
});
