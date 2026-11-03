#!/usr/bin/env bash
# codemap.sh — Generate a compact, injectable codemap of a codebase
#
# Usage: codemap.sh <codebase-root> [OPTIONS]
#
# Options:
#   --sections LIST  Comma-separated list of sections to include
#                    (e.g., --sections overview,deps,sigs)
#                    Valid sections: overview, modules, sigs, deps,
#                    types, targets, callgraph
#                    Default: all sections enabled
#   --max-sigs N    Maximum function signatures to extract (default: 400)
#   --max-deps N    Maximum dependency edges (default: 200)
#   --max-types N   Maximum type definitions (default: 150)
#   --no-deps       Skip dependency graph (overrides --sections)
#   --no-types      Skip type index (overrides --sections)
#   --no-callgraph  Skip call graph (overrides --sections)
#   --max-callgraph N  Maximum call graph edges (default: 200)
#   --out FILE      Write to file instead of stdout
#
# Produces a markdown-structured codemap with:
#   1. Overview (file counts by extension)
#   2. Module map (directory structure with counts)
#   3. Export surfaces (function signatures — C/C++ headers, Lua, Python, JS/TS, Rust, Go)
#   4. Dependency graph (module-level #include relationships, path-aware)
#   4a. Unresolved includes (local includes that couldn't be resolved)
#   5. Type index (typedefs from headers)
#   6. Build targets (Makefile goals)
#   7. Call graph (function call adjacency list, via clang AST)
#
# Supports multi-language signature extraction:
#   C/C++  — function declarations in headers (regex-based)
#   Lua    — function, local function, method definitions
#   Python — def, async def, class methods
#   JS/TS  — function declarations, class methods, named arrow consts
#   Rust   — fn, impl methods, trait methods
#   Go     — func, methods on types
#
# Designed so a local model can be primed with this map before writing code,
# so it knows what functions exist, what types are available, and which
# modules depend on which — without reading every file.

set -uo pipefail

# ─── Defaults ────────────────────────────────────────────────────────────────
ROOT=""
MAX_SIGS=400
MAX_DEPS=200
MAX_TYPES=150
MAX_CG=200
SHOW_DEPS=true
SHOW_TYPES=true
SHOW_CALLGRAPH=true
OUT_FILE=""
SECTIONS_FILTER=""

# All valid section names
VALID_SECTIONS="overview modules sigs deps types targets callgraph"

# ─── Section gating helper ──────────────────────────────────────────────────
# Returns 0 (true) if a section should be output, 1 (false) otherwise.
# Logic: if --sections was specified, the section must be in the filter list.
# Then --no-* flags can still disable individual sections (override).
section_enabled() {
  local section="$1"
  # If a sections filter is set, section must be in it
  if [[ -n "$SECTIONS_FILTER" ]]; then
    if ! echo ",$SECTIONS_FILTER," | grep -q ",$section,"; then
      return 1
    fi
  fi
  # --no-* flags override (subtract from the set)
  case "$section" in
    deps)      $SHOW_DEPS && return 0 || return 1 ;;
    types)     $SHOW_TYPES && return 0 || return 1 ;;
    callgraph) $SHOW_CALLGRAPH && return 0 || return 1 ;;
  esac
  return 0
}

# ─── Arg parsing ─────────────────────────────────────────────────────────────
while [[ $# -gt 0 ]]; do
  case "$1" in
    --sections)  SECTIONS_FILTER="$2"; shift 2 ;;
    --max-sigs)  MAX_SIGS="$2"; shift 2 ;;
    --max-deps)  MAX_DEPS="$2"; shift 2 ;;
    --max-types) MAX_TYPES="$2"; shift 2 ;;
    --no-deps)   SHOW_DEPS=false; shift ;;
    --no-types)  SHOW_TYPES=false; shift ;;
    --no-callgraph) SHOW_CALLGRAPH=false; shift ;;
    --max-callgraph) MAX_CG="$2"; shift 2 ;;
    --out)       OUT_FILE="$2"; shift 2 ;;
    -h|--help)
      sed -n '2,/^$/p' "$0" | sed 's/^# \?//'
      exit 0 ;;
    *)
      if [[ -z "$ROOT" ]]; then ROOT="$1"; else
        echo "Unknown arg: $1" >&2; exit 1
      fi
      shift ;;
  esac
