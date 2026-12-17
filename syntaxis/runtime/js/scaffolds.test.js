'use strict';

// Scaffold tests for Syntaxis runtime
// Uses Node.js built-in test runner (node:test)

const { describe, it } = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const path = require('path');
const os = require('os');
const { SyntaxisScaffolds, SyntaxisRuntime } = require('./syntaxis-runtime');

const SCAFFOLDS_DIR = path.join(__dirname, '..', '..', 'scaffolds');

describe('SyntaxisScaffolds — loading', () => {
  it('should load all 5 reference scaffolds', () => {
    const s = new SyntaxisScaffolds(SCAFFOLDS_DIR);
    s.load();
    const list = s.list();
    assert.strictEqual(list.length, 5, `Expected 5 scaffolds, got ${list.length}`);

    const ids = list.map(x => x.id).sort();
    assert.deepStrictEqual(ids, ['aleph-module', 'design-engine', 'nodejs-generic', 'norns-script', 'story-piece']);
  });

  it('each scaffold should have correct metadata', () => {
    const s = new SyntaxisScaffolds(SCAFFOLDS_DIR);
    s.load();
    for (const item of s.list()) {
      assert.ok(item.id, 'scaffold id missing');
      assert.ok(item.name, 'scaffold name missing');
      assert.ok(item.version, 'scaffold version missing');
      assert.ok(item.fileCount > 0, 'scaffold has no files');
    }
  });

  it('should throw SCAFFOLD_NOT_FOUND for unknown id', () => {
    const s = new SyntaxisScaffolds(SCAFFOLDS_DIR);
    s.load();
    assert.throws(() => s.get('nonexistent'), (err) => {
      assert.strictEqual(err.code, 'SCAFFOLD_NOT_FOUND');
      return true;
    });
  });
});

