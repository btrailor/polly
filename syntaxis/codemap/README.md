# Codemap Generator

A tool that produces a compact, injectable summary of a codebase, designed so local/small language models can be primed with codebase awareness before writing code.

## Diff Mode

The `codemap` toolset now supports a **diff mode** to report changes between a cached codemap and the current codebase. This is designed to save tokens during context injection by providing a compact delta instead of the full codemap.

### Usage

#### Via `codemap-inject.sh`
The most common way to use diff mode is through the injection script:
```bash
./codemap-inject.sh <project-name> --diff
```
This will resolve the cached codemap and codebase root via the registry and output the delta.

#### Via `codemap-diff.sh`
You can call the diff engine directly:
```bash
./codemap-diff.sh <cached-codemap-path> <codebase-root-path> [OPTIONS]
```
**Options:**
- `--sections LIST`: Comma-separated list of sections to diff (e.g., `sigs,deps,types`).
- `--quiet`: Suppress "No changes" output (returns exit code only).

### What is Reported
The diff engine identifies:
- **File Changes**: Added, removed, or modified files (using Git if available).
- **Function Signatures**: New or removed signatures (respects the original codemap's cap).
- **Type Definitions**: New or removed type signatures.
- **Dependency Graph**: Changes in module-level dependency edges.
- **Build Targets**: Changes in Makefile goals.

### Performance Optimizations
- **Section Hashing**: The `codemap.sh` footer now includes SHA-256 hashes of each section. `codemap-diff.sh` uses these to skip scanning unchanged sections.
- **File List Hashing**: A global file list hash in the footer allows for instant detection of codebase-wide file stability.

## The Problem

Small local models (7B–13B parameters) frequently:
...

Small local models (7B–13B parameters) frequently:
- Invent functions that don't exist in the codebase
- Miss existing utility functions and reimplement them
- Duplicate logic that's already present elsewhere
- Get lost in unfamiliar repos, lacking any map of what's where

## The Solution

A codemap generator that scans a codebase and produces a structured markdown summary containing:

1. **Overview** — file counts by extension
2. **Module Map** — directory structure with source file counts, plus file listings for small directories
3. **Export Surfaces** — function signatures extracted from C/C++ headers, Lua, Python, JS/TS, Rust, and Go
4. **Dependency Graph** — module-level `#include` relationships, resolved with path-aware semantics (same-directory → -I paths → fallback)
5. **Unresolved Includes** — local includes that couldn't be resolved, listed separately
6. **Type Index** — typedefs from header files
7. **Build Targets** — Makefile goals
8. **Call Graph** — function call adjacency list (caller → callee), extracted via clang AST parser

The output is designed to be injected into a model's context window before coding tasks, so the model knows what functions exist, what types are available, which modules depend on which, and **which functions call which others** — without reading every file.

## Multi-Language Signature Extraction

Section 3 (Export Surfaces) extracts function signatures from multiple languages:

| Language | Patterns Matched | Example |
|----------|-----------------|--------|
| C/C++ | Function declarations in `.h`/`.hpp` headers | `[include/foo.h] int bar_create(const char *name)` |
| Lua | `function`, `local function`, `Module.method`, `Module:method` | `[src/app.lua] App.start(name, port)` |
| Python | `def`, `async def`, `class Name(Base)` | `[src/engine.py] def run(self, iterations: int)` |
| JS/TS | `function`, `class`, indented class methods | `[src/index.ts] function render(data: unknown)` |
| Rust | `fn`, `pub fn`, `impl Type`, `trait Name` | `[lib/types.rs] pub fn new(size: usize)` |
| Go | `func`, `func (recv) Method`, `type Name struct` | `[lib/server.go] func (h *Handler) Serve(port int)` |

Each language section is labeled with `--- LanguageName ---` headers. All signatures use the same compact `[file] signature` format for easy scanning.

### Extraction Approach

All extraction is regex-based (AWK patterns), not AST-based. This means:

- **Fast** — no parser or compiler needed
- **Portable** — works on any system with `awk` and `grep`
- **Imprecise** — may miss edge cases (multi-line signatures, macro-generated functions, etc.)
- **Compact** — only captures the first line of each signature, up to the closing paren

For more accurate call graph extraction in C, use the clang AST-based `callgraph.py` (section 7).

## Usage

```bash
./codemap.sh <codebase-root> [OPTIONS]

Options:
  --sections LIST  Comma-separated list of sections to include
                   (e.g., --sections overview,deps,sigs)
                   Valid: overview, modules, sigs, deps, types, targets, callgraph
                   Default: all sections enabled
  --max-sigs N    Maximum function signatures to extract (default: 400)
  --max-deps N    Maximum dependency edges (default: 200)
  --max-types N   Maximum type definitions (default: 150)
  --no-deps       Skip dependency graph (overrides --sections)
  --no-types      Skip type index (overrides --sections)
  --no-callgraph  Skip call graph section (overrides --sections)
  --max-callgraph N  Maximum call graph edges (default: 200)
  --out FILE      Write to file instead of stdout
```

### Section-based output (`--sections`)

Use `--sections` to request only specific sections, giving fine-grained control
over token budget. A session that only needs function signatures can skip the
module map, dependency graph, and type index:

```bash
# Just overview + signatures (~2K tokens)
./codemap.sh /path/to/project --sections overview,sigs

# Dependencies + targets for understanding build structure
./codemap.sh /path/to/project --sections deps,targets
```

The `--no-*` flags (e.g., `--no-deps`) override `--sections` — they always
disable their section even if listed in `--sections`. This allows combining
a broad `--sections` filter with individual exclusions.

## Call Graph

The call graph section (7) uses `callgraph.py`, a standalone Python script that:

1. Runs **universal-ctags** to find all function definitions (name, file, line ranges)
2. Runs **clang** in AST-dump mode (`-Xclang -ast-dump=json`) on each `.c` file
3. Parses the JSON AST to find `CallExpr` nodes within each function body
4. Resolves callees via `DeclRefExpr.referencedDecl.name`
5. Prioritizes **internal edges** (both caller and callee defined in the codebase)
6. Fills remaining slots with external calls (library functions)
7. Outputs a compact adjacency list, capped at `--max-callgraph` edges

Unlike regex-based extraction, the clang AST parser correctly handles:
- Function pointers vs direct calls
- Macro invocations vs actual function calls
- Calls inside comments/strings (ignored)
- Overloaded functions (resolved to actual declarations)

### Requirements

- `python3` (system Python)
- `clang` (Xcode Command Line Tools)
- `universal-ctags` (Homebrew: `brew install universal-ctags`)

### Standalone usage

```bash
python3 callgraph.py /path/to/codebase --max-edges 200 --out callgraph.md
```

## Example

```bash
# Generate a full codemap of the aleph codebase
./codemap.sh /path/to/aleph --out aleph-codemap.md

# Generate a compact codemap (signatures only, no deps or types)
./codemap.sh /path/to/project --no-deps --no-types --max-sigs 200 --out compact-codemap.md

# Generate just the call graph
python3 callgraph.py /path/to/aleph --max-edges 200 --out aleph-callgraph.md
```

## Output Size

For the aleph codebase (~1244 source files, ~640 headers):
- Full codemap: ~50KB, ~1030 lines (~12.5K tokens)
- Compact (--no-deps --no-types): ~25KB, ~550 lines (~6K tokens)

## Design Decisions

- **Module-level dependency graph** rather than per-file: keeps the graph compact and shows the important structural relationships
- **File listings for small directories only**: large directories get a count summary, small ones list their files inline
- **C/C++ header-based export surfaces**: only `.h` files are scanned for function signatures, since those define the public API
- **Multi-language signature extraction**: Lua, Python, JS/TS, Rust, and Go files are scanned with language-specific regex patterns
- **Global signature cap**: `--max-sigs` applies across all languages combined, not per-language
- **Skip vendor/ASF/build directories**: third-party and generated code is excluded
- **Token estimate in footer**: helps with context budget planning

## Limitations

- C/C++ function signature extraction from headers is regex-based; the call graph uses a proper clang AST parser
- Multi-language signature extraction is single-line regex — multi-line function signatures may be truncated
- Python class methods are shown with leading whitespace to indicate nesting (not full indentation)
- JS/TS arrow function assignments (`const x = (y) => ...`) are not extracted (only `function` declarations and class methods)
- Go interface method signatures inside `interface {` blocks are not extracted (only `type Name interface` declarations)
- Dependency resolution is path-aware: same-directory preference, -I paths from Makefiles, and all header directories as fallback. Ambiguous matches are flagged. Unresolved includes are listed in a separate section (4a)
- Call graph extraction requires `python3`, `clang`, and `universal-ctags`; files that fail to parse due to missing platform headers are silently skipped
- No cross-reference between function definitions and declarations

## Future Work

- Multi-language call graph extraction (tree-sitter for non-C languages)
- ~~Section-based output (generate only the sections you need)~~ ✅ Done — `--sections` flag
- Diff mode (show what changed since last codemap)
- ~~Integration with OpenClaw context injection pipeline~~ ✅ Done (see below)
- Better Makefile variable resolution for -I path extraction (currently uses heuristic: all header directories as potential -I paths)
- Arrow function extraction for JS/TS
- Go interface method extraction

## OpenClaw Injection Pipeline Integration

The codemap is wired into OpenClaw's context injection pipeline so that a model working on a registered codebase automatically receives the codemap as context.

### Architecture

```
┌─────────────────────────────────────────────────────────────┐
│  Session starts / user mentions codebase work                │
└──────────────┬──────────────────────────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────────────────────────┐
│  codemap-inject.sh <name>                                    │
│  1. Look up codebase in registry.json                        │
│  2. Check cache validity (git-head or mtime)                  │
│  3. If stale: run codemap.sh → cache to ~/.openclaw/codemaps/ │
│  4. Output cached codemap                                     │
└──────────────┬──────────────────────────────────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────────────────────────┐
│  Model reads codemap into context                            │
│  (via skill trigger or AGENTS.md Codemap Protocol)           │
└─────────────────────────────────────────────────────────────┘
```

### Components

| Component | Path | Purpose |
|-----------|------|---------|
| Registry | `~/.openclaw/codemaps/registry.json` | Maps codebase names → root paths, cache config |
| Cache | `~/.openclaw/codemaps/<name>.md` | Cached codemap output |
| Generator | `codemap.sh` | Scans codebase, produces structured markdown |
| Injector | `codemap-inject.sh` | Cache management + invalidation + output |
| Registrar | `codemap-register.sh` | Add/update codebase entries in registry |
| Skill | `codemap-injection` (Skill Workshop) | Triggers codemap loading on codebase work |
| Protocol | AGENTS.md § Codemap Protocol | Documents the procedure for all agents |

### Cache Invalidation

- **`git-head`** (default): Regenerate when `git rev-parse HEAD` changes. Fast, accurate for tracked repos.
- **`mtime`**: Regenerate when any source file is newer than the cached codemap. For repos without git.

### Token Budget

| Mode | Tokens | Contents |
|------|--------|----------|
| compact (default) | ~6K | Overview, module map, export surfaces, build targets |
| full | ~12.5K | All sections including deps, types, call graph |
| signatures-only | ~3K | Just export surfaces (useful for quick lookups) |
| custom (`--sections`) | varies | Only requested sections — e.g., `--sections overview,sigs` |

### Per-codebase sections config

The `sections` field in `registry.json` lets you persist a section filter
per codebase, so you don't need to pass `--sections` on every call:

```json
{
  "codebases": {
    "aleph": {
      "root": "/path/to/aleph",
      "sections": "overview,sigs,targets"
    }
  }
}
```

CLI `--sections` overrides the registry setting. When sections are specified
(either CLI or registry), a suffixed cache file is used (e.g.,
`aleph__overview-sigs-targets.md`) so partial codemaps don't shadow the
full cache.

### Registering a New Codebase

```bash
bash codemap-register.sh norns ~/norns --mode compact
codemap-inject.sh norns  # generate initial cache
```

### How It Gets Injected

OpenClaw injects workspace files (AGENTS.md, SOUL.md, TOOLS.md, etc.) into the system prompt as "Project Context". The codemap is NOT injected via this mechanism (only specific filenames are supported). Instead:

1. **AGENTS.md § Codemap Protocol** instructs the model to load the codemap when working on a codebase.
2. **The `codemap-injection` skill** (registered via Skill Workshop) provides the procedure for the model to follow.
3. The model reads the cached codemap file (`~/.openclaw/codemaps/<name>.md`) into its context window.

This approach is portable, doesn't require OpenClaw config changes, and works across all agents.