done

# Validate --sections values
if [[ -n "$SECTIONS_FILTER" ]]; then
  IFS=',' read -ra _sec_parts <<< "$SECTIONS_FILTER"
  for _sec in "${_sec_parts[@]}"; do
    _sec_trimmed=$(echo "$_sec" | xargs)
    if ! echo " $VALID_SECTIONS " | grep -q " $_sec_trimmed "; then
      echo "Error: invalid section '$_sec_trimmed'. Valid: $VALID_SECTIONS" >&2
      exit 1
    fi
  done
fi

if [[ -z "$ROOT" || ! -d "$ROOT" ]]; then
  echo "Error: provide a valid codebase root directory" >&2
  exit 1
fi

ROOT="$(cd "$ROOT" && pwd)"

# ─── Find helpers ────────────────────────────────────────────────────────────
SKIP_RE='/\.git/|/node_modules/|/vendor/|/third-party/|/asf/|/obj/|/build/|/dist/|/JuceLibraryCode/|/Builds/'

find_src() {
  find "$ROOT" -type f \
    \( -name '*.c' -o -name '*.h' -o -name '*.cpp' -o -name '*.hpp' \
       -o -name '*.cc' -o -name '*.cxx' -o -name '*.S' -o -name '*.s' \
       -o -name '*.lua' -o -name '*.py' -o -name '*.js' -o -name '*.ts' \
       -o -name '*.rs' -o -name '*.go' -o -name '*.sh' \) \
    2>/dev/null | \
    grep -vE "$SKIP_RE" | \
    sed "s|$ROOT/||" | sort
}

find_headers() {
  find "$ROOT" -type f \( -name '*.h' -o -name '*.hpp' \) \
    2>/dev/null | \
    grep -vE "$SKIP_RE" | \
    sed "s|$ROOT/||" | sort
}

find_impl() {
  find "$ROOT" -type f \( -name '*.c' -o -name '*.cpp' -o -name '*.cc' -o -name '*.cxx' \) \
    2>/dev/null | \
    grep -vE "$SKIP_RE" | \
    sed "s|$ROOT/||" | sort
}

find_lua() {
  find "$ROOT" -type f -name '*.lua' \
    2>/dev/null | \
    grep -vE "$SKIP_RE" | \
    sed "s|$ROOT/||" | sort
}

find_python() {
  find "$ROOT" -type f -name '*.py' \
    2>/dev/null | \
    grep -vE "$SKIP_RE" | \
    sed "s|$ROOT/||" | sort
}

find_js_ts() {
  find "$ROOT" -type f \( -name '*.js' -o -name '*.ts' \) \
    2>/dev/null | \
    grep -vE "$SKIP_RE" | \
    sed "s|$ROOT/||" | sort
}

find_rust() {
  find "$ROOT" -type f -name '*.rs' \
    2>/dev/null | \
    grep -vE "$SKIP_RE" | \
    sed "s|$ROOT/||" | sort
}

find_go() {
  find "$ROOT" -type f -name '*.go' \
    2>/dev/null | \
    grep -vE "$SKIP_RE" | \
    sed "s|$ROOT/||" | sort
}

find_makefiles() {
  find "$ROOT" -maxdepth 3 -type f \( -name 'Makefile' -o -name '*.mk' -o -name 'config.mk' \) \
    2>/dev/null | \
    grep -vE '/\.git/' | \
    sed "s|$ROOT/||" | sort
}

# ─── Multi-language signature extraction ──────────────────────────────────────

# Extract Lua function signatures.
# Matches: function name(args), local function name(args),
#          Module.name(args), Module:method(args), obj:method(args)
extract_lua_sigs() {
  local file_list="$1"
  echo "$file_list" | while IFS= read -r rel; do
    local f="$ROOT/$rel"
    awk -v file="$rel" '
    {
      line = $0
      # Strip comments
      sub(/--.*$/, "", line)
      # Match: local function name(args)  OR  function name(args)
      if (match(line, /^(local[[:space:]]+)?function[[:space:]]+/)) {
        # Extract everything after "function "
        sig = substr(line, RLENGTH + 1)
        # Remove trailing content after the closing paren
        if (match(sig, /\)/)) {
          sig = substr(sig, 1, RSTART)
        }
        gsub(/[[:space:]]+/, " ", sig)
        if (length(sig) > 0 && length(sig) <= 200) {
          printf "[%s] %s\n", file, sig
        }
      }
    }' "$f"
  done
}

