#!/usr/bin/env node
'use strict';

/**
 * Scaffold a new pack: procedure §1, steps 3-7.
 *
 * WHY THIS EXISTS
 *
 * §1 said "Spin up a new pack" and left it as a manual ritual. Its
 * steps 3 through 7 are mechanical -- create the directory, write the
 * manifest, write the pattern files, write the validation config, build
 * the rule sidecar -- and doing them by hand means each new pack is
 * shaped slightly differently from the last one.
 *
 * MEASURED 2026-11-05: the three existing packs differ. The norns pack
 * has a rule sidecar; the creative-prose pack did not until today. The
 * norns pack has a validation config with 3 prompts; creative-prose has
 * 13. The norns pack has no CHANGELOG; creative-prose does not either.
 * None of that difference is meaningful, and all of it is accidental.
 *
 * WHAT THIS DOES, AND WHAT IT DOES NOT
 *
 * It creates the SKELETON: the manifest, the pattern files, the
 * validation config, and the sidecar. It does not decide WHAT the
 * pack teaches -- the rules, the prompts, the checks -- because those
 * are grounded in observed failures and in judgement, and a script
 * cannot make them.
 *
 * So it scaffolds, and it REPORTS what is still missing rather than
 * pretending the pack is done. A scaffolded pack with no rules in it
 * is a pack that teaches nothing, and the script says so.
 *
 * Usage:
 *   node scripts/scaffold_pack.js --pack-id <id> --name <name> \
 *     --type <technique|pattern|skill-bundle|composite> \
 *     [--description <text>] [--specialist <workspace-dir>] \
 *     [--sections <a,b,c>] [--dry-run]
 *
 * Exit codes: 0 = scaffold written, 1 = error.
 */

const fs = require('fs');
const os = require('os');
const path = require('path');

const ROOT = path.resolve(__dirname, '..');
const PACKS_DIR = path.join(ROOT, 'packs');

function parseArgs(argv) {
  const out = {
    type: 'pattern',
    sections: [],
    dryRun: false,
    license: 'MIT',
    author: 'The Lexicographer',
    steward: 'Brett Gershon / The Lexicographer',
  };
  for (let i = 2; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--pack-id') out.packId = argv[++i];
    else if (a === '--name') out.name = argv[++i];
    else if (a === '--type') out.type = argv[++i];
    else if (a === '--description') out.description = argv[++i];
    else if (a === '--specialist') out.specialist = argv[++i];
    else if (a === '--sections') out.sections = String(argv[++i]).split(',').map((s) => s.trim()).filter(Boolean);
    else if (a === '--license') out.license = argv[++i];
    else if (a === '--author') out.author = argv[++i];
    else if (a === '--steward') out.steward = argv[++i];
    else if (a === '--dry-run') out.dryRun = true;
  }
  return out;
}

const VALID_TYPES = ['technique', 'pattern', 'skill-bundle', 'composite'];

/**
 * The manifest.
 *
 * Shaped from the SPEC's schema (SPEC.md §3.6) and from the norns
 * pack, which is the closest model for a new domain pack: a `pattern`
 * pack whose entries point at pattern FILES rather than modules.
 */
function buildManifest(opts, sections) {
  return {
    syntaxisVersion: '1.0.0',
    packId: opts.packId,
    name: opts.name,
    description: opts.description || `${opts.name} technique pack.`,
    version: '0.1.0',
    type: opts.type,
    license: opts.license,
    author: opts.author,
    steward: opts.steward,
    governance: {
      reviewPolicy: 'human-gated',
      promotionThreshold: 0,
      deprecationPolicy: 'deprecated entries remain readable for one major version',
      checksumAlgorithm: 'sha256',
      growthMechanism: 'extraction-from-failures',
    },
    distribution: {
      canonical: `~/.openclaw/workspace/projects/syntaxis/packs/${opts.packId}/`,
      installedCopies: [],
      registry: 'https://github.com/openclaw/syntaxis-packs',
    },
    runtime: {
      moduleLoader: 'node',
    },
    entries: sections.map((s, i) => ({
      id: s.id,
      name: s.name,
      type: opts.type === 'technique' ? 'technique' : 'pattern',
      techniqueIds: s.techniqueIds,
      // A pattern pack's sections depend on each other in order; the
      // first depends on nothing.
      requires: i === 0 ? [] : [sections[i - 1].id],
      file: `./patterns/${s.id}.json`,
      deprecated: false,
    })),
  };
}

