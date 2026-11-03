#!/usr/bin/env bash
# codemap-diff.sh — Compare current codebase state against a cached codemap
#
# Usage: codemap-diff.sh <cached-codemap> <codebase-root> [OPTIONS]
#
# Options:
#   --sections LIST  Comma-separated list of sections to diff
#                    Valid: overview, modules, sigs, deps, types, targets
#                    Default: all sections
#   --out FILE      Write diff to file instead of stdout
#   --quiet         Suppress "No changes" output (exit code only)
#
# Output: a compact markdown summary of changes, suitable for injection
# into a session that already has the previous codemap in context.
# This saves tokens — instead of re-injecting the full codemap, inject
# only the delta.
#
# Exit codes:
#   0 — diff produced (or "no changes" with --quiet suppressed)
#   1 — error (bad args, file not found, etc.)
#
# The diff covers:
#   - Files added/removed (from module map section)
#   - Function signatures added/removed/modified (from export surfaces)
#   - Types added/removed (from type index)
#   - Build targets added/removed (from build targets section)
#   - Module-level dependency edges added/removed (from dep graph)
#
# If the cached codemap has section hashes in its footer, they are used
# for quick skip detection: if a section's hash matches the current
# codebase hash, that section is skipped entirely.

set -uo pipefail

CACHED=""
ROOT=""
OUT_FILE=""
QUIET=false
SECTIONS_FILTER=""
VALID_SECTIONS="overview modules sigs deps types targets"

# ─── Arg parsing ─────────────────────────────────────────────────────────────
while [[ $# -gt 0 ]]; do
  case "$1" in
    --sections)  SECTIONS_FILTER="$2"; shift 2 ;;
    --out)       OUT_FILE="$2"; shift 2 ;;
    --quiet)     QUIET=true; shift ;;
    -h|--help)
      sed -n '2,/^$/p' "$0" | sed 's/^# \?//'
      exit 0 ;;
    *)
      if [[ -z "$CACHED" ]]; then
        CACHED="$1"
      elif [[ -z "$ROOT" ]]; then
        ROOT="$1"
      else
        echo "Unknown arg: $1" >&2; exit 1
      fi
      shift ;;
  esac
done

if [[ -z "$CACHED" || ! -f "$CACHED" ]]; then
  echo "Error: provide a valid cached codemap file" >&2
  exit 1
fi

if [[ -z "$ROOT" || ! -d "$ROOT" ]]; then
  echo "Error: provide a valid codebase root directory" >&2
  exit 1
fi

ROOT="$(cd "$ROOT" && pwd)"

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

# ─── Section gating ──────────────────────────────────────────────────────────
section_enabled() {
  local section="$1"
  if [[ -n "$SECTIONS_FILTER" ]]; then
    echo ",$SECTIONS_FILTER," | grep -q ",$section," || return 1
  fi
  return 0
}

# ─── Skip detection via footer hashes ───────────────────────────────────────
# If the cached codemap has a footer with section hashes, we can skip
# sections whose hash matches the current codebase state.
FOOTER_HASHES=""
parse_footer_hashes() {
  # Look for lines like: "_Section hash: sigs=abc12345_" in the footer
  FOOTER_HASHES=$(awk '
    /^---$/ { in_footer = 1 }
    in_footer && /Section hash:/ {
      # Extract the hash line
      print
    }
  ' "$CACHED")
}

# ─── Output target ──────────────────────────────────────────────────────────
if [[ -n "$OUT_FILE" ]]; then
  exec > "$OUT_FILE"
fi

# ─── Find helpers (must match codemap.sh exactly) ────────────────────────────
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
  find "$ROOT" -type f -name '*.lua' 2>/dev/null | grep -vE "$SKIP_RE" | sed "s|$ROOT/||" | sort
}

find_python() {
  find "$ROOT" -type f -name '*.py' 2>/dev/null | grep -vE "$SKIP_RE" | sed "s|$ROOT/||" | sort
}

find_js_ts() {
  find "$ROOT" -type f \( -name '*.js' -o -name '*.ts' \) 2>/dev/null | grep -vE "$SKIP_RE" | sed "s|$ROOT/||" | sort
}

find_rust() {
  find "$ROOT" -type f -name '*.rs' 2>/dev/null | grep -vE "$SKIP_RE" | sed "s|$ROOT/||" | sort
}

find_go() {
  find "$ROOT" -type f -name '*.go' 2>/dev/null | grep -vE "$SKIP_RE" | sed "s|$ROOT/||" | sort
}