# Extract Python function/class signatures.
# Matches: def name(args):, async def name(args):, class Name(Base):
extract_python_sigs() {
  local file_list="$1"
  echo "$file_list" | while IFS= read -r rel; do
    local f="$ROOT/$rel"
    awk -v file="$rel" '
    {
      line = $0
      # Strip inline comments
      sub(/#.*/, "", line)
      # Match: async def name(...) or def name(...)
      if (match(line, /^[[:space:]]*(async[[:space:]]+)?def[[:space:]]+/)) {
        prefix = substr(line, 1, RLENGTH)
        sig = substr(line, RLENGTH + 1)
        # Capture up to the closing paren
        if (match(sig, /\)/)) {
          sig = substr(sig, 1, RSTART)
        }
        # Reconstruct with def/async def prefix
        full = prefix sig
        gsub(/[[:space:]]+/, " ", full)
        if (length(full) > 0 && length(full) <= 200) {
          printf "[%s] %s\n", file, full
        }
      }
      # Match: class Name(Base):  or  class Name:
      if (match(line, /^[[:space:]]*class[[:space:]]+/)) {
        sig = substr(line, RLENGTH + 1)
        # Strip trailing : and content after
        sub(/:.*/, "", sig)
        gsub(/[[:space:]]+/, " ", sig)
        if (length(sig) > 0 && length(sig) <= 200) {
          printf "[%s] class %s\n", file, sig
        }
      }
    }' "$f"
  done
}

# Extract JS/TS function signatures.
# Matches: function name(args), class methods, named arrow consts
extract_js_ts_sigs() {
  local file_list="$1"
  echo "$file_list" | while IFS= read -r rel; do
    local f="$ROOT/$rel"
    awk -v file="$rel" '
    {
      line = $0
      # Strip line comments
      sub(/\/\/.*$/, "", line)
      # Match: function name(args)  (including export function, async function)
      if (match(line, /(export[[:space:]]+)?(async[[:space:]]+)?function[[:space:]]+/)) {
        sig = substr(line, RLENGTH + 1)
        if (match(sig, /\)/)) {
          sig = substr(sig, 1, RSTART)
        }
        gsub(/[[:space:]]+/, " ", sig)
        if (length(sig) > 0 && length(sig) <= 200) {
          printf "[%s] function %s\n", file, sig
        }
      }
      # Match: class Name {  (class declaration)
      if (match(line, /(export[[:space:]]+)?class[[:space:]]+/)) {
        sig = substr(line, RLENGTH + 1)
        sub(/[[:space:]]*\{.*/, "", sig)
        sub(/[[:space:]]+extends.*/, "", sig)
        gsub(/[[:space:]]+/, " ", sig)
        if (length(sig) > 0 && length(sig) <= 200) {
          printf "[%s] class %s\n", file, sig
        }
      }
      # Match: method definitions inside classes (indented, no function keyword)
      # e.g.  methodName(args) {  or  async methodName(args) {
      # or  static methodName(args) {  or  get propName() {
      if (match(line, /^[[:space:]]+(static[[:space:]]+)?(async[[:space:]]+)?(get[[:space:]]+|set[[:space:]]+)?[a-zA-Z_$][a-zA-Z0-9_$]*[[:space:]]*\(/)) {
        # Skip if it starts with if/for/while/switch/catch
        stripped = substr(line, RSTART)
        gsub(/^[[:space:]]+/, "", stripped)
        if (stripped ~ /^(if|for|while|switch|catch|return|throw)\b/) next
        sig = substr(line, RSTART)
        if (match(sig, /\)/)) {
          sig = substr(sig, 1, RSTART)
        }
        gsub(/[[:space:]]+/, " ", sig)
        if (length(sig) > 0 && length(sig) <= 200) {
          printf "[%s]   %s\n", file, sig
        }
      }
    }' "$f"
  done
}