describe('SyntaxisScaffolds — norns-script', () => {
  it('should have correct manifest structure', () => {
    const s = new SyntaxisScaffolds(SCAFFOLDS_DIR);
    const m = s.get('norns-script');
    assert.strictEqual(m.scaffoldId, 'norns-script');
    assert.ok(m.variables.length >= 2, 'should have at least 2 variables');
    assert.ok(m.files.length >= 2, 'should have at least 2 files');
  });

  it('should declare norns-lua pack integration', () => {
    const s = new SyntaxisScaffolds(SCAFFOLDS_DIR);
    const integ = s.integrations('norns-script');
    assert.ok(integ.packs.length > 0, 'should have pack integrations');
    assert.strictEqual(integ.packs[0].packId, 'norns-lua');
  });

  it('should declare lua-syntax-check hook', () => {
    const s = new SyntaxisScaffolds(SCAFFOLDS_DIR);
    const integ = s.integrations('norns-script');
    const hookNames = integ.hooks.map(h => h.name);
    assert.ok(hookNames.includes('lua-syntax-check'), 'should declare lua-syntax-check hook');
  });

  it('should have codemap disabled', () => {
    const s = new SyntaxisScaffolds(SCAFFOLDS_DIR);
    const integ = s.integrations('norns-script');
    assert.strictEqual(integ.codemap.enabled, false);
  });

  it('should declare confidence symbols for norns API', () => {
    const s = new SyntaxisScaffolds(SCAFFOLDS_DIR);
    const integ = s.integrations('norns-script');
    assert.ok(integ.confidence.knownSymbols.length > 10, 'should have many known symbols');
    assert.ok(integ.confidence.knownSymbols.includes('engine.name'));
    assert.ok(integrations_knownImports(integ).includes('musicutil'));
  });

  it('should declare context budget of 8000 tokens', () => {
    const s = new SyntaxisScaffolds(SCAFFOLDS_DIR);
    const integ = s.integrations('norns-script');
    assert.strictEqual(integ.contextBudget.total, 8000);
  });

  it('should instantiate to a temp directory with correct files', () => {
    const s = new SyntaxisScaffolds(SCAFFOLDS_DIR);
    const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'scaffold-test-'));
    try {
      const result = s.instantiate('norns-script', tmpDir, {
        PROJECT_NAME: 'my-test-script',
        ENGINE_NAME: 'PolyPerc'
      });
      assert.ok(result.files.length >= 2, 'should write at least 2 files');
      assert.ok(result.files.includes('my-test-script.lua'), 'should create my-test-script.lua');
      assert.ok(result.files.includes('README.md'), 'should create README.md');

      // Verify hooks ran (integration #6: Hooks → Scaffolds)
      assert.ok(result.hooks, 'instantiate result should include hooks field');
      assert.ok(result.hooks.ran > 0, 'should have run at least one hook');
      assert.strictEqual(result.hooks.failed, 0, 'no hooks should fail on a valid scaffold');
      const luaHook = result.hooks.results.find(r => r.name === 'lua-syntax-check');
      assert.ok(luaHook, 'should have lua-syntax-check result');
      assert.strictEqual(luaHook.status, 'passed', 'lua-syntax-check should pass');
      assert.strictEqual(luaHook.file, 'my-test-script.lua');

      // Verify the Lua file exists and has substituted content
      const luaPath = path.join(tmpDir, 'my-test-script.lua');
      assert.ok(fs.existsSync(luaPath), 'Lua file should exist');
      const luaContent = fs.readFileSync(luaPath, 'utf8');
      assert.ok(luaContent.includes('my-test-script'), 'should have project name in content');
      assert.ok(luaContent.includes("engine.name = 'PolyPerc'"), 'should have engine name substituted');
      assert.ok(!luaContent.includes('{{PROJECT_NAME}}'), 'should not have unsubstituted variables');
      assert.ok(!luaContent.includes('{{ENGINE_LINE}}'), 'should not have unsubstituted ENGINE_LINE');

      // Verify Lua structure
      assert.ok(luaContent.includes('function init()'), 'should have init function');
      assert.ok(luaContent.includes('function enc('), 'should have enc function');
      assert.ok(luaContent.includes('function key('), 'should have key function');
      assert.ok(luaContent.includes('function redraw()'), 'should have redraw function');
      assert.ok(luaContent.includes('function cleanup()'), 'should have cleanup function');
      assert.ok(luaContent.includes('screen.clear()'), 'should call screen.clear in redraw');
      assert.ok(luaContent.includes('screen.update()'), 'should call screen.update in redraw');
    } finally {
      fs.rmSync(tmpDir, { recursive: true, force: true });
    }
  });

  it('should handle ENGINE_NAME=none', () => {
    const s = new SyntaxisScaffolds(SCAFFOLDS_DIR);
    const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'scaffold-test-'));
    try {
      s.instantiate('norns-script', tmpDir, {
        PROJECT_NAME: 'no-engine',
        ENGINE_NAME: 'none'
      });
      const luaPath = path.join(tmpDir, 'no-engine.lua');
      const luaContent = fs.readFileSync(luaPath, 'utf8');
      assert.ok(luaContent.includes('No engine for this script'), 'should have no-engine comment');
      assert.ok(!luaContent.includes("engine.name ="), 'should not set engine.name');
    } finally {
      fs.rmSync(tmpDir, { recursive: true, force: true });
    }
  });

  it('should use default variable values when not provided', () => {
    const s = new SyntaxisScaffolds(SCAFFOLDS_DIR);
    const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'scaffold-test-'));
    try {
      s.instantiate('norns-script', tmpDir, {});
      const luaPath = path.join(tmpDir, 'untitled.lua');
      assert.ok(fs.existsSync(luaPath), 'should use default PROJECT_NAME=untitled');
    } finally {
      fs.rmSync(tmpDir, { recursive: true, force: true });
    }
  });
});