/**
 * A pattern file.
 *
 * The BODY IS A PLACEHOLDER on purpose. A pattern file's body is what
 * the model reads, and writing it needs the pack's actual rules --
 * grounded in observed failures. A scaffold that invented prose here
 * would produce a pack that teaches something nobody decided.
 *
 * So the body says what it is and what goes in it.
 */
function buildPattern(opts, section) {
  return {
    id: section.id,
    name: section.name,
    description: section.description || `${section.name} patterns.`,
    techniqueIds: section.techniqueIds,
    requires: [],
    body: `# ${section.name}

<!-- SCAFFOLD PLACEHOLDER. This body is what the model reads. Replace it
     with the pack's actual rules, each stated as a DO NOT with the
     concrete alternative. Grounded in observed failures, not invented.

     The rules you write here become:
       - the pack's rules.json entries (stable ids, derived from the
         rule's own text)
       - the checks in validation.json (each names the rule it verifies)
       - the corpus the ground-truth harness measures

     A pack with no rules teaches nothing. See procedure §1 step 4. -->

## Rules

- TODO: the first DO NOT rule for this section.

## Techniques

- TODO: the concrete technique this section teaches.
`,
  };
}

/**
 * The validation config.
 *
 * The prompts are PLACEHOLDERS too, for the same reason: a prompt is
 * a real task, and a real task comes from the domain.
 *
 * What IS filled in is the shape -- the fields the A/B runner reads --
 * so the pack is A/B-testable the moment real prompts are added.
 */
function buildValidation(opts, sections, specialist) {
  return {
    packId: opts.packId,
    description: `Validation configuration for A/B testing the ${opts.name} pack against a bare model.`,
    model: 'qwen2.5-coder:32b',
    systemMessage: specialist
      ? `You are working in the ${opts.name} domain. Follow these patterns and constraints:`
      : `You are working in the ${opts.name} domain. Follow these patterns and constraints:`,
    codeFenceLabel: 'text',
    prompts: sections.map((s, i) => ({
      label: `${i === 0 ? 'Simple' : i === 1 ? 'Medium' : 'Complex'}: ${s.name}`,
      prompt: `TODO: a real task in the ${s.name} domain. A prompt must be a thing a specialist would actually be asked to do -- not a description of one.`,
      exercises: [],
    })),
    checks: [],
  };
}