# Extract Rust function signatures.
# Matches: fn name(args), pub fn, impl methods, trait methods
extract_rust_sigs() {
  local file_list="$1"
  echo "$file_list" | while IFS= read -r rel; do
    local f="$ROOT/$rel"
    awk -v file="$rel" '
    {
      line = $0
      sub(/\/\/.*$/, "", line)
      # Match: (pub )?(async )?fn name(args  — at any indentation level
      # (matches top-level fn and methods inside impl blocks)
      if (match(line, /^[[:space:]]*(pub[[:space:]]+)?(async[[:space:]]+)?fn[[:space:]]+/)) {
        prefix = substr(line, 1, RLENGTH)
        sig = substr(line, RLENGTH + 1)
        # Capture up to the closing paren of args
        if (match(sig, /\)/)) {
          sig = substr(sig, 1, RSTART)
        }
        full = prefix sig
        gsub(/[[:space:]]+/, " ", full)
        if (length(sig) > 0 && length(full) <= 200) {
          printf "[%s] %s\n", file, full
        }
      }
      # Match: impl Type {  or  impl Trait for Type {
      if (match(line, /^impl[[:space:]]+/)) {
        sig = substr(line, RLENGTH + 1)
        sub(/[[:space:]]*\{.*/, "", sig)
        gsub(/[[:space:]]+/, " ", sig)
        if (length(sig) > 0 && length(sig) <= 200) {
          printf "[%s] impl %s\n", file, sig
        }
      }
      # Match: trait Name {
      if (match(line, /^(pub[[:space:]]+)?trait[[:space:]]+/)) {
        sig = substr(line, RLENGTH + 1)
        sub(/[[:space:]]*\{.*/, "", sig)
        sub(/:.*/, "", sig)
        gsub(/[[:space:]]+/, " ", sig)
        if (length(sig) > 0 && length(sig) <= 200) {
          printf "[%s] trait %s\n", file, sig
        }
      }
    }' "$f"
  done
}

# Extract Go function signatures.
# Matches: func Name(args), func (recv) Method(args), interface definitions
extract_go_sigs() {
  local file_list="$1"
  echo "$file_list" | while IFS= read -r rel; do
    local f="$ROOT/$rel"
    awk -v file="$rel" '
    {
      line = $0
      sub(/\/\/.*$/, "", line)
      # Match: func Name(args  or  func (recv) Method(args
      if (match(line, /^func[[:space:]]+/)) {
        rest = substr(line, RLENGTH + 1)
        # Check for method receiver: func (recv) Name(args
        if (match(rest, /^\([^)]*\)[[:space:]]*/)) {
          receiver = substr(rest, 1, RLENGTH)
          after_recv = substr(rest, RLENGTH + 1)
          # Extract method name and args from after_recv
          if (match(after_recv, /\)/)) {
            method_sig = substr(after_recv, 1, RSTART)
          }
          full = receiver method_sig
          gsub(/[[:space:]]+/, " ", full)
          if (length(method_sig) > 0 && length(full) <= 200) {
            printf "[%s] func %s\n", file, full
          }
        } else {
          # Plain function: func Name(args
          if (match(rest, /\)/)) {
            sig = substr(rest, 1, RSTART)
          }
          gsub(/[[:space:]]+/, " ", sig)
          if (length(sig) > 0 && length(sig) <= 200) {
            printf "[%s] func %s\n", file, sig
          }
        }
      }
      # Match: type Name interface {  or  type Name struct {
      if (match(line, /^type[[:space:]]+[A-Z][a-zA-Z0-9_]*[[:space:]]+(interface|struct)/)) {
        sig = substr(line, RSTART)
        sub(/[[:space:]]*\{.*/, "", sig)
        gsub(/[[:space:]]+/, " ", sig)
        if (length(sig) > 0 && length(sig) <= 200) {
          printf "[%s] %s\n", file, sig
        }
      }
    }' "$f"
  done
}

# Extract the module (first path component) from a relative path
module_of() {
  echo "$1" | awk -F/ '{print $1}'
}

# Extract sub-module (first two path components)
submodule_of() {
  echo "$1" | awk -F/ '{if (NF>2) print $1 "/" $2; else print $1}'
}

