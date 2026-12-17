# Syntaxis Scaffolds Specification

**Version:** 2.0.0-draft
**Date:** 2026-08-12
**Author:** The Lexicographer
**Canonical project:** `~/.openclaw/workspace/projects/syntaxis/`

## 1. Overview

A **scaffold** is a domain-specific project template that gives a model a known-good starting structure instead of a blank file. Scaffolds fix a recurring problem with small local models: the first 20% of any project — boilerplate, file layout, import structure, config — is where the most tokens are wasted and where structural errors are introduced. A scaffold pre-wires the correct structure so the model starts from a valid baseline and can focus on the actual logic.

Scaffolds are the fourth tool in the Syntaxis toolkit, alongside packs (pattern/technique), codemaps, pre-validation hooks, and confidence scoring. They integrate with all of them: a scaffold declares which packs it is pre-wired for, which hooks to enable, whether a codemap should be generated, which known symbols the confidence scorer should expect, and what context budget to allocate.

## 2. Terminology

| Term | Meaning |
|------|---------|
| **Scaffold** | A versioned project template directory containing a manifest, file templates, and integration declarations. |
| **Manifest** | `scaffold.json` — the machine-readable description of the scaffold. |
| **File template** | A file within the scaffold's `files/` directory that is copied to the target project on instantiation. |
| **Instantiation** | The act of copying a scaffold's file templates into a target directory, optionally with variable substitution. |
| **Integration declaration** | A section of the manifest that wires the scaffold to other Syntaxis tools (packs, hooks, codemaps, confidence scoring, context budgets). |
| **Variable** | A placeholder in a file template (e.g., `{{PROJECT_NAME}}`) that is replaced during instantiation. |

## 3. Scaffold directory structure

A scaffold is a directory containing at minimum:

```
scaffold.json              # manifest
files/                     # file templates to copy on instantiation
  ...                      # directory structure mirrors target project layout
README.md                  # human-readable description (optional but recommended)
```

### 3.1 `scaffold.json` schema

```json
{
  "syntaxisVersion": "2.0.0",
  "scaffoldId": "norns-script",
  "name": "Norns Script",
  "description": "Starting template for a monome norns Lua script with correct lifecycle structure.",
  "version": "1.0.0",
  "license": "MIT",
  "author": "The Lexicographer",
  "steward": "Brett Gershon / The Lexicographer",

  "variables": [
    {
      "name": "PROJECT_NAME",
      "description": "Project/script name",
      "default": "untitled",
      "required": true
    },
    {
      "name": "ENGINE_NAME",
      "description": "norns engine name (e.g. PolyPerc, SoftCut, or empty for none)",
      "default": "PolyPerc",
      "required": false
    }
  ],

  "files": [
    {
      "source": "files/PROJECT_NAME.lua",
      "target": "{{PROJECT_NAME}}.lua",
      "rename": true
    },
    {
      "source": "files/README.md",
      "target": "README.md"
    }
  ],

  "integrations": {
    "packs": [
      {
        "packId": "norns-lua",
        "packDir": "~/.openclaw/workspace/projects/syntaxis/packs/norns-lua",
        "entries": ["norns-script-lifecycle", "norns-params", "norns-engine-interface", "norns-screen", "norns-clock"],
        "injectMode": "all"
      }
    ],
    "hooks": [
      {
        "name": "lua-syntax-check",
        "script": "~/.openclaw/workspace/hooks/lua-syntax-check.sh",
        "filePattern": "*.lua",
        "blocking": true
      }
    ],
    "codemap": {
      "enabled": false,
      "reason": "Single-file Lua scripts do not benefit from codemap generation."
    },
    "confidence": {
      "knownSymbols": [
        "engine.name", "init", "enc", "key", "redraw", "cleanup",
        "screen.clear", "screen.move", "screen.level", "screen.text", "screen.update",
        "params:add", "params:set", "clock.run", "clock.sync"
      ],
      "knownImports": ["musicutil", "ui", "util", "tabutil", "fileselect"]
    },
    "contextBudget": {
      "total": 8000,
      "allocation": {
        "packs": 3000,
        "codemap": 0,
        "conversation": 5000
      }
    }
  },

  "postInstantiate": [
    "echo 'Scaffold instantiated. Edit {{PROJECT_NAME}}.lua to begin.'"
  ]
}
```

### 3.2 Field rules

- `syntaxisVersion` — version of the Syntaxis framework this scaffold conforms to.
- `scaffoldId` — stable kebab-case identifier, unique among all scaffolds.
- `version` — semver for the scaffold contents.
- `variables` — list of variables that can be substituted in file templates and the `target` path. Each variable has a `name`, `description`, `default`, and `required` flag. Variables are replaced using `{{VAR_NAME}}` syntax. An optional `pattern` (a JavaScript regular expression) constrains the resolved value.
- `files` — ordered list of file mappings. Each has:
  - `source` — path within the scaffold directory to the template file.
  - `target` — relative path in the target project directory. May contain `{{VAR}}` placeholders.
  - `rename` — if `true`, the source file's `{{VAR}}` placeholders in its content are also substituted (default: `false`; file is copied verbatim).