describe('SyntaxisScaffolds — design-engine', () => {
  it('should have correct manifest structure', () => {
    const s = new SyntaxisScaffolds(SCAFFOLDS_DIR);
    const m = s.get('design-engine');
    assert.strictEqual(m.scaffoldId, 'design-engine');
    assert.ok(m.files.length >= 5, 'should have at least 5 files');
  });

  it('should declare spatial-composition pack integration', () => {
    const s = new SyntaxisScaffolds(SCAFFOLDS_DIR);
    const integ = s.integrations('design-engine');
    assert.ok(integ.packs.length > 0, 'should have pack integrations');
    assert.strictEqual(integ.packs[0].packId, 'spatial-composition');
  });

  it('should declare js-lint-check hook', () => {
    const s = new SyntaxisScaffolds(SCAFFOLDS_DIR);
    const integ = s.integrations('design-engine');
    const hookNames = integ.hooks.map(h => h.name);
    assert.ok(hookNames.includes('js-lint-check'), 'should declare js-lint-check hook');
  });

  it('should have codemap enabled', () => {
    const s = new SyntaxisScaffolds(SCAFFOLDS_DIR);
    const integ = s.integrations('design-engine');
    assert.strictEqual(integ.codemap.enabled, true);
  });

  it('should declare context budget of 12000 tokens', () => {
    const s = new SyntaxisScaffolds(SCAFFOLDS_DIR);
    const integ = s.integrations('design-engine');
    assert.strictEqual(integ.contextBudget.total, 12000);
  });

  it('should instantiate with correct file structure', () => {
    const s = new SyntaxisScaffolds(SCAFFOLDS_DIR);
    const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'scaffold-test-'));
    try {
      const result = s.instantiate('design-engine', tmpDir, {
        PROJECT_NAME: 'my-engine',
        CANVAS_WIDTH: '800',
        CANVAS_HEIGHT: '600'
      });
      assert.ok(result.files.includes('package.json'), 'should create package.json');
      assert.ok(result.files.includes('src/engine.js'), 'should create src/engine.js');
      assert.ok(result.files.includes('src/canvas.js'), 'should create src/canvas.js');
      assert.ok(result.files.includes('src/output.js'), 'should create src/output.js');
      assert.ok(result.files.includes('src/textures.js'), 'should create src/textures.js');
      assert.ok(result.files.includes('config.json'), 'should create config.json');
      assert.ok(result.files.includes('README.md'), 'should create README.md');

      // Verify config.json has substituted values
      const configPath = path.join(tmpDir, 'config.json');
      const config = JSON.parse(fs.readFileSync(configPath, 'utf8'));
      assert.strictEqual(config.project, 'my-engine');
      assert.strictEqual(config.canvas.width, 800);
      assert.strictEqual(config.canvas.height, 600);

      // Verify engine.js has substituted project name
      const enginePath = path.join(tmpDir, 'src/engine.js');
      const engineContent = fs.readFileSync(enginePath, 'utf8');
      assert.ok(engineContent.includes('my-engine'), 'should have project name in engine.js');
      assert.ok(!engineContent.includes('{{PROJECT_NAME}}'), 'should not have unsubstituted variables');
    } finally {
      fs.rmSync(tmpDir, { recursive: true, force: true });
    }
  });
});

describe('SyntaxisScaffolds — nodejs-generic', () => {
  it('should have correct manifest structure', () => {
    const s = new SyntaxisScaffolds(SCAFFOLDS_DIR);
    const m = s.get('nodejs-generic');
    assert.strictEqual(m.scaffoldId, 'nodejs-generic');
    assert.ok(m.files.length >= 5, 'should have at least 5 files');
  });

  it('should declare no packs (generic project)', () => {
    const s = new SyntaxisScaffolds(SCAFFOLDS_DIR);
    const integ = s.integrations('nodejs-generic');
    assert.strictEqual(integ.packs.length, 0, 'should have no pack integrations');
  });

  it('should declare multiple hooks', () => {
    const s = new SyntaxisScaffolds(SCAFFOLDS_DIR);
    const integ = s.integrations('nodejs-generic');
    assert.ok(integ.hooks.length >= 3, 'should declare at least 3 hooks');
    const hookNames = integ.hooks.map(h => h.name);
    assert.ok(hookNames.includes('js-lint-check'));
    assert.ok(hookNames.includes('format-check'));
    assert.ok(hookNames.includes('import-resolution-check'));
  });

  it('should have codemap enabled', () => {
    const s = new SyntaxisScaffolds(SCAFFOLDS_DIR);
    const integ = s.integrations('nodejs-generic');
    assert.strictEqual(integ.codemap.enabled, true);
  });

  it('should declare context budget of 10000 tokens', () => {
    const s = new SyntaxisScaffolds(SCAFFOLDS_DIR);
    const integ = s.integrations('nodejs-generic');
    assert.strictEqual(integ.contextBudget.total, 10000);
  });

  it('should instantiate with correct file structure', () => {
    const s = new SyntaxisScaffolds(SCAFFOLDS_DIR);
    const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'scaffold-test-'));
    try {
      const result = s.instantiate('nodejs-generic', tmpDir, {
        PROJECT_NAME: 'my-app',
        PROJECT_DESCRIPTION: 'A test app'
      });
      assert.ok(result.files.includes('package.json'), 'should create package.json');
      assert.ok(result.files.includes('src/index.js'), 'should create src/index.js');
      assert.ok(result.files.includes('test/index.test.js'), 'should create test/index.test.js');
      assert.ok(result.files.includes('eslint.config.mjs'), 'should create eslint.config.mjs');
      assert.ok(result.files.includes('.prettierrc'), 'should create .prettierrc');
      assert.ok(result.files.includes('.gitignore'), 'should create .gitignore');
      assert.ok(result.files.includes('README.md'), 'should create README.md');

      // Verify package.json has substituted values
      const pkgPath = path.join(tmpDir, 'package.json');
      const pkg = JSON.parse(fs.readFileSync(pkgPath, 'utf8'));
      assert.strictEqual(pkg.name, 'my-app');
      assert.strictEqual(pkg.description, 'A test app');

      // Verify index.js has substituted content
      const indexPath = path.join(tmpDir, 'src/index.js');
      const indexContent = fs.readFileSync(indexPath, 'utf8');
      assert.ok(indexContent.includes('my-app'), 'should have project name');
      assert.ok(!indexContent.includes('{{PROJECT_NAME}}'), 'should not have unsubstituted variables');
    } finally {
      fs.rmSync(tmpDir, { recursive: true, force: true });
    }
  });
});