# ─── Include path extraction ──────────────────────────────────────────────────
# Collect potential -I include paths from the codebase.
# Strategy: extract -I flags from Makefiles, plus collect all directories
# that contain header files as fallback include paths.
# Returns newline-separated absolute paths.
extract_include_paths() {
  local mk_list="$1"
  # Collect all header directories in the codebase as potential -I paths
  # This is a heuristic: any directory containing .h files could be an include path
  local all_hdr_dirs
  all_hdr_dirs=$(find "$ROOT" -type f \( -name '*.h' -o -name '*.hpp' \) 2>/dev/null | \
    grep -vE "$SKIP_RE" | \
    sed "s|$ROOT/||" | \
    awk -F/ '{for(i=1;i<NF;i++) printf "%s/", $i; print ""}' | \
    sort -u | \
    while IFS= read -r d; do
      echo "$ROOT/$d"
    done)

  # Also try to extract -I paths from Makefiles directly
  # Focus on -I flags which are the most reliable to extract
  local mk_iflags
  mk_iflags=$(echo "$mk_list" | while IFS= read -r mk_rel; do
    local mk="$ROOT/$mk_rel"
    local mk_dir
    mk_dir=$(cd "$(dirname "$mk")" && pwd)
    # Extract -I flags from joined lines
    perl -0777 -pe 's/\\\n/ /g' "$mk" 2>/dev/null | \
      grep -oE '\-I[^[:space:]]+' | \
      sed -E 's/^-I//' | \
      while IFS= read -r ip; do
        [[ -z "$ip" ]] && continue
        # Strip make variables
        ip=$(echo "$ip" | sed -E 's/\$\([^)]*\)//g')
        [[ -z "$ip" ]] && continue
        local abs_path
        if [[ "$ip" = /* ]]; then
          abs_path="$ip"
        else
          abs_path="$mk_dir/$ip"
        fi
        if [[ -d "$abs_path" ]]; then
          (cd "$abs_path" 2>/dev/null && pwd) 2>/dev/null
        fi
      done
  done | sort -u)

  # Output: -I flags from Makefiles first, then all header directories as fallback
  echo "$mk_iflags"
  echo "$all_hdr_dirs"
}

# ─── Path-aware include resolution ───────────────────────────────────────────
# Resolve a #include "path" directive to a file in the codebase.
# Search order (matching C compiler semantics):
#   1. Same directory as the including file
#   2. Each -I include path (from Makefiles / header directories)
#   3. Fallback: filename suffix match (with ambiguity warning)
# Output: "<resolved_path>\t<method>" where method is one of:
#   same_dir, include_path, fallback_unique, fallback_ambiguous
# Returns non-zero exit if unresolved (no output).
resolve_include() {
  local inc="$1"
  local includer_rel="$2"
  local include_paths="$3"
  local hdr_list="$4"

  local includer_dir
  includer_dir=$(dirname "$includer_rel")

  # 1. Try same directory as the including file (file existence check — fast)
  local candidate="$includer_dir/$inc"
  if [[ -f "$ROOT/$candidate" ]]; then
    printf '%s\t%s\n' "$candidate" "same_dir"
    return 0
  fi

  # 2. Try each -I include path
  if [[ -n "$include_paths" ]]; then
    while IFS= read -r ipath; do
      [[ -z "$ipath" ]] && continue
      local rel_ipath
      rel_ipath=${ipath#"$ROOT/"}
      local candidate="$rel_ipath/$inc"
      if [[ -f "$ROOT/$candidate" ]]; then
        printf '%s\t%s\n' "$candidate" "include_path"
        return 0
      fi
    done <<< "$include_paths"
  fi

  # 3. Fallback: filename suffix match (use grep on header list)
  local matches
  matches=$(echo "$hdr_list" | grep -E "/${inc//\//\\/}$|^${inc//\//\\/}$" || true)
  local match_count
  match_count=$(echo "$matches" | grep -c '.' || true)
  if [[ "$match_count" -eq 1 ]]; then
    printf '%s\t%s\n' "$(echo "$matches")" "fallback_unique"
    return 0
  elif [[ "$match_count" -gt 1 ]]; then
    printf '%s\t%s\n' "$(echo "$matches" | head -1)" "fallback_ambiguous"
    return 0
  fi

  return 1
}

# ─── Output target ───────────────────────────────────────────────────────────
if [[ -n "$OUT_FILE" ]]; then
  exec > "$OUT_FILE"
fi

# ─── Header (always printed) ────────────────────────────────────────────────
echo "# Codemap: $(basename "$ROOT")"
echo
echo "Generated: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo "Root: \`$ROOT\`"
echo

# ─── Shared data collection ──────────────────────────────────────────────────
# Collected once so multiple sections can use them without re-scanning.
src_list=$(find_src)
hdr_list=$(find_headers)

# ─── 1. Overview ─────────────────────────────────────────────────────────────
if section_enabled overview; then
echo "## 1. Overview"
echo

total=$(echo "$src_list" | grep -c '.' || true)
echo "**Total source files:** $total"
echo
echo "**By extension:**"
echo
echo '```'
echo "$src_list" | awk -F. '{print tolower($NF)}' | sort | uniq -c | sort -rn
echo '```'
echo
fi

# ─── 2. Module Map ────────────────────────────────────────────────────────────
if section_enabled modules; then
echo "## 2. Module Map"
echo
echo "Source file counts by directory (top 2 levels):"
echo
echo '```'
echo "$src_list" | awk -F/ '{
  if (NF <= 2) {
    dir = $1
  } else {
    dir = $1 "/" $2
  }
  count[dir]++
}
END {
  for (d in count) printf "%-40s %d files\n", d "/", count[d]
}' | sort
echo '```'
echo

# List files in smaller directories (≤ 15 files) so the model knows what exists
echo "Files in small directories (≤ 15 source files):"
echo
echo '```'
echo "$src_list" | awk -F/ '
{
  if (NF <= 2) {
    dir = $1
  } else {
    dir = $1 "/" $2
  }
  files[dir] = files[dir] (files[dir] ? ", " : "") $NF
  fcount[dir]++
}
END {
  for (d in fcount) {
    if (fcount[d] <= 15) {
      printf "%s/ (%d): %s\n", d, fcount[d], files[d]
    } else {
      printf "%s/ (%d files)\n", d, fcount[d]
    }
  }
}' | sort
echo '```'
echo
fi

# ─── 3. Export Surfaces ──────────────────────────────────────────────────────
if section_enabled sigs; then
echo "## 3. Export Surfaces (function signatures)"
echo

# Collect signatures from all languages, then apply global cap
SIGS_FILE=$(mktemp)
trap 'rm -f "$SIGS_FILE"' EXIT

# --- C/C++ headers (regex-based) ---
if [[ -n "$hdr_list" ]]; then
  echo "$hdr_list" | while IFS= read -r rel; do
    hdr="$ROOT/$rel"
    awk -v file="$rel" '
    BEGIN { brace_depth = 0 }
    {
      line = $0
      gsub(/\/\*.*\*\//, "", line)
      gsub(/\/\/.*/, "", line)
      for (i = 1; i <= length(line); i++) {
        c = substr(line, i, 1)
        if (c == "{") brace_depth++
        if (c == "}") brace_depth--
      }
      if (brace_depth == 0 && line ~ /^[a-zA-Z_]/) {
        if (line ~ /;[[:space:]]*$/ && line ~ /\(/ && line ~ /\)/) {
          if (line ~ /^(typedef|struct|enum|union|extern|static|define|ifdef|ifndef|if|else|endif)/) next
          gsub(/[[:space:]]+/, " ", line)
          gsub(/;[[:space:]]*$/, "", line)
          if (length(line) > 200) next
          if (match(line, /[a-zA-Z_][a-zA-Z0-9_]*[[:space:]]*\(/)) {
            printf "[%s] %s\n", file, line
          }
        }
      }
    }' "$hdr"
  done >> "$SIGS_FILE"
fi

# --- Lua ---
lua_list=$(find_lua)
if [[ -n "$lua_list" ]]; then
  echo "--- Lua ---" >> "$SIGS_FILE"
  extract_lua_sigs "$lua_list" >> "$SIGS_FILE"
fi

# --- Python ---
py_list=$(find_python)
if [[ -n "$py_list" ]]; then
  echo "--- Python ---" >> "$SIGS_FILE"
  extract_python_sigs "$py_list" >> "$SIGS_FILE"
fi

# --- JS/TS ---
js_ts_list=$(find_js_ts)
if [[ -n "$js_ts_list" ]]; then
  echo "--- JS/TS ---" >> "$SIGS_FILE"
  extract_js_ts_sigs "$js_ts_list" >> "$SIGS_FILE"
fi

# --- Rust ---
rust_list=$(find_rust)
if [[ -n "$rust_list" ]]; then
  echo "--- Rust ---" >> "$SIGS_FILE"
  extract_rust_sigs "$rust_list" >> "$SIGS_FILE"
fi

# --- Go ---
go_list=$(find_go)
if [[ -n "$go_list" ]]; then
  echo "--- Go ---" >> "$SIGS_FILE"
  extract_go_sigs "$go_list" >> "$SIGS_FILE"
fi

echo '```'
head -n "$MAX_SIGS" "$SIGS_FILE"
echo '```'
echo
fi

# ─── 4. Dependency Graph (module-level, path-aware) ──────────────────────────
if section_enabled deps; then
  echo "## 4. Dependency Graph (module-level #includes, path-aware)"
  echo
  echo "Includes resolved using compiler search order: same directory → -I paths → fallback."
  echo
  echo '```'
  # Collect all local includes and aggregate by module
  all_files=$(echo "$hdr_list"; find_impl)

  # Extract -I include paths from all Makefiles
  INC_PATHS=$(extract_include_paths "$(find_makefiles)")

  # Temp file for unresolved includes
  UNRESOLVED_FILE=$(mktemp)
  trap 'rm -f "$SIGS_FILE" "$UNRESOLVED_FILE"' EXIT

  # Resolve includes for each source file
  echo "$all_files" | while IFS= read -r rel; do
    f="$ROOT/$rel"
    src_mod=$(module_of "$rel")
    grep -ohE '#include[[:space:]]*"[^"]*"' "$f" 2>/dev/null | \
      sed 's/#include[[:space:]]*"//; s/"//' | sort -u | \
      while IFS= read -r inc; do
        result=$(resolve_include "$inc" "$rel" "$INC_PATHS" "$hdr_list")
        if [[ -n "$result" ]]; then
          resolved=$(echo "$result" | cut -f1)
          method=$(echo "$result" | cut -f2)
          dst_mod=$(module_of "$resolved")
          if [[ "$src_mod" != "$dst_mod" ]]; then
            case "$method" in
              same_dir)            echo "$src_mod -> $dst_mod" ;;
              include_path)        echo "$src_mod -> $dst_mod  [-I]" ;;
              fallback_unique)     echo "$src_mod -> $dst_mod  [fallback]" ;;
              fallback_ambiguous)  echo "$src_mod -> $dst_mod  [AMBIGUOUS: $inc]" ;;
              *)                   echo "$src_mod -> $dst_mod" ;;
            esac
          fi
        else
          # Unresolved local include — log to separate file
          echo "$rel: $inc" >> "$UNRESOLVED_FILE"
        fi
      done
  done | sort -u | head -n "$MAX_DEPS"
  echo '```'
  echo

  # Also show per-file includes for the main app/lib directories only
  echo "Per-file includes (key directories only):"
  echo
  echo '```'
  echo "$all_files" | grep -E '^(apps/|libavr32/src/|avr32/src/|common/)' | \
  while IFS= read -r rel; do
    f="$ROOT/$rel"
    incs=$(grep -ohE '#include[[:space:]]*"[^"]*"' "$f" 2>/dev/null | \
      sed 's/#include[[:space:]]*"//; s/"//' | sort -u | tr '\n' ', ' | sed 's/,$//')
    if [[ -n "$incs" ]]; then
      printf "  %s: %s\n" "$rel" "$incs"
    fi
  done | head -n 100
  echo '```'
  echo