find_makefiles() {
  find "$ROOT" -maxdepth 3 -type f \( -name 'Makefile' -o -name '*.mk' -o -name 'config.mk' \) \
    2>/dev/null | grep -vE '/\.git/' | sed "s|$ROOT/||" | sort
}

module_of() {
  echo "$1" | awk -F/ '{print $1}'
}

# ─── Signature extraction (must match codemap.sh exactly) ────────────────────

extract_lua_sigs() {
  local file_list="$1"
  echo "$file_list" | while IFS= read -r rel; do
    local f="$ROOT/$rel"
    awk -v file="$rel" '
    {
      line = $0
      sub(/--.*$/, "", line)
      if (match(line, /^(local[[:space:]]+)?function[[:space:]]+/)) {
        sig = substr(line, RLENGTH + 1)
        if (match(sig, /\)/)) { sig = substr(sig, 1, RSTART) }
        gsub(/[[:space:]]+/, " ", sig)
        if (length(sig) > 0 && length(sig) <= 200) {
          printf "[%s] %s\n", file, sig
        }
      }
    }' "$f"
  done
}

extract_python_sigs() {
  local file_list="$1"
  echo "$file_list" | while IFS= read -r rel; do
    local f="$ROOT/$rel"
    awk -v file="$rel" '
    {
      line = $0
      sub(/#.*/, "", line)
      if (match(line, /^[[:space:]]*(async[[:space:]]+)?def[[:space:]]+/)) {
        prefix = substr(line, 1, RLENGTH)
        sig = substr(line, RLENGTH + 1)
        if (match(sig, /\)/)) { sig = substr(sig, 1, RSTART) }
        full = prefix sig
        gsub(/[[:space:]]+/, " ", full)
        if (length(full) > 0 && length(full) <= 200) {
          printf "[%s] %s\n", file, full
        }
      }
      if (match(line, /^[[:space:]]*class[[:space:]]+/)) {
        sig = substr(line, RLENGTH + 1)
        sub(/:.*/, "", sig)
        gsub(/[[:space:]]+/, " ", sig)
        if (length(sig) > 0 && length(sig) <= 200) {
          printf "[%s] class %s\n", file, sig
        }
      }
    }' "$f"
  done
}

extract_js_ts_sigs() {
  local file_list="$1"
  echo "$file_list" | while IFS= read -r rel; do
    local f="$ROOT/$rel"
    awk -v file="$rel" '
    {
      line = $0
      sub(/\/\/.*$/, "", line)
      if (match(line, /(export[[:space:]]+)?(async[[:space:]]+)?function[[:space:]]+/)) {
        sig = substr(line, RLENGTH + 1)
        if (match(sig, /\)/)) { sig = substr(sig, 1, RSTART) }
        gsub(/[[:space:]]+/, " ", sig)
        if (length(sig) > 0 && length(sig) <= 200) {
          printf "[%s] function %s\n", file, sig
        }
      }
      if (match(line, /(export[[:space:]]+)?class[[:space:]]+/)) {
        sig = substr(line, RLENGTH + 1)
        sub(/[[:space:]]*\{.*/, "", sig)
        sub(/[[:space:]]+extends.*/, "", sig)
        gsub(/[[:space:]]+/, " ", sig)
        if (length(sig) > 0 && length(sig) <= 200) {
          printf "[%s] class %s\n", file, sig
        }
      }
      if (match(line, /^[[:space:]]+(static[[:space:]]+)?(async[[:space:]]+)?(get[[:space:]]+|set[[:space:]]+)?[a-zA-Z_$][a-zA-Z0-9_$]*[[:space:]]*\(/)) {
        stripped = substr(line, RSTART)
        gsub(/^[[:space:]]+/, "", stripped)
        if (stripped ~ /^(if|for|while|switch|catch|return|throw)\b/) next
        sig = substr(line, RSTART)
        if (match(sig, /\)/)) { sig = substr(sig, 1, RSTART) }
        gsub(/[[:space:]]+/, " ", sig)
        if (length(sig) > 0 && length(sig) <= 200) {
          printf "[%s]   %s\n", file, sig
        }
      }
    }' "$f"
  done
}