function main() {
  const opts = parseArgs(process.argv);

  if (!opts.packId) {
    console.error('usage: --pack-id <id> --name <name> [--type <type>] [--description <text>]');
    console.error('               [--specialist <dir>] [--sections a,b,c] [--dry-run]');
    process.exit(1);
  }
  if (!opts.name) {
    console.error('  ERROR: --name is required');
    process.exit(1);
  }
  if (!VALID_TYPES.includes(opts.type)) {
    console.error(`  ERROR: --type must be one of ${VALID_TYPES.join(', ')}`);
    process.exit(1);
  }
  if (!/^[a-z][a-z0-9-]*$/.test(opts.packId)) {
    console.error(`  ERROR: --pack-id must be kebab-case, got "${opts.packId}"`);
    process.exit(1);
  }

  const packDir = path.join(PACKS_DIR, opts.packId);
  if (fs.existsSync(packDir)) {
    console.error(`  ERROR: a pack already exists at ${packDir}`);
    console.error('  Pick another id, or work in the existing pack.');
    process.exit(1);
  }

  // The sections. Given, or derived from the specialist's workspace --
  // which is where §1 step 1 says to look.
  let sections = opts.sections.map((s) => ({
    id: s,
    name: s.replace(/-/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase()),
    techniqueIds: [s.replace(/-/g, '_')],
  }));

  let specialistNote = null;
  if (!sections.length && opts.specialist) {
    // The specialist's workspace. A bare name means the workspace
    // directory under ~/.openclaw (the usual form); an absolute path
    // is taken as given. The first version only accepted the bare
    // name, which made the script impossible to point at a
    // specialist outside ~/.openclaw -- and impossible to test.
    const specDir = path.isAbsolute(opts.specialist)
      ? opts.specialist
      : path.join(os.homedir(), '.openclaw', opts.specialist);
    const inbox = path.join(specDir, 'lexicon-inbox.md');
    if (!fs.existsSync(inbox)) {
      console.error(`  ERROR: no lexicon-inbox at ${inbox}`);
      console.error('  §1 step 1 says to read the specialist\'s workspace and inbox.');
      process.exit(1);
    }
    // The sections come from the SKILLS the specialist reports failures
    // in. The inbox's `skill` field names them.
    //
    // TWO INBOX FORMATS, and the first version of this parser only
    // handled one of them:
    //
    //   the norns inbox    "- 2026-11-05 | norns-clock | ..."
    //   the prose inbox    "- 2026-11-05 | creative-prose | ..."
    //
    // and both have a HEADER BLOCK of definition lines that start with
    // a dash:
    //
    //   - **confidence**: low | medium | high -- how established ...
    //
    // The first parser stripped a date prefix and took the first
    // remaining pipe-field, so on the norns inbox it read the header's
    // "**confidence**: low" as a SKILL NAME. It produced a pack with
    // nine sections named after markdown bold.
    const text = fs.readFileSync(inbox, 'utf8');
    const skills = new Set();
    for (const line of text.split('\n')) {
      const t = line.trim();
      if (!t.startsWith('-')) continue;
      // A definition line in the header block: "- **key**: value".
      if (/^-\s*\*\*/.test(t)) continue;
      // A real entry starts with a date.
      if (!/^-\s*\d{4}-\d{2}-\d{2}\b/.test(t)) continue;
      const afterDate = t.replace(/^-\s*\d{4}-\d{2}-\d{2}\b/, '');
      // The skill is the first pipe-field after the date. The date may
      // be followed by a pipe (so the first field is EMPTY) or by a
      // STATUS in brackets ("2026-07-17 [FOLDED 2026-07-17] | skill"),
      // so the first NON-EMPTY, non-bracketed field is the skill.
      const fields = afterDate.split('|').map((f) => f.trim());
      const skill = fields.find((f) => f && !/^\[.*\]$/.test(f)) || '';
      if (!skill || !/^[a-z][a-z0-9-]*$/i.test(skill)) continue;
      skills.add(skill);
    }
    sections = [...skills].sort().map((s) => ({
      id: s,
      name: s.replace(/-/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase()),
      techniqueIds: [s.replace(/-/g, '_')],
    }));
    specialistNote = `${skills.size} section(s) derived from ${inbox}`;
  }

  if (!sections.length) {
    sections = [{ id: opts.packId, name: opts.name, techniqueIds: [opts.packId] }];
    specialistNote = 'no sections given; using a single section named after the pack';
  }

  const manifest = buildManifest(opts, sections);
  const validation = buildValidation(opts, sections, opts.specialist);

  if (opts.dryRun) {
    console.log('=== WOULD WRITE ===');
    console.log(`  ${path.relative(ROOT, packDir)}/pack.json`);
    console.log(`  ${path.relative(ROOT, packDir)}/patterns/*.json  (${sections.length} file(s))`);
    console.log(`  ${path.relative(ROOT, packDir)}/validation.json`);
    console.log('');
    console.log('=== pack.json ===');
    console.log(JSON.stringify(manifest, null, 2));
    console.log('');
    if (specialistNote) console.log(`  note: ${specialistNote}`);
    return;
  }

  fs.mkdirSync(path.join(packDir, 'patterns'), { recursive: true });
  fs.writeFileSync(path.join(packDir, 'pack.json'), JSON.stringify(manifest, null, 2) + '\n');
  for (const s of sections) {
    fs.writeFileSync(
      path.join(packDir, 'patterns', `${s.id}.json`),
      JSON.stringify(buildPattern(opts, s), null, 2) + '\n');
  }
  fs.writeFileSync(path.join(packDir, 'validation.json'), JSON.stringify(validation, null, 2) + '\n');

  console.log(`  scaffolded ${path.relative(ROOT, packDir)}`);
  console.log(`    pack.json      (${manifest.entries.length} entry/entries)`);
  console.log(`    patterns/      (${sections.length} file(s): ${sections.map((s) => s.id).join(', ')})`);
  console.log(`    validation.json (${validation.prompts.length} prompt slot(s), 0 checks)`);
  if (specialistNote) console.log(`    note: ${specialistNote}`);

  // The pack is not DONE. Say so, and say what is left.
  console.log('');
  console.log('  NOT DONE. The scaffold is the skeleton; these are still empty:');
  console.log('    - the rule bodies in patterns/*.json  (procedure §1 step 4)');
  console.log('    - the checks in validation.json        (procedure §2)');
  console.log('    - the prompts in validation.json       (procedure §1 step 6)');
  console.log('    - rules.json                           (build_rules_sidecar.py)');
  console.log('    - the ground-truth corpus               (procedure §2 step 4)');
}

if (require.main === module) main();