fi

# ─── 4a. Unresolved Includes ─────────────────────────────────────────────────
if section_enabled deps; then
  echo "## 4a. Unresolved Includes"
  echo
  echo "Local includes (\"file.h\") that could not be resolved via same-directory,"
  echo "-I paths from Makefiles, or fallback filename matching."
  echo
  if [[ -s "$UNRESOLVED_FILE" ]]; then
    unres_count=$(wc -l < "$UNRESOLVED_FILE" | tr -d ' ')
    echo "**$unres_count unresolved include(s):**"
    echo
    echo '```'
    sort "$UNRESOLVED_FILE" | uniq -c | sort -rn
    echo '```'
  else
    echo "_(none — all local includes resolved)_"
  fi
  echo
fi

# ─── 5. Type Index ────────────────────────────────────────────────────────────
if section_enabled types; then
  echo "## 5. Type Index (typedefs from headers)"
  echo
  echo '```'
  echo "$hdr_list" | while IFS= read -r rel; do
    hdr="$ROOT/$rel"
    grep -nE '^[[:space:]]*typedef[[:space:]]' "$hdr" 2>/dev/null | \
      sed "s|^|[$rel] |" | head -10
  done | head -n "$MAX_TYPES"
  echo '```'
  echo
fi

# ─── 6. Build Targets ────────────────────────────────────────────────────────
if section_enabled targets; then
echo "## 6. Build Targets (Makefile)"
echo
echo '```'
echo "$(find_makefiles)" | while IFS= read -r rel; do
  mk="$ROOT/$rel"
  echo "[$rel]"
  grep -E '^[a-zA-Z_-]+:' "$mk" 2>/dev/null | sed 's/:.*//' | sort -u | sed 's/^/  /'