describe('SyntaxisRuntime scaffold integration', () => {
  it('should load scaffolds via SyntaxisRuntime', () => {
    const packDir = path.join(__dirname, '..', '..', 'packs', 'spatial-composition');
    const r = new SyntaxisRuntime(packDir);
    r.loadScaffolds();
    const list = r.listScaffolds();
    assert.ok(list.length === 5, `Expected 5 scaffolds, got ${list.length}`);
    const ids = list.map(x => x.id).sort();
    assert.deepStrictEqual(ids, ['aleph-module', 'design-engine', 'nodejs-generic', 'norns-script', 'story-piece']);
  });

  it('should instantiate scaffold via SyntaxisRuntime', () => {
    const packDir = path.join(__dirname, '..', '..', 'packs', 'spatial-composition');
    const r = new SyntaxisRuntime(packDir);
    r.loadScaffolds();
    const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'scaffold-test-'));
    try {
      const result = r.instantiateScaffold('norns-script', tmpDir, { PROJECT_NAME: 'rt-test' });
      assert.ok(result.files.includes('rt-test.lua'));
      assert.ok(fs.existsSync(path.join(tmpDir, 'rt-test.lua')));
    } finally {
      fs.rmSync(tmpDir, { recursive: true, force: true });
    }
  });

  it('should get scaffold integrations via SyntaxisRuntime', () => {
    const packDir = path.join(__dirname, '..', '..', 'packs', 'spatial-composition');
    const r = new SyntaxisRuntime(packDir);
    r.loadScaffolds();
    const integ = r.scaffoldIntegrations('norns-script');
    assert.ok(integ.packs.length > 0);
    assert.strictEqual(integ.packs[0].packId, 'norns-lua');
  });
});

describe('SyntaxisScaffolds — error handling', () => {
  it('should throw SCAFFOLD_VARIABLE_MISSING for required variable without default', () => {
    // This test uses a scaffold with a required variable and no default.
    // norns-script has PROJECT_NAME with a default, so we test the error path
    // by checking that the error code exists in SyntaxisError usage.
    // We simulate by creating a minimal scaffold in a temp dir.
    const tmpScaffoldDir = fs.mkdtempSync(path.join(os.tmpdir(), 'scaffold-dir-'));
    try {
      const scaffoldSubDir = path.join(tmpScaffoldDir, 'test-required');
      fs.mkdirSync(scaffoldSubDir, { recursive: true });
      fs.mkdirSync(path.join(scaffoldSubDir, 'files'), { recursive: true });
      fs.writeFileSync(path.join(scaffoldSubDir, 'files', 'test.txt'), 'hello');
      fs.writeFileSync(path.join(scaffoldSubDir, 'scaffold.json'), JSON.stringify({
        syntaxisVersion: '1.0.0',
        scaffoldId: 'test-required',
        name: 'Test',
        version: '1.0.0',
        variables: [
          { name: 'NEEDED', description: 'Required var', required: true }
        ],
        files: [
          { source: 'files/test.txt', target: 'test.txt' }
        ]
      }));
      const s = new SyntaxisScaffolds(tmpScaffoldDir);
      s.load();
      const tmpTarget = fs.mkdtempSync(path.join(os.tmpdir(), 'scaffold-target-'));
      try {
        assert.throws(() => s.instantiate('test-required', tmpTarget, {}), (err) => {
          assert.strictEqual(err.code, 'SCAFFOLD_VARIABLE_MISSING');
          return true;
        });
      } finally {
        fs.rmSync(tmpTarget, { recursive: true, force: true });
      }
    } finally {
      fs.rmSync(tmpScaffoldDir, { recursive: true, force: true });
    }
  });

  it('should throw SCAFFOLD_FILE_MISSING for missing source file', () => {
    const tmpScaffoldDir = fs.mkdtempSync(path.join(os.tmpdir(), 'scaffold-dir-'));
    try {
      const scaffoldSubDir = path.join(tmpScaffoldDir, 'test-missing');
      fs.mkdirSync(scaffoldSubDir, { recursive: true });
      fs.writeFileSync(path.join(scaffoldSubDir, 'scaffold.json'), JSON.stringify({
        syntaxisVersion: '1.0.0',
        scaffoldId: 'test-missing',
        name: 'Test',
        version: '1.0.0',
        files: [
          { source: 'files/nonexistent.txt', target: 'out.txt' }
        ]
      }));
      const s = new SyntaxisScaffolds(tmpScaffoldDir);
      s.load();
      const tmpTarget = fs.mkdtempSync(path.join(os.tmpdir(), 'scaffold-target-'));
      try {
        assert.throws(() => s.instantiate('test-missing', tmpTarget, {}), (err) => {
          assert.strictEqual(err.code, 'SCAFFOLD_FILE_MISSING');
          return true;
        });
      } finally {
        fs.rmSync(tmpTarget, { recursive: true, force: true });
      }
    } finally {
      fs.rmSync(tmpScaffoldDir, { recursive: true, force: true });
    }
  });
});