- `integrations` — declarations that wire the scaffold to other Syntaxis tools. All subsections are optional.
- `postInstantiate` — shell commands to run after file copying. Each command is run in the target directory. May contain `{{VAR}}` placeholders. (Optional; use sparingly.)

### 3.3 Variable substitution

Variables are substituted using `{{VAR_NAME}}` syntax in:
- File `target` paths.
- File contents (when `rename: true` is set on the file mapping).
- `postInstantiate` commands.

Unresolved variables (not provided and no default) cause an error if `required: true`, or fall back to the default value.

### 3.4 Untrusted variable values

Variable values are untrusted input. Instantiation applies three independent
controls.

**Path containment.** A resolved `source` path must stay inside the scaffold
directory; a resolved `target` path must stay inside the instantiation
directory. Either escaping throws `SCAFFOLD_PATH_ESCAPE`.

**Variable patterns.** If a variable declares a `pattern`, a resolved value
that does not match throws `SCAFFOLD_VARIABLE_INVALID`. A `pattern` that is
not a valid regular expression throws `SCAFFOLD_MANIFEST_INVALID`. Use a
pattern for any value that becomes an identifier, filename, or type name — for
example `^[A-Za-z_][A-Za-z0-9_]*$`.

**Shell escaping.** `postInstantiate` commands run through a shell, so
interpolated values are escaped rather than pasted raw. Inside a single-quoted
span, an embedded apostrophe becomes `'\''`; inside a double-quoted span,
backslash, double quote, dollar, and backtick are backslash-escaped; an
unquoted placeholder is wrapped in single quotes. A value that tries to close
the quote and append a second command does not execute that second command.

The pattern and the shell escaping solve different problems. A pattern rejects
a value outright; shell escaping is what keeps a legitimate value containing
an apostrophe — a title, a person's name — usable.

## 4. Integration declarations

### 4.1 Packs (`integrations.packs`)

Declares which Syntaxis packs this scaffold is pre-wired for. Each entry:

| Field | Type | Description |
|-------|------|-------------|
| `packId` | string | The pack's `packId` from its manifest. |
| `packDir` | string | Path to the pack directory. |
| `entries` | string[] | Specific entry ids to inject, or omitted for all entries. |
| `injectMode` | string | `all` = inject all matching entries; `selective` = inject only listed entries. |

**Consumption:** When a scaffold is instantiated, the runtime can load the declared packs and inject their pattern entries into the project's context. This pre-wires the model with the domain knowledge it needs for the project type.

### 4.2 Pre-validation hooks (`integrations.hooks`)

Declares which pre-validation hooks to enable for the project. Each entry:

| Field | Type | Description |
|-------|------|-------------|
| `name` | string | Human-readable hook name. |
| `script` | string | Path to the hook shell script. |
| `filePattern` | string | Glob pattern for which files the hook applies to (e.g., `*.lua`, `*.js`). |
| `blocking` | boolean | If true, hook failure stops the correction loop; if false, it's a warning. |

**Consumption:** After a model writes or edits a file matching the pattern, the hook script is run. If it fails and is blocking, the error output is fed back to the model for correction.

### 4.3 Codemaps (`integrations.codemap`)

Declares whether a codemap should be generated for the project.

| Field | Type | Description |
|-------|------|-------------|
| `enabled` | boolean | Whether to generate a codemap. |
| `reason` | string | Human-readable explanation for why codemap is enabled/disabled. |
| `script` | string | (Optional) Path to the codemap generation script. Defaults to the standard `codemap.sh`. |

**Consumption:** For multi-file projects (Node.js, design engine), the codemap is generated at project start and refreshed on significant file changes. For single-file projects (norns Lua), it is typically disabled.

### 4.4 Confidence scoring (`integrations.confidence`)

Declares known symbols and imports that the confidence scorer should expect to see in the project's code.

| Field | Type | Description |
|-------|------|-------------|
| `knownSymbols` | string[] | API calls, function names, or patterns that are valid in this domain. |
| `knownImports` | string[] | Module names that are valid `require`/`import` targets. |

**Consumption:** The confidence scorer checks model output against these lists. If the model uses a symbol or import not in the known list, confidence drops, potentially triggering escalation to a larger model.

### 4.5 Context budgets (`integrations.contextBudget`)

Declares the default token allocation for the project.