done
echo '```'
echo
fi

# ─── 7. Call Graph ──────────────────────────────────────────────────────────
if section_enabled callgraph; then
  SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
  if [[ -f "$SCRIPT_DIR/callgraph.py" ]] && command -v python3 &>/dev/null; then
    echo "## 7. Call Graph (function call adjacency list)"
    echo
    echo "Extracted via clang AST parser. Shows which functions call which others."
    echo "Edges capped at $MAX_CG. Internal calls (both caller and callee in codebase) prioritized."
    echo
    # Run callgraph.py and capture output
    CG_OUT=$(python3 "$SCRIPT_DIR/callgraph.py" "$ROOT" --max-edges "$MAX_CG" --verbose 2>/dev/null || true)
    if [[ -n "$CG_OUT" ]]; then
      echo "$CG_OUT"
      echo
    else
      echo '```'
      echo '(call graph extraction failed — requires python3 and clang)'
      echo '```'
      echo
    fi
  fi
fi

# ─── Section hashes (for quick diff detection) ──────────────────────────────
# Compute a hash of each section's content so codemap-diff.sh can skip
# unchanged sections without re-scanning them.
#
# Also store the complete file list (sorted, one per line) in a hidden
# footer block so codemap-diff.sh can reliably diff files without depending
# on section content.
#
# Format in footer:
#   Section hash: overview=<hash> modules=<hash> sigs=<hash> ...
#   File list hash: <hash>
#   File list:
#   <file1>
#   <file2>
#   ...