// Helper function
function integrations_knownImports(integ) {
  return integ.confidence.knownImports || [];
}

// ---------------------------------------------------------------------------
// Hook enforcement tests (integration #6: Hooks → Scaffolds runtime)
// ---------------------------------------------------------------------------

describe('SyntaxisScaffolds — hook enforcement', () => {
  it('should run hooks automatically on instantiate and return hook results', () => {
    const s = new SyntaxisScaffolds(SCAFFOLDS_DIR);
    const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'hook-auto-'));
    try {
      const result = s.instantiate('norns-script', tmpDir, {
        PROJECT_NAME: 'hook-test',
        ENGINE_NAME: 'PolyPerc'
      });
      assert.ok(result.hooks, 'should return hooks field');
      assert.ok(result.hooks.ran > 0, 'should have run hooks');
      assert.strictEqual(result.hooks.failed, 0, 'no hooks should fail');
      assert.ok(result.hooks.results.length > 0, 'should have results array');
    } finally {
      fs.rmSync(tmpDir, { recursive: true, force: true });
    }
  });

  it('should abort instantiation when a blocking hook fails', () => {
    const tmpScaffoldDir = fs.mkdtempSync(path.join(os.tmpdir(), 'blocking-scaffold-'));
    try {
      const scaffoldSubDir = path.join(tmpScaffoldDir, 'test-blocking-hook');
      fs.mkdirSync(path.join(scaffoldSubDir, 'files'), { recursive: true });
      // Intentionally broken Lua (unbalanced)
      fs.writeFileSync(path.join(scaffoldSubDir, 'files', 'broken.lua'),
        'function init()\n  screen.clear()\n-- missing end!\n');
      fs.writeFileSync(path.join(scaffoldSubDir, 'scaffold.json'), JSON.stringify({
        syntaxisVersion: '1.0.0',
        scaffoldId: 'test-blocking-hook',
        name: 'Test Blocking',
        version: '1.0.0',
        variables: [],
        files: [{ source: 'files/broken.lua', target: 'broken.lua' }],
        integrations: {
          hooks: [{
            name: 'lua-syntax-check',
            script: '~/.openclaw/workspace/hooks/lua-syntax-check.sh',
            filePattern: '*.lua',
            blocking: true
          }]
        }
      }));
      const s = new SyntaxisScaffolds(tmpScaffoldDir);
      s.load();
      const tmpTarget = fs.mkdtempSync(path.join(os.tmpdir(), 'blocking-target-'));
      try {
        assert.throws(() => s.instantiate('test-blocking-hook', tmpTarget, {}), (err) => {
          assert.strictEqual(err.code, 'SCAFFOLD_HOOK_FAILED');
          assert.ok(err.message.includes('lua-syntax-check'));
          return true;
        });
      } finally {
        fs.rmSync(tmpTarget, { recursive: true, force: true });
      }
    } finally {
      fs.rmSync(tmpScaffoldDir, { recursive: true, force: true });
    }
  });

  it('should continue instantiation when a non-blocking hook fails', () => {
    const tmpScaffoldDir = fs.mkdtempSync(path.join(os.tmpdir(), 'nonblocking-scaffold-'));
    try {
      const scaffoldSubDir = path.join(tmpScaffoldDir, 'test-nb-hook');
      fs.mkdirSync(path.join(scaffoldSubDir, 'files'), { recursive: true });
      fs.writeFileSync(path.join(scaffoldSubDir, 'files', 'test.lua'),
        'function init()\n  screen.clear()\nend\n');
      fs.writeFileSync(path.join(scaffoldSubDir, 'scaffold.json'), JSON.stringify({
        syntaxisVersion: '1.0.0',
        scaffoldId: 'test-nb-hook',
        name: 'Test Non-Blocking',
        version: '1.0.0',
        variables: [],
        files: [{ source: 'files/test.lua', target: 'test.lua' }],
        integrations: {
          hooks: [
            {
              name: 'lua-syntax-check',
              script: '~/.openclaw/workspace/hooks/lua-syntax-check.sh',
              filePattern: '*.lua',
              blocking: true
            },
            {
              name: 'always-fail',
              script: '/usr/bin/false',
              filePattern: '*.lua',
              blocking: false
            }
          ]
        }
      }));
      const s = new SyntaxisScaffolds(tmpScaffoldDir);
      s.load();
      const tmpTarget = fs.mkdtempSync(path.join(os.tmpdir(), 'nb-target-'));
      try {
        const result = s.instantiate('test-nb-hook', tmpTarget, {});
        assert.ok(result.hooks, 'should return hooks field');
        assert.strictEqual(result.hooks.failed, 1, 'one non-blocking hook should fail');
        assert.ok(result.hooks.passed >= 1, 'blocking hook should pass');
        const failedHook = result.hooks.results.find(r => r.status === 'failed');
        assert.ok(failedHook, 'should have a failed result');
        assert.strictEqual(failedHook.blocking, false, 'failed hook should be non-blocking');
      } finally {
        fs.rmSync(tmpTarget, { recursive: true, force: true });
      }
    } finally {
      fs.rmSync(tmpScaffoldDir, { recursive: true, force: true });
    }
  });

  it('should skip hooks whose script does not exist', () => {
    const tmpScaffoldDir = fs.mkdtempSync(path.join(os.tmpdir(), 'skip-scaffold-'));
    try {
      const scaffoldSubDir = path.join(tmpScaffoldDir, 'test-skip-hook');
      fs.mkdirSync(path.join(scaffoldSubDir, 'files'), { recursive: true });
      fs.writeFileSync(path.join(scaffoldSubDir, 'files', 'test.lua'),
        'function init()\nend\n');
      fs.writeFileSync(path.join(scaffoldSubDir, 'scaffold.json'), JSON.stringify({
        syntaxisVersion: '1.0.0',
        scaffoldId: 'test-skip-hook',
        name: 'Test Skip',
        version: '1.0.0',
        variables: [],
        files: [{ source: 'files/test.lua', target: 'test.lua' }],
        integrations: {
          hooks: [{
            name: 'missing-hook',
            script: '~/nonexistent/hook.sh',
            filePattern: '*.lua',
            blocking: true
          }]
        }
      }));
      const s = new SyntaxisScaffolds(tmpScaffoldDir);
      s.load();
      const tmpTarget = fs.mkdtempSync(path.join(os.tmpdir(), 'skip-target-'));
      try {
        const result = s.instantiate('test-skip-hook', tmpTarget, {});
        assert.strictEqual(result.hooks.skipped, 1, 'should skip missing script');
        assert.strictEqual(result.hooks.ran, 0, 'should not run anything');
        const skipped = result.hooks.results.find(r => r.status === 'skipped');
        assert.ok(skipped, 'should have a skipped result');
        assert.ok(skipped.reason.includes('not found'), 'should have reason');
      } finally {
        fs.rmSync(tmpTarget, { recursive: true, force: true });
      }
    } finally {
      fs.rmSync(tmpScaffoldDir, { recursive: true, force: true });
    }
  });

  it('should not run hooks for files that do not match the filePattern', () => {
    const tmpScaffoldDir = fs.mkdtempSync(path.join(os.tmpdir(), 'nomatch-scaffold-'));
    try {
      const scaffoldSubDir = path.join(tmpScaffoldDir, 'test-nomatch');
      fs.mkdirSync(path.join(scaffoldSubDir, 'files'), { recursive: true });
      fs.writeFileSync(path.join(scaffoldSubDir, 'files', 'test.txt'), 'hello');
      fs.writeFileSync(path.join(scaffoldSubDir, 'scaffold.json'), JSON.stringify({
        syntaxisVersion: '1.0.0',
        scaffoldId: 'test-nomatch',
        name: 'Test No Match',
        version: '1.0.0',
        variables: [],
        files: [{ source: 'files/test.txt', target: 'test.txt' }],
        integrations: {
          hooks: [{
            name: 'lua-syntax-check',
            script: '~/.openclaw/workspace/hooks/lua-syntax-check.sh',
            filePattern: '*.lua',
            blocking: true
          }]
        }
      }));
      const s = new SyntaxisScaffolds(tmpScaffoldDir);
      s.load();
      const tmpTarget = fs.mkdtempSync(path.join(os.tmpdir(), 'nomatch-target-'));
      try {
        const result = s.instantiate('test-nomatch', tmpTarget, {});
        assert.strictEqual(result.hooks.ran, 0, 'should not run hooks for non-matching files');
        const noMatch = result.hooks.results.find(r => r.status === 'no-match');
        assert.ok(noMatch, 'should have a no-match result');
      } finally {
        fs.rmSync(tmpTarget, { recursive: true, force: true });
      }
    } finally {
      fs.rmSync(tmpScaffoldDir, { recursive: true, force: true });
    }
  });
});
describe('SyntaxisScaffolds — variable and path safety', () => {
  function makeTempScaffold(manifest, files) {
    const tmpScaffoldDir = fs.mkdtempSync(path.join(os.tmpdir(), 'scaffold-safe-'));
    const sub = path.join(tmpScaffoldDir, manifest.scaffoldId);
    fs.mkdirSync(path.join(sub, 'files'), { recursive: true });
    for (const [name, content] of Object.entries(files)) {
      fs.writeFileSync(path.join(sub, 'files', name), content);
    }
    fs.writeFileSync(path.join(sub, 'scaffold.json'), JSON.stringify(manifest));
    return tmpScaffoldDir;
  }

  it('should neutralize a variable value that breaks out of a shell quote', () => {
    const tmpScaffoldDir = makeTempScaffold({
      syntaxisVersion: '1.0.0',
      scaffoldId: 'test-inject',
      name: 'Test',
      version: '1.0.0',
      variables: [{ name: 'NAME', description: 'n', default: 'x', required: true }],
      files: [{ source: 'files/a.txt', target: 'a.txt' }],
      postInstantiate: ["echo 'hi {{NAME}}'"],
    }, { 'a.txt': 'hello' });
    const tmpTarget = fs.mkdtempSync(path.join(os.tmpdir(), 'scaffold-inject-'));
    const marker = path.join(tmpTarget, 'PWNED');
    try {
      const s = new SyntaxisScaffolds(tmpScaffoldDir);
      s.load();
      // The payload tries to close the quote and run a second command.
      // It must be neutralised: no second command runs, no marker file.
      const result = s.instantiate('test-inject', tmpTarget, { NAME: `x'; touch ${marker}; echo '` });
      assert.strictEqual(result.commands.length, 1);
      assert.ok(!fs.existsSync(marker), 'injection must not execute');
      assert.ok(result.commands[0].includes("'\\''"), 'quote should be escaped');
    } finally {
      fs.rmSync(tmpTarget, { recursive: true, force: true });
      fs.rmSync(tmpScaffoldDir, { recursive: true, force: true });
    }
  });

  it('should escape a single quote inside a shell value rather than execute it', () => {
    const tmpScaffoldDir = makeTempScaffold({
      syntaxisVersion: '1.0.0',
      scaffoldId: 'test-quote',
      name: 'Test',
      version: '1.0.0',
      variables: [{ name: 'NAME', description: 'n', default: 'x', required: true }],
      files: [{ source: 'files/a.txt', target: 'a.txt' }],
      postInstantiate: ["echo 'hi {{NAME}}'"],
    }, { 'a.txt': 'hello' });
    const tmpTarget = fs.mkdtempSync(path.join(os.tmpdir(), 'scaffold-quote-'));
    try {
      const s = new SyntaxisScaffolds(tmpScaffoldDir);
      s.load();
      const result = s.instantiate('test-quote', tmpTarget, { NAME: "it's fine" });
      assert.strictEqual(result.commands.length, 1);
      assert.ok(result.commands[0].includes("it'\\''s fine"), 'quote should be escaped, not stripped');
    } finally {
      fs.rmSync(tmpTarget, { recursive: true, force: true });
      fs.rmSync(tmpScaffoldDir, { recursive: true, force: true });
    }
  });

  it('should reject a target path that escapes the instantiation directory', () => {
    const tmpScaffoldDir = makeTempScaffold({
      syntaxisVersion: '1.0.0',
      scaffoldId: 'test-escape',
      name: 'Test',
      version: '1.0.0',
      variables: [{ name: 'NAME', description: 'n', default: 'x', required: true }],
      files: [{ source: 'files/a.txt', target: '{{NAME}}.txt' }],
    }, { 'a.txt': 'hello' });
    const tmpTarget = fs.mkdtempSync(path.join(os.tmpdir(), 'scaffold-escape-'));
    try {
      const s = new SyntaxisScaffolds(tmpScaffoldDir);
      s.load();
      assert.throws(() => s.instantiate('test-escape', tmpTarget, { NAME: '../escaped' }), (err) => {
        assert.strictEqual(err.code, 'SCAFFOLD_PATH_ESCAPE');
        return true;
      });
    } finally {
      fs.rmSync(tmpTarget, { recursive: true, force: true });
      fs.rmSync(tmpScaffoldDir, { recursive: true, force: true });
    }
  });

  it('should reject a variable value that does not match its pattern', () => {
    const tmpScaffoldDir = makeTempScaffold({
      syntaxisVersion: '1.0.0',
      scaffoldId: 'test-pattern',
      name: 'Test',
      version: '1.0.0',
      variables: [{ name: 'NAME', description: 'n', default: 'ok', required: true, pattern: '^[A-Za-z_][A-Za-z0-9_]*$' }],
      files: [{ source: 'files/a.txt', target: '{{NAME}}.txt' }],
    }, { 'a.txt': 'hello' });
    const tmpTarget = fs.mkdtempSync(path.join(os.tmpdir(), 'scaffold-pattern-'));
    try {
      const s = new SyntaxisScaffolds(tmpScaffoldDir);
      s.load();
      assert.throws(() => s.instantiate('test-pattern', tmpTarget, { NAME: '9bad-name' }), (err) => {
        assert.strictEqual(err.code, 'SCAFFOLD_VARIABLE_INVALID');
        return true;
      });
      // A valid value still instantiates.
      const ok = s.instantiate('test-pattern', tmpTarget, { NAME: 'good_name' });
      assert.ok(ok.files.includes('good_name.txt'));
    } finally {
      fs.rmSync(tmpTarget, { recursive: true, force: true });
      fs.rmSync(tmpScaffoldDir, { recursive: true, force: true });
    }
  });
});