| Field | Type | Description |
|-------|------|-------------|
| `total` | number | Total token budget for context injection. |
| `allocation` | object | Map of budget category to token count. Categories: `packs`, `codemap`, `conversation`. |

**Consumption:** The runtime allocates context window space according to this budget. If a pack injects 3000 tokens and the budget is 3000, the conversation gets the remainder. This prevents injection from consuming the entire context window.

## 5. Scaffold runtime API

The runtime extends `SyntaxisRuntime` with scaffold methods. A separate `SyntaxisScaffolds` class can also be used standalone.

### 5.1 Loading scaffolds

```js
const { SyntaxisScaffolds } = require('./runtime/js/syntaxis-runtime');

const scaffolds = new SyntaxisScaffolds('~/.openclaw/workspace/projects/syntaxis/scaffolds');
scaffolds.load();

scaffolds.list();
// => [{ id, name, description, version, fileCount }]
```

### 5.2 Getting a scaffold manifest

```js
const manifest = scaffolds.get('norns-script');
// => full scaffold.json object
```

### 5.3 Instantiating a scaffold

```js
scaffolds.instantiate('norns-script', '/target/project/dir', {
  PROJECT_NAME: 'my-script',
  ENGINE_NAME: 'SoftCut'
});
// Copies all files, substitutes variables, runs postInstantiate commands.
// Returns { files: [...], commands: [...], hooks: {...} }
// See §3.4 for how untrusted variable values are handled.
```

### 5.4 Getting integration declarations

```js
const integrations = scaffolds.integrations('norns-script');
// => { packs: [...], hooks: [...], codemap: {...}, confidence: {...}, contextBudget: {...} }
```

### 5.5 Error codes

Scaffold-specific error codes (added to `SyntaxisError`):

| Code | Meaning |
|------|---------|
| `SCAFFOLD_NOT_FOUND` | Requested scaffold id does not exist. |
| `SCAFFOLD_MANIFEST_INVALID` | `scaffold.json` fails schema validation. |
| `SCAFFOLD_FILE_MISSING` | A declared source file does not exist in the scaffold directory. |
| `SCAFFOLD_VARIABLE_MISSING` | A required variable was not provided and has no default. |
| `SCAFFOLD_VARIABLE_INVALID` | A resolved variable value failed its declared `pattern`. |
| `SCAFFOLD_PATH_ESCAPE` | A resolved source or target path escapes its own directory. |
| `SCAFFOLD_INSTANTIATE_FAILED` | File copy or post-instantiate command failed. |

## 6. Relationship to packs

Scaffolds and packs are complementary:

- A **pack** contains reusable domain knowledge (patterns, techniques) that a model consumes at runtime.
- A **scaffold** provides the project skeleton that a model starts from.

A scaffold declares which packs it is pre-wired for, but the packs are loaded independently. A scaffold can be used without its declared packs (the model just won't have the domain knowledge injected), and a pack can be used without a scaffold (the model gets the knowledge but starts from a blank file).

The intended workflow is:

1. Instantiate a scaffold to create the project structure.
2. Load the declared packs to inject domain knowledge.
3. Enable the declared hooks to catch errors.
4. Generate a codemap if enabled.
5. Begin coding with the full Syntaxis toolkit active.

## 7. Relationship to other Syntaxis tools

| Tool | Scaffold integration | What it does |
|------|---------------------|--------------|
| **Packs** | `integrations.packs` | Pre-wires which pattern/technique entries to inject for the domain. |
| **Pre-validation hooks** | `integrations.hooks` | Declares which hooks to run on which file types. |
| **Codemaps** | `integrations.codemap` | Decides whether a codemap is useful for this project type. |
| **Confidence scoring** | `integrations.confidence` | Provides the known-symbol baseline for the domain. |
| **Context budgets** | `integrations.contextBudget` | Sets per-domain token allocation to prevent context exhaustion. |

## 8. Open-source path

Scaffolds are designed to be publishable alongside packs:

- The scaffold spec is part of the Syntaxis framework documentation.
- Reference scaffolds are MIT-licensed and have no proprietary dependencies.
- A scaffold registry (future) will allow community scaffolds to be discovered and installed, similar to the pack registry.
- Scaffold instantiation is deterministic and token-free — no AI is consumed in creating the project structure.

## 9. Future directions

- **Scaffold inheritance:** A scaffold can declare a `parent` scaffold id, inheriting its file structure and extending it. Useful for domain variants (e.g., `norns-engine-script` extends `norns-script`).
- **Interactive instantiation:** A CLI prompt that asks for variable values interactively.
- **Scaffold validation hooks:** Post-instantiate hooks that verify the scaffold was applied correctly (e.g., check that the Lua file parses).
- **Multi-file scaffolds:** Scaffolds with many files (e.g., a full web app with frontend, backend, config) — the current format supports this but the reference scaffolds are intentionally simple.