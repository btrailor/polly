// Print the EXACT pack text around the check's hits, character by
// character, so nothing is inferred from a context window.
//
// WHY THIS EXISTS: an earlier pass reported "the pack's own endorsed
// example is matched by the pack's own check". The context window was
// 200 chars wide, so it showed the example AND the explanation, and
// the classification ("inside the *Direct thought* example") was made
// by searching a 260-char backward window for the marker -- which
// finds the marker whether the HIT is in the example or in the
// sentence after it.
//
// So the claim was not established. This prints the truth.
//
// Usage: node scripts/print_pack_text_region.js

const fs = require('fs');
const path = require('path');
const ROOT = '/Users/brettgershon/.openclaw/workspace/projects/syntaxis';
const { SyntaxisRuntime } = require(path.join(ROOT, 'runtime/js/syntaxis-runtime.js'));

const injected = new SyntaxisRuntime(path.join(ROOT, 'packs/creative-prose')).load().inject();

for (const at of [36331, 40785]) {
  console.log(`\n  === region around char ${at}`);
  const start = at - 60;
  const end = at + 90;
  const region = injected.slice(start, end);
  // Mark the hit position.
  const rel = at - start;
  const marked = region.slice(0, rel) + '>>>' + region.slice(rel, rel + 11) + '<<<' + region.slice(rel + 11);
  console.log(`  ${marked.replace(/\n/g, '\\n')}`);
  console.log('');
}

// And the full sentence containing the first hit, cleanly.
console.log('\n  === the full sentence containing char 36331');
let s = 36331;
while (s > 0 && injected[s] !== '.' && injected[s] !== '\n') s--;
let e = 36331;
while (e < injected.length && injected[e] !== '.' && injected[e] !== '\n') e++;
console.log(`  ${injected.slice(s + 1, e + 1).replace(/\n/g, ' ')}`);

console.log('\n  === the full sentence containing char 40785');
s = 40785;
while (s > 0 && injected[s] !== '.' && injected[s] !== '\n') s--;
e = 40785;
while (e < injected.length && injected[e] !== '.' && injected[e] !== '\n') e++;
console.log(`  ${injected.slice(s + 1, e + 1).replace(/\n/g, ' ')}`);

// Does the pack text contain the phrase twice in a row? The earlier
// output rendered as: unquoted "she thought,[[she thought,]]she thought," narration
// which would mean a duplicated phrase. Check it directly.
console.log('\n  === is there a duplicated phrase?');
const dup = 'she thought,"she thought,"';
console.log(`  the literal "${dup}" occurs: ${injected.includes(dup)}`);
const i = injected.indexOf('unquoted');
if (i !== -1) {
  console.log(`  the region around "unquoted":`);
  console.log(`    ${injected.slice(i - 20, i + 120).replace(/\n/g, '\\n')}`);
}