describe('SyntaxisScaffolds — aleph-module', () => {
  it('should instantiate a coherent Aleph module directory', () => {
    const tmpTarget = fs.mkdtempSync(path.join(os.tmpdir(), 'aleph-module-'));
    try {
      const s = new SyntaxisScaffolds(SCAFFOLDS_DIR);
      s.load();
      const result = s.instantiate('aleph-module', tmpTarget, { MODULE_NAME: 'gain' });

      // The file set is fixed: the Makefile is named Makefile, params are params.*
      assert.deepStrictEqual(result.files.slice().sort(), [
        'Makefile', 'gain.c', 'gain.lds',
        'module_custom.h', 'params.c', 'params.h', 'version.mk'
      ]);

      // No placeholder may survive into an instantiated file.
      for (const f of result.files) {
        const content = fs.readFileSync(path.join(tmpTarget, f), 'utf8');
        assert.ok(!content.includes('{{'), `${f} still contains a placeholder`);
      }

      // The Blackfin object format must survive parameterisation.
      const lds = fs.readFileSync(path.join(tmpTarget, 'gain.lds'), 'utf8');
      assert.ok(lds.includes('OUTPUT_FORMAT("elf32-bfin"'), 'lds lost the Blackfin output format');

      // module_name must not drift from the generated filenames.
      const mk = fs.readFileSync(path.join(tmpTarget, 'Makefile'), 'utf8');
      assert.ok(mk.includes('module_name = gain'), 'Makefile module_name did not follow MODULE_NAME');
      assert.ok(mk.includes('gain.o'), 'Makefile does not compile gain.c');
      assert.ok(mk.includes('gain.c'), 'Makefile sim sources do not include gain.c');

      // The two include guards must be distinct, and params.h keeps its name.
      const custom = fs.readFileSync(path.join(tmpTarget, 'module_custom.h'), 'utf8');
      const params = fs.readFileSync(path.join(tmpTarget, 'params.h'), 'utf8');
      const customGuard = custom.match(/#ifndef\s+(\S+)/)[1];
      const paramsGuard = params.match(/#ifndef\s+(\S+)/)[1];
      assert.notStrictEqual(customGuard, paramsGuard, 'include guards collide');
      assert.ok(customGuard.includes('CUSTOM'), 'module_custom.h guard is not namespaced');
      assert.ok(paramsGuard.includes('PARAMS'), 'params.h guard is not namespaced');
      assert.ok(custom.includes('#include "params.h"'), 'params.h must be included by its real name');

      // The module source must declare the lifecycle the firmware calls.
      const src = fs.readFileSync(path.join(tmpTarget, 'gain.c'), 'utf8');
      assert.ok(src.includes('void module_init(void)'), 'missing module_init');
      assert.ok(src.includes('void module_process_frame(void)'), 'missing module_process_frame');
      assert.ok(src.includes('"gain"'), 'gModuleData->name does not match MODULE_NAME');
    } finally {
      fs.rmSync(tmpTarget, { recursive: true, force: true });
    }
  });
});