if [[ -n "${OUT_FILE:-}" ]]; then
  # Compute section hashes from the output file using a temp directory
  _hash_tmp=$(mktemp -d)
  # Split the file into per-section temp files, then hash each
  awk -v outdir="$_hash_tmp" '
    BEGIN { current_section = ""; section_file = "" }
    /^## [0-9]/ {
      if (current_section != "") close(section_file)
      # Extract section name from header like "## 1. Overview" or "## 4a. Unresolved"
      header = $0
      sub(/^## [0-9]+[a-z]?\. /, "", header)
      current_section = tolower(header)
      gsub(/ /, "_", current_section)
      section_file = outdir "/" current_section ".txt"
      print "" > section_file
      next
    }
    /^---$/ {
      if (current_section != "") { close(section_file); current_section = "" }
      next
    }
    current_section != "" { print > section_file }
  ' "$OUT_FILE"
  # Hash each section file and build the hash string
  SECTION_HASHES=""
  for _sf in "$_hash_tmp"/*.txt; do
    [[ -f "$_sf" ]] || continue
    _sec_name=$(basename "$_sf" .txt)
    _sec_hash=$(shasum -a 256 "$_sf" | cut -c1-8)
    SECTION_HASHES="${SECTION_HASHES}${_sec_name}=${_sec_hash} "
  done
  rm -rf "$_hash_tmp"
  # Compute file list hash (hash of the sorted file list)
  FILE_LIST_HASH=$(find_src | shasum -a 256 | cut -c1-8)
fi

# ─── Footer ──────────────────────────────────────────────────────────────────
echo "---"
if [[ -n "${OUT_FILE:-}" ]]; then
  bytes=$(wc -c < "$OUT_FILE" | tr -d ' ')
  lines=$(wc -l < "$OUT_FILE" | tr -d ' ')
  echo "_Size: ${bytes} bytes, ${lines} lines (~$((bytes / 4)) tokens)_"
  if [[ -n "$SECTION_HASHES" ]]; then
    echo "_Section hash: ${SECTION_HASHES}_"
  fi
  if [[ -n "$FILE_LIST_HASH" ]]; then
    echo "_File list hash: ${FILE_LIST_HASH}_"
  fi
fi