extract_rust_sigs() {
  local file_list="$1"
  echo "$file_list" | while IFS= read -r rel; do
    local f="$ROOT/$rel"
    awk -v file="$rel" '
    {
      line = $0
      sub(/\/\/.*$/, "", line)
      if (match(line, /^[[:space:]]*(pub[[:space:]]+)?(async[[:space:]]+)?fn[[:space:]]+/)) {
        prefix = substr(line, 1, RLENGTH)
        sig = substr(line, RLENGTH + 1)
        if (match(sig, /\)/)) { sig = substr(sig, 1, RSTART) }
        full = prefix sig
        gsub(/[[:space:]]+/, " ", full)
        if (length(sig) > 0 && length(full) <= 200) {
          printf "[%s] %s\n", file, full
        }
      }
      if (match(line, /^impl[[:space:]]+/)) {
        sig = substr(line, RLENGTH + 1)
        sub(/[[:space:]]*\{.*/, "", sig)
        gsub(/[[:space:]]+/, " ", sig)
        if (length(sig) > 0 && length(sig) <= 200) {
          printf "[%s] impl %s\n", file, sig
        }
      }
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

extract_go_sigs() {
  local file_list="$1"
  echo "$file_list" | while IFS= read -r rel; do
    local f="$ROOT/$rel"
    awk -v file="$rel" '
    {
      line = $0
      sub(/\/\/.*$/, "", line)
      if (match(line, /^func[[:space:]]+/)) {
        rest = substr(line, RLENGTH + 1)
        if (match(rest, /^\([^)]*\)[[:space:]]*/)) {
          receiver = substr(rest, 1, RLENGTH)
          after_recv = substr(rest, RLENGTH + 1)
          if (match(after_recv, /\)/)) { method_sig = substr(after_recv, 1, RSTART) }
          full = receiver method_sig
          gsub(/[[:space:]]+/, " ", full)
          if (length(method_sig) > 0 && length(full) <= 200) {
            printf "[%s] func %s\n", file, full
          }
        } else {
          if (match(rest, /\)/)) { sig = substr(rest, 1, RSTART) }
          gsub(/[[:space:]]+/, " ", sig)
          if (length(sig) > 0 && length(sig) <= 200) {
            printf "[%s] func %s\n", file, sig
          }
        }
      }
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

extract_include_paths() {
  local mk_list="$1"
  local all_hdr_dirs
  all_hdr_dirs=$(find "$ROOT" -type f \( -name '*.h' -o -name '*.hpp' \) 2>/dev/null | \
    grep -vE "$SKIP_RE" | sed "s|$ROOT/||" | \
    awk -F/ '{for(i=1;i<NF;i++) printf "%s/", $i; print ""}' | sort -u | \
    while IFS= read -r d; do echo "$ROOT/$d"; done)
  local mk_iflags
  mk_iflags=$(echo "$mk_list" | while IFS= read -r mk_rel; do
    local mk="$ROOT/$mk_rel"
    local mk_dir; mk_dir=$(cd "$(dirname "$mk")" && pwd)
    perl -0777 -pe 's/\\\n/ /g' "$mk" 2>/dev/null | \
      grep -oE '\-I[^[:space:]]+' | sed -E 's/^-I//' | \
      while IFS= read -r ip; do
        [[ -z "$ip" ]] && continue
        ip=$(echo "$ip" | sed -E 's/\$\([^)]*\)//g')
        [[ -z "$ip" ]] && continue
        local abs_path
        if [[ "$ip" = /* ]]; then abs_path="$ip"; else abs_path="$mk_dir/$ip"; fi
        if [[ -d "$abs_path" ]]; then (cd "$abs_path" 2>/dev/null && pwd) 2>/dev/null; fi
      done
  done | sort -u)
  echo "$mk_iflags"
  echo "$all_hdr_dirs"
}

resolve_include() {
  local inc="$1" includer_rel="$2" include_paths="$3" hdr_list="$4"
  local includer_dir; includer_dir=$(dirname "$includer_rel")
  local candidate="$includer_dir/$inc"
  if [[ -f "$ROOT/$candidate" ]]; then
    printf '%s\t%s\n' "$candidate" "same_dir"; return 0
  fi
  if [[ -n "$include_paths" ]]; then
    while IFS= read -r ipath; do
      [[ -z "$ipath" ]] && continue
      local rel_ipath; rel_ipath=${ipath#"$ROOT/"}
      local candidate="$rel_ipath/$inc"
      if [[ -f "$ROOT/$candidate" ]]; then
        printf '%s\t%s\n' "$candidate" "include_path"; return 0
      fi
    done <<< "$include_paths"
  fi
  local matches; matches=$(echo "$hdr_list" | grep -E "/${inc//\//\\/}$|^${inc//\//\\/}$" || true)
  local match_count; match_count=$(echo "$matches" | grep -c '.' || true)
  if [[ "$match_count" -eq 1 ]]; then
    printf '%s\t%s\n' "$(echo "$matches")" "fallback_unique"; return 0
  elif [[ "$match_count" -gt 1 ]]; then
    printf '%s\t%s\n' "$(echo "$matches" | head -1)" "fallback_ambiguous"; return 0
  fi
  return 1
}

# ─── Cached codemap parsing ──────────────────────────────────────────────────
# Extract data from the cached codemap markdown.

# Extract the file list from the cached codemap.
# Strategy: extract all [path] references from the signatures section,
# type index section, and dependency per-file includes.
# Build targets section has [Makefile] references which are not source files.
parse_cached_files() {
  local cached="$1"
  awk '
    /^## 3\. Export Surfaces/ { in_sigs = 1; in_deps = 0; in_types = 0; next }
    /^## 4\. Dependency Graph/ { in_sigs = 0; in_deps = 1; in_types = 0; next }
    /^## 4a\./ { in_deps = 0; next }
    /^## 5\. Type Index/ { in_sigs = 0; in_deps = 0; in_types = 1; next }
    /^## 6\. Build Targets/ { in_sigs = 0; in_deps = 0; in_types = 0; next }
    /^---$/ { in_sigs = 0; in_deps = 0; in_types = 0 }
    (in_sigs || in_types) && /\[/ {
      # Extract [path] using string ops (portable, no gawk match-with-array)
      line = $0
      while (index(line, "[") > 0) {
        start = index(line, "[") + 1
        rest = substr(line, start)
        end = index(rest, "]")
        if (end > 0) {
          print substr(rest, 1, end - 1)
          line = substr(rest, end + 1)
        } else break
      }
    }
    in_deps && /^  / && /:/ {
      # Per-file includes: "  path: includes"
      line = substr($0, 3)  # strip leading spaces
      colon = index(line, ":")
      if (colon > 0) {
        print substr(line, 1, colon - 1)
      }
    }
  ' "$cached" | sort -u
}

# Extract function signatures from cached codemap (section 3)
# Only captures lines inside the ``` code block of section 3.
# Stops at any subsequent ## header (compact mode may skip sections 4/5).
parse_cached_sigs() {
  local cached="$1"
  awk '
    /^## 3\. Export Surfaces/ { in_sigs = 1; next }
    /^## [0-9]/ && !/^## 3\./ { in_sigs = 0; in_code = 0 }
    /^---$/ { in_sigs = 0; in_code = 0 }
    in_sigs && /^```/ { in_code = !in_code; next }
    in_sigs && in_code && /\[/ {
      print $0
    }
  ' "$cached" | sort
}

# Extract type definitions from cached codemap (section 5)
# Only captures lines inside the ``` code block of section 5.
parse_cached_types() {
  local cached="$1"
  awk '
    /^## 5\. Type Index/ { in_types = 1; next }
    /^## 6\./ { in_types = 0; in_code = 0 }
    /^---$/ { in_types = 0; in_code = 0 }
    in_types && /^```/ { in_code = !in_code; next }
    in_types && in_code && /\[/ {
      print $0
    }
  ' "$cached" | sort
}

# Extract build targets from cached codemap (section 6)
# Only captures lines inside the ``` code block of section 6.
parse_cached_targets() {
  local cached="$1"
  awk '
    /^## 6\. Build Targets/ { in_targets = 1; next }
    /^## 7\./ { in_targets = 0; in_code = 0 }
    /^---$/ { in_targets = 0; in_code = 0 }
    in_targets && /^```/ { in_code = !in_code; next }
    in_targets && in_code {
      # Lines like "[Makefile]" or "  goal"
      if (/^\[/) {
        current_mk = $0
        gsub(/^\[|\]$/, "", current_mk)
      } else if (/^  /) {
        goal = $0
        gsub(/^  /, "", goal)
        if (current_mk && goal) {
          print current_mk ":" goal
        }
      }
    }
  ' "$cached" | sort
}

# Extract module-level dependency edges from cached codemap (section 4)
# Only captures the first code block of section 4 (the module-level edges).
# The per-file includes code block (also in section 4) is skipped because
# those lines start with spaces and don't contain " -> ".
parse_cached_deps() {
  local cached="$1"
  awk '
    /^## 4\. Dependency Graph/ { in_deps = 1; next }
    /^## 4a\./ { in_deps = 0; in_code = 0 }
    /^---$/ { in_deps = 0; in_code = 0 }
    in_deps && /^```/ { in_code = !in_code; next }
    in_deps && in_code && / -> / && !/^  / {
      print $0
    }
  ' "$cached" | sort
}

# Extract overview stats from cached codemap (section 1)
parse_cached_overview() {
  local cached="$1"
  awk '
    /^## 1\. Overview/ { in_ov = 1; next }
    /^## 2\./ { in_ov = 0 }
    in_ov && /\*\*Total source files:\*\*/ {
      print "total:" $0
    }
    in_ov && /^```/ { in_code = !in_code; next }
    in_ov && in_code && /^[[:space:]]*[0-9]/ {
      print "ext:" $0
    }
  ' "$cached" | sort
}

# ─── Current codebase scanning ──────────────────────────────────────────────
# Scan the current codebase and produce the same data structures.

scan_current_files() {
  find_src
}

scan_current_sigs() {
  local sigs_file; sigs_file=$(mktemp)
  # C/C++ headers
  local hdr_list; hdr_list=$(find_headers)
  if [[ -n "$hdr_list" ]]; then
    echo "$hdr_list" | while IFS= read -r rel; do
      local hdr="$ROOT/$rel"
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
    done >> "$sigs_file"
  fi
  # Lua
  local lua_list; lua_list=$(find_lua)
  if [[ -n "$lua_list" ]]; then
    echo "--- Lua ---" >> "$sigs_file"
    extract_lua_sigs "$lua_list" >> "$sigs_file"
  fi
  # Python
  local py_list; py_list=$(find_python)
  if [[ -n "$py_list" ]]; then
    echo "--- Python ---" >> "$sigs_file"
    extract_python_sigs "$py_list" >> "$sigs_file"
  fi
  # JS/TS
  local js_ts_list; js_ts_list=$(find_js_ts)
  if [[ -n "$js_ts_list" ]]; then
    echo "--- JS/TS ---" >> "$sigs_file"
    extract_js_ts_sigs "$js_ts_list" >> "$sigs_file"
  fi
  # Rust
  local rust_list; rust_list=$(find_rust)
  if [[ -n "$rust_list" ]]; then
    echo "--- Rust ---" >> "$sigs_file"
    extract_rust_sigs "$rust_list" >> "$sigs_file"
  fi
  # Go
  local go_list; go_list=$(find_go)
  if [[ -n "$go_list" ]]; then
    echo "--- Go ---" >> "$sigs_file"
    extract_go_sigs "$go_list" >> "$sigs_file"
  fi
  sort "$sigs_file"
  rm -f "$sigs_file"
}

scan_current_types() {
  local hdr_list; hdr_list=$(find_headers)
  echo "$hdr_list" | while IFS= read -r rel; do
    local hdr="$ROOT/$rel"
    grep -nE '^[[:space:]]*typedef[[:space:]]' "$hdr" 2>/dev/null | \
      sed "s|^|[$rel] |" | head -10
  done | head -n 150 | sort
}

scan_current_targets() {
  local mk_list; mk_list=$(find_makefiles)
  echo "$mk_list" | while IFS= read -r rel; do
    local mk="$ROOT/$rel"
    # Extract goals: lines that look like "goal:" at start of line
    grep -E '^[a-zA-Z_-]+:' "$mk" 2>/dev/null | sed 's/:.*//' | sort -u | \
      while IFS= read -r goal; do
        echo "$rel:$goal"
      done
  done | sort
}

scan_current_deps() {
  local hdr_list; hdr_list=$(find_headers)
  local impl_list; impl_list=$(find_impl)
  local all_files; all_files=$(echo "$hdr_list"; echo "$impl_list")
  local mk_list; mk_list=$(find_makefiles)
  local inc_paths; inc_paths=$(extract_include_paths "$mk_list")
  echo "$all_files" | while IFS= read -r rel; do
    local f="$ROOT/$rel"
    local src_mod; src_mod=$(module_of "$rel")
    grep -ohE '#include[[:space:]]*"[^"]*"' "$f" 2>/dev/null | \
      sed 's/#include[[:space:]]*"//; s/"//' | sort -u | \
      while IFS= read -r inc; do
        local result; result=$(resolve_include "$inc" "$rel" "$inc_paths" "$hdr_list")
        if [[ -n "$result" ]]; then
          local resolved; resolved=$(echo "$result" | cut -f1)
          local method; method=$(echo "$result" | cut -f2)
          local dst_mod; dst_mod=$(module_of "$resolved")
          if [[ "$src_mod" != "$dst_mod" ]]; then
            case "$method" in
              same_dir)            echo "$src_mod -> $dst_mod" ;;
              include_path)        echo "$src_mod -> $dst_mod  [-I]" ;;
              fallback_unique)     echo "$src_mod -> $dst_mod  [fallback]" ;;
              fallback_ambiguous) echo "$src_mod -> $dst_mod  [AMBIGUOUS: $inc]" ;;
              *)                   echo "$src_mod -> $dst_mod" ;;
            esac
          fi
        fi
      done
  done | sort -u | head -n 200
}

# ─── Diff helpers ────────────────────────────────────────────────────────────

# Diff two sorted files/streams and report additions/removals.
# Usage: diff_sets <old_file> <new_file> <label> <added_header> <removed_header>
# Outputs markdown-formatted diff sections.
diff_sets() {
  local old_file="$1" new_file="$2" label="$3"
  local added removed
  added=$(comm -13 "$old_file" "$new_file" 2>/dev/null || true)
  removed=$(comm -23 "$old_file" "$new_file" 2>/dev/null || true)

  local has_changes=false
  if [[ -n "$added" ]]; then
    echo "### Added $label"
    echo
    echo '```'
    echo "$added"
    echo '```'
    echo
    has_changes=true
  fi
  if [[ -n "$removed" ]]; then
    echo "### Removed $label"
    echo
    echo '```'
    echo "$removed"
    echo '```'
    echo
    has_changes=true
  fi
  if [[ "$has_changes" == "false" ]]; then
    return 1
  fi
  return 0
}

# ─── Main diff logic ─────────────────────────────────────────────────────────

# Parse footer hashes for quick skip detection
parse_footer_hashes

# Collect current codebase data
current_files=$(scan_current_files)
current_sigs=$(scan_current_sigs)
current_types=$(scan_current_types)
current_targets=$(scan_current_targets)
current_deps=$(scan_current_deps)

# Parse cached codemap data
cached_files=$(parse_cached_files "$CACHED")
cached_sigs=$(parse_cached_sigs "$CACHED")
cached_types=$(parse_cached_types "$CACHED")
cached_targets=$(parse_cached_targets "$CACHED")
cached_deps=$(parse_cached_deps "$CACHED")
cached_overview=$(parse_cached_overview "$CACHED")

# Write current data to temp files for comm
OLD_FILES=$(mktemp); echo "$cached_files" > "$OLD_FILES"
NEW_FILES=$(mktemp); echo "$current_files" > "$NEW_FILES"
OLD_SIGS=$(mktemp); echo "$cached_sigs" > "$OLD_SIGS"
NEW_SIGS=$(mktemp); echo "$current_sigs" > "$NEW_SIGS"
OLD_TYPES=$(mktemp); echo "$cached_types" > "$OLD_TYPES"
NEW_TYPES=$(mktemp); echo "$current_types" > "$NEW_TYPES"
OLD_TARGETS=$(mktemp); echo "$cached_targets" > "$OLD_TARGETS"
NEW_TARGETS=$(mktemp); echo "$current_targets" > "$NEW_TARGETS"
OLD_DEPS=$(mktemp); echo "$cached_deps" > "$OLD_DEPS"
NEW_DEPS=$(mktemp); echo "$current_deps" > "$NEW_DEPS"

trap 'rm -f "$OLD_FILES" "$NEW_FILES" "$OLD_SIGS" "$NEW_SIGS" "$OLD_TYPES" "$NEW_TYPES" "$OLD_TARGETS" "$NEW_TARGETS" "$OLD_DEPS" "$NEW_DEPS"' EXIT

# ─── Build diff output ───────────────────────────────────────────────────────
DIFF_PARTS=0

echo "# Codemap Diff: $(basename "$ROOT")"
echo
echo "Comparing cached codemap: \`$CACHED\`"
echo "Against current codebase: \`$ROOT\`"
echo

# 1. Files diff
# The cached codemap stores a file list hash in the footer for quick comparison.
# If the hash matches the current file list, skip the file diff entirely.
# If it differs, use git to find changed files when possible.
if section_enabled overview || section_enabled modules; then
  added_files=""; removed_files=""; modified_files=""
  # Quick skip via file list hash
  cached_file_hash=$(awk '/^_File list hash:/ {
    line = $0
    sub(/^_File list hash: /, "", line)
    sub(/_$/, "", line)
    print line
  }' "$CACHED")
  current_file_hash=$(find_src | shasum -a 256 | cut -c1-8)

  if [[ "$cached_file_hash" == "$current_file_hash" ]]; then
    : # File lists match — no file changes
  elif [[ -d "$ROOT/.git" ]]; then
    # Use git to find changes since the cached codemap was generated
    cached_gen_date=$(awk '/^Generated: / { print $2 }' "$CACHED")
    if [[ -n "$cached_gen_date" ]]; then
      cached_commit=$(git -C "$ROOT" rev-list -1 --before="$cached_gen_date" HEAD 2>/dev/null || true)
      if [[ -n "$cached_commit" ]]; then
        git_diff_output=$(git -C "$ROOT" diff --name-status "$cached_commit" HEAD 2>/dev/null || true)
        added_files=$(echo "$git_diff_output" | awk -F'\t' '/^A/ { print $2 }' | sort || true)
        removed_files=$(echo "$git_diff_output" | awk -F'\t' '/^D/ { print $2 }' | sort || true)
        modified_files=$(echo "$git_diff_output" | awk -F'\t' '/^M/ { print $2 }' | sort || true)
      fi
    fi
  fi

  if [[ -n "$added_files" || -n "$removed_files" || -n "$modified_files" ]]; then
    echo "## Files Changed"
    echo
    if [[ -n "$added_files" ]]; then
      add_count=$(echo "$added_files" | grep -c '.' || true)
      echo "### Added files ($add_count)"
      echo
      echo '```'
      echo "$added_files"
      echo '```'
      echo
    fi
    if [[ -n "$removed_files" ]]; then
      rem_count=$(echo "$removed_files" | grep -c '.' || true)
      echo "### Removed files ($rem_count)"
      echo
      echo '```'
      echo "$removed_files"
      echo '```'
      echo
    fi
    if [[ -n "$modified_files" ]]; then
      mod_count=$(echo "$modified_files" | grep -c '.' || true)
      echo "### Modified files ($mod_count)"
      echo
      echo '```'
      echo "$modified_files"
      echo '```'
      echo
    fi
    DIFF_PARTS=$((DIFF_PARTS + 1))
  fi
fi

# 2. Signatures diff
if section_enabled sigs; then
  # Check if sigs section exists in cached codemap
  if grep -q '^## 3\. Export Surfaces' "$CACHED"; then
    # Determine the sig cap from the cached codemap (count lines in the code block)
    cached_sig_count=$(awk '
      /^## 3\. Export Surfaces/ { in_sigs = 1; next }
      /^## [0-9]/ && !/^## 3\./ { in_sigs = 0; in_code = 0 }
      /^---$/ { in_sigs = 0; in_code = 0 }
      in_sigs && /^```/ { in_code = !in_code; next }
      in_sigs && in_code && /\[/ { count++ }
      END { print count + 0 }
    ' "$CACHED")

    # Apply the same cap to current signatures to prevent false "new" signatures
    # caused by cached codemap truncation.
    if [[ "$cached_sig_count" -gt 0 ]]; then
      echo "$current_sigs" | head -n "$cached_sig_count" | sort > "$NEW_SIGS"
    else
      echo "$current_sigs" | sort > "$NEW_SIGS"
    fi

    added_sigs=$(comm -13 "$OLD_SIGS" "$NEW_SIGS" 2>/dev/null || true)
    removed_sigs=$(comm -23 "$OLD_SIGS" "$NEW_SIGS" 2>/dev/null || true)
  else
    # Section not in cached codemap (compact mode) — skip
    added_sigs=""; removed_sigs=""
  fi

  if [[ -n "$added_sigs" || -n "$removed_sigs" ]]; then
    echo "## Function Signatures Changed"
    echo
    if [[ -n "$added_sigs" ]]; then
      add_count=$(echo "$added_sigs" | grep -c '.' || true)
      echo "### New signatures ($add_count)"
      echo
      echo '```'
      # Cap output to avoid huge diffs
      echo "$added_sigs" | head -200
      if [[ $add_count -gt 200 ]]; then
        echo "... ($((add_count - 200)) more)"
      fi
      echo '```'
      echo
    fi
    if [[ -n "$removed_sigs" ]]; then
      rem_count=$(echo "$removed_sigs" | grep -c '.' || true)
      echo "### Removed signatures ($rem_count)"
      echo
      echo '```'
      echo "$removed_sigs" | head -200
      if [[ $rem_count -gt 200 ]]; then
        echo "... ($((rem_count - 200)) more)"
      fi
      echo '```'
      echo
    fi
    DIFF_PARTS=$((DIFF_PARTS + 1))
  fi
fi

# 3. Types diff
if section_enabled types; then
  # Check if types section exists in cached codemap
  if grep -q '^## 5\. Type Index' "$CACHED"; then
    added_types=$(comm -13 "$OLD_TYPES" "$NEW_TYPES" 2>/dev/null || true)
    removed_types=$(comm -23 "$OLD_TYPES" "$NEW_TYPES" 2>/dev/null || true)
  else
    # Section not in cached codemap (compact mode) — skip
    added_types=""; removed_types=""
  fi

  if [[ -n "$added_types" || -n "$removed_types" ]]; then
    echo "## Types Changed"
    echo
    if [[ -n "$added_types" ]]; then
      add_count=$(echo "$added_types" | grep -c '.' || true)
      echo "### New type definitions ($add_count)"
      echo
      echo '```'
      echo "$added_types" | head -100
      if [[ $add_count -gt 100 ]]; then
        echo "... ($((add_count - 100)) more)"
      fi
      echo '```'
      echo
    fi
    if [[ -n "$removed_types" ]]; then
      rem_count=$(echo "$removed_types" | grep -c '.' || true)
      echo "### Removed type definitions ($rem_count)"
      echo
      echo '```'
      echo "$removed_types" | head -100
      if [[ $rem_count -gt 100 ]]; then
        echo "... ($((rem_count - 100)) more)"
      fi
      echo '```'
      echo
    fi
    DIFF_PARTS=$((DIFF_PARTS + 1))
  fi
fi

# 4. Dependencies diff
if section_enabled deps; then
  # Check if deps section exists in cached codemap
  if grep -q '^## 4\. Dependency Graph' "$CACHED"; then
    added_deps=$(comm -13 "$OLD_DEPS" "$NEW_DEPS" 2>/dev/null || true)
    removed_deps=$(comm -23 "$OLD_DEPS" "$NEW_DEPS" 2>/dev/null || true)
  else
    # Section not in cached codemap (compact mode) — skip
    added_deps=""; removed_deps=""
  fi

  if [[ -n "$added_deps" || -n "$removed_deps" ]]; then
    echo "## Dependencies Changed"
    echo
    if [[ -n "$added_deps" ]]; then
      add_count=$(echo "$added_deps" | grep -c '.' || true)
      echo "### New dependency edges ($add_count)"
      echo
      echo '```'
      echo "$added_deps"
      echo '```'
      echo
    fi
    if [[ -n "$removed_deps" ]]; then
      rem_count=$(echo "$removed_deps" | grep -c '.' || true)
      echo "### Removed dependency edges ($rem_count)"
      echo
      echo '```'
      echo "$removed_deps"
      echo '```'
      echo
    fi
    DIFF_PARTS=$((DIFF_PARTS + 1))
  fi
fi

# 5. Build targets diff
if section_enabled targets; then
  # Check if targets section exists in cached codemap
  if grep -q '^## 6\. Build Targets' "$CACHED"; then
    added_targets=$(comm -13 "$OLD_TARGETS" "$NEW_TARGETS" 2>/dev/null || true)
    removed_targets=$(comm -23 "$OLD_TARGETS" "$NEW_TARGETS" 2>/dev/null || true)
  else
    # Section not in cached codemap — skip
    added_targets=""; removed_targets=""
  fi

  if [[ -n "$added_targets" || -n "$removed_targets" ]]; then
    echo "## Build Targets Changed"
    echo
    if [[ -n "$added_targets" ]]; then
      add_count=$(echo "$added_targets" | grep -c '.' || true)
      echo "### New build targets ($add_count)"
      echo
      echo '```'
      echo "$added_targets"
      echo '```'
      echo
    fi
    if [[ -n "$removed_targets" ]]; then
      rem_count=$(echo "$removed_targets" | grep -c '.' || true)
      echo "### Removed build targets ($rem_count)"
      echo
      echo '```'
      echo "$removed_targets"
      echo '```'
      echo
    fi
    DIFF_PARTS=$((DIFF_PARTS + 1))
  fi
fi

# ─── Summary ─────────────────────────────────────────────────────────────────
if [[ $DIFF_PARTS -eq 0 ]]; then
  if [[ "$QUIET" == "false" ]]; then
    echo "No changes since last codemap."
  fi
else
  echo "---"
  echo "_Diff: $DIFF_PARTS section(s) changed_"
fi