#!/usr/bin/env bash
# codemap-inject.sh — Generate, cache, and inject codemaps for OpenClaw sessions
#
# Usage:
#   codemap-inject.sh <codebase-name>                      # Generate/cache codemap for a registered codebase
#   codemap-inject.sh <codebase-name> --force               # Force regenerate (skip cache)
#   codemap-inject.sh <codebase-name> --sections ov,sigs    # Generate with only specified sections
#   codemap-inject.sh --list                                # List registered codebases
#   codemap-inject.sh --inject <codebase-name>              # Output cached codemap for injection
#   codemap-inject.sh --inject <codebase-name> --sections ov,sigs  # Inject with section override
#   codemap-inject.sh --diff <codebase-name>                # Show what changed since last codemap
#   codemap-inject.sh --diff <codebase-name> --sections ov,sigs  # Diff only specified sections
#
# This script is called by the codemap skill or session start to ensure
# a fresh codemap is available for context injection.

set -uo pipefail

REGISTRY="$HOME/.openclaw/codemaps/registry.json"
CACHE_DIR="$HOME/.openclaw/codemaps"
CODEMAP_SH="$HOME/.openclaw/workspace/projects/syntaxis/codemap/codemap.sh"
CODEMAP_DIFF_SH="$HOME/.openclaw/workspace/projects/syntaxis/codemap/codemap-diff.sh"
SECTIONS_CLI=""

# When --sections is passed on CLI, use a suffixed cache file so partial
# codemaps don't shadow the full cache.
sections_cache_suffix() {
  local sections="$1"
  if [[ -z "$sections" ]]; then
    echo ""
  else
    # Convert comma-separated to safe filename: overview,sigs -> __overview-sigs
    echo "__$(echo "$sections" | tr ',' '-')"
  fi
}

# ─── Helpers ────────────────────────────────────────────────────────────────

json_get() {
  local file="$1"
  local path="$2"
  python3 -c "
import json, sys
with open('$file') as f:
    data = json.load(f)
obj = data
for key in '$path'.split('.'):
    if key.isdigit():
        obj = obj[int(key)]
    elif key in obj:
        obj = obj[key]
    else:
        print('', end='')
        sys.exit(0)
print(obj if not isinstance(obj, bool) else ('true' if obj else 'false'), end='')
" 2>/dev/null
}

json_get_raw() {
  local file="$1"
  local path="$2"
  python3 -c "
import json
with open('$file') as f:
    data = json.load(f)
obj = data
for key in '$path'.split('.'):
    if key.isdigit():
        obj = obj[int(key)]
    elif key in obj:
        obj = obj[key]
    else:
        sys.exit(0)
if isinstance(obj, (dict, list)):
    print(json.dumps(obj))
else:
    print(obj if not isinstance(obj, bool) else ('true' if obj else 'false'))
" 2>/dev/null
}

get_git_head() {
  local root="$1"
  if [[ -d "$root/.git" ]]; then
    git -C "$root" rev-parse HEAD 2>/dev/null || echo ""
  else
    echo ""
  fi
}

get_codebase_mtime() {
  local root="$1"
  # Get the most recent mtime of source files (excluding .git, build, vendor)
  find "$root" -type f \
    \( -name '*.c' -o -name '*.h' -o -name '*.cpp' -o -name '*.hpp' \
       -o -name '*.lua' -o -name '*.py' -o -name '*.js' -o -name '*.ts' \
       -o -name '*.rs' -o -name '*.go' -o -name '*.sh' \) \
    -not -path '*/.git/*' -not -path '*/node_modules/*' -not -path '*/build/*' \
    -not -path '*/vendor/*' -not -path '*/third-party/*' \
    -print -exec stat -f '%m' {} \; 2>/dev/null | \
    awk 'NR%2==0' | sort -rn | head -1
}

# ─── Commands ─────────────────────────────────────────────────────────────

cmd_list() {
  echo "Registered codebases:"
  python3 -c "
import json
with open('$REGISTRY') as f:
    data = json.load(f)
for name, cb in data.get('codebases', {}).items():
    root = cb.get('root', '?')
    mode = cb.get('mode', 'compact')
    cached = 'cached' if cb.get('lastGenerated') else 'not cached'
    sections = cb.get('sections', '')
    sec_str = f', sections={sections}' if sections else ''
    print(f'  {name}: {root} ({mode}, {cached}{sec_str})')
" 2>/dev/null
}

cmd_generate() {
  local name="$1"
  local force="${2:-false}"
  local sections_override="${3:-}"
  if [[ "$force" == "--force" || "$force" == "true" ]]; then
    force=true
  fi

  # Determine sections: CLI override > registry config > none (all sections)
  local sections=""
  if [[ -n "$sections_override" ]]; then
    sections="$sections_override"
  else
    sections=$(json_get "$REGISTRY" "codebases.${name}.sections")
  fi

  # Look up codebase in registry
  local root
  root=$(json_get "$REGISTRY" "codebases.${name}.root")
  if [[ -z "$root" ]]; then
    echo "Error: codebase '$name' not found in registry" >&2
    echo "Registered codebases:" >&2
    cmd_list >&2
    exit 1
  fi

  # Expand ~ in root
  root="${root/#\~/$HOME}"

  if [[ ! -d "$root" ]]; then
    echo "Error: codebase root '$root' does not exist" >&2
    exit 1
  fi

  # Resolve cache path
  local cache_path
  cache_path=$(json_get "$REGISTRY" "codebases.${name}.cachePath")
  if [[ -z "$cache_path" ]]; then
    cache_path="$CACHE_DIR/${name}.md"
  fi
  cache_path="${cache_path/#\~/$HOME}"

  # If sections are specified (CLI or registry), use a suffixed cache file
  local sec_suffix
  sec_suffix=$(sections_cache_suffix "$sections")
  if [[ -n "$sec_suffix" ]]; then
    # Insert suffix before .md extension
    cache_path="${cache_path%.md}${sec_suffix}.md"
  fi

  # Check cache validity
  local invalidate_on
  invalidate_on=$(json_get "$REGISTRY" "codebases.${name}.invalidateOn")
  [[ -z "$invalidate_on" ]] && invalidate_on="git-head"

  local cached_head
  cached_head=$(json_get "$REGISTRY" "codebases.${name}.lastGitHead")
  local current_head
  current_head=$(get_git_head "$root")

  local needs_regen=false

  if [[ "$force" == "true" ]]; then
    needs_regen=true
  elif [[ ! -f "$cache_path" ]]; then
    needs_regen=true
  elif [[ "$invalidate_on" == "git-head" && -n "$current_head" ]]; then
    if [[ "$cached_head" != "$current_head" ]]; then
      needs_regen=true
    fi
  elif [[ "$invalidate_on" == "mtime" ]]; then
    # Check if any source file is newer than the cache
    local cache_mtime
    cache_mtime=$(stat -f '%m' "$cache_path" 2>/dev/null || echo 0)
    local newest_src
    newest_src=$(get_codebase_mtime "$root")
    if [[ -n "$newest_src" && "$newest_src" -gt "$cache_mtime" ]]; then
      needs_regen=true
    fi
  fi

  if [[ "$needs_regen" == "false" ]]; then
    echo "Codemap for '$name' is up to date (cached at $cache_path)" >&2
    exit 0
  fi

  # Build codemap.sh arguments from options
  local mode
  mode=$(json_get "$REGISTRY" "codebases.${name}.mode")
  [[ -z "$mode" ]] && mode="compact"

  local args=()
  if [[ "$mode" == "compact" ]]; then
    args+=("--no-deps" "--no-types" "--no-callgraph" "--max-sigs" "200")
  fi

  # Parse options from registry
  local options_json
  options_json=$(json_get_raw "$REGISTRY" "codebases.${name}.options")
  if [[ -n "$options_json" && "$options_json" != "None" ]]; then
    while IFS= read -r opt; do
      [[ -z "$opt" ]] && continue
      args+=("$opt")
    done < <(python3 -c "
import json
opts = json.loads('''$options_json''')
for k, v in opts.items():
    if isinstance(v, bool):
        if v:
            print(k)
    elif isinstance(v, (int, float)):
        print(k)
        print(str(v))
    else:
        print(k)
        print(v)
" 2>/dev/null)
  fi

  # Add --sections if specified (CLI override or registry config)
  if [[ -n "$sections" ]]; then
    args+=("--sections" "$sections")
  fi

  args+=("--out" "$cache_path")
  args+=("$root")

  echo "Generating codemap for '$name' (root: $root)..." >&2
  bash "$CODEMAP_SH" "${args[@]}" >&2

  if [[ $? -ne 0 ]]; then
    echo "Error: codemap.sh failed" >&2
    exit 1
  fi

  # Update registry with generation metadata
  python3 -c "
import json
with open('$REGISTRY') as f:
    data = json.load(f)

data['codebases']['$name']['lastGenerated'] = '$(date -u +%Y-%m-%dT%H:%M:%SZ)'
if '$current_head':
    data['codebases']['$name']['lastGitHead'] = '$current_head'

with open('$REGISTRY', 'w') as f:
    json.dump(data, f, indent=2)
    f.write('\n')
" 2>/dev/null

  local size
  size=$(wc -c < "$cache_path" | tr -d ' ')
  echo "Codemap generated: $cache_path ($size bytes)" >&2
}

cmd_inject() {
  local name="$1"
  local sections_override="${2:-}"

  # Determine sections: CLI override > registry config > none
  local sections=""
  if [[ -n "$sections_override" ]]; then
    sections="$sections_override"
  else
    sections=$(json_get "$REGISTRY" "codebases.${name}.sections")
  fi

  local cache_path
  cache_path=$(json_get "$REGISTRY" "codebases.${name}.cachePath")
  if [[ -z "$cache_path" ]]; then
    cache_path="$CACHE_DIR/${name}.md"
  fi
  cache_path="${cache_path/#\~/$HOME}"

  # If sections are specified, use a suffixed cache file
  local sec_suffix
  sec_suffix=$(sections_cache_suffix "$sections")
  if [[ -n "$sec_suffix" ]]; then
    cache_path="${cache_path%.md}${sec_suffix}.md"
  fi

  if [[ ! -f "$cache_path" ]]; then
    # Generate if not cached
    cmd_generate "$name" false "$sections" 2>/dev/null
  fi

  if [[ -f "$cache_path" ]]; then
    cat "$cache_path"
  else
    echo "Error: no codemap available for '$name'" >&2
    exit 1
  fi
}

# ─── Diff command ────────────────────────────────────────────────────────

cmd_diff() {
  local name="$1"
  local sections_override="${2:-}"

  # Determine sections: CLI override > registry config > none (all sections)
  local sections=""
  if [[ -n "$sections_override" ]]; then
    sections="$sections_override"
  else
    sections=$(json_get "$REGISTRY" "codebases.${name}.sections")
  fi

  # Look up codebase in registry
  local root
  root=$(json_get "$REGISTRY" "codebases.${name}.root")
  if [[ -z "$root" ]]; then
    echo "Error: codebase '$name' not found in registry" >&2
    cmd_list >&2
    exit 1
  fi
  root="${root/#\~/$HOME}"

  if [[ ! -d "$root" ]]; then
    echo "Error: codebase root '$root' does not exist" >&2
    exit 1
  fi

  # Resolve cache path (must match cmd_generate logic)
  local cache_path
  cache_path=$(json_get "$REGISTRY" "codebases.${name}.cachePath")
  if [[ -z "$cache_path" ]]; then
    cache_path="$CACHE_DIR/${name}.md"
  fi
  cache_path="${cache_path/#\~/$HOME}"

  # If sections are specified, use a suffixed cache file
  local sec_suffix
  sec_suffix=$(sections_cache_suffix "$sections")
  if [[ -n "$sec_suffix" ]]; then
    cache_path="${cache_path%.md}${sec_suffix}.md"
  fi

  if [[ ! -f "$cache_path" ]]; then
    echo "Error: no cached codemap for '$name'. Run 'codemap-inject.sh $name' first." >&2
    exit 1
  fi

  # Build diff args
  local diff_args=()
  diff_args+=("$cache_path" "$root")
  if [[ -n "$sections" ]]; then
    diff_args+=("--sections" "$sections")
  fi

  bash "$CODEMAP_DIFF_SH" "${diff_args[@]}"
}

# ─── Arg parsing ──────────────────────────────────────────────────────────

if [[ $# -eq 0 ]]; then
  echo "Usage: codemap-inject.sh <codebase-name> [--force] | --sections LIST | --list | --inject <name> [--sections LIST]" >&2
  exit 1
fi

# Parse --sections from anywhere in args, then dispatch
SECTIONS_ARG=""
POSITIONAL=()
while [[ $# -gt 0 ]]; do
  case "$1" in
    --sections)
      SECTIONS_ARG="$2"; shift 2 ;;
    *)
      POSITIONAL+=("$1"); shift ;;
  esac
done
set -- "${POSITIONAL[@]}"

case "${1:-}" in
  --list)
    cmd_list
    ;;
  --inject)
    if [[ -z "${2:-}" ]]; then
      echo "Error: --inject requires a codebase name" >&2
      exit 1
    fi
    cmd_inject "$2" "$SECTIONS_ARG"
    ;;
  --diff)
    if [[ -z "${2:-}" ]]; then
      echo "Error: --diff requires a codebase name" >&2
      exit 1
    fi
    cmd_diff "$2" "$SECTIONS_ARG"
    ;;
  "")
    echo "Error: no command specified" >&2
    exit 1
    ;;
  *)
    # <codebase-name> [--force]
    local_force="false"
    if [[ "${2:-}" == "--force" ]]; then
      local_force="--force"
    fi
    cmd_generate "$1" "$local_force" "$SECTIONS_ARG"
    ;;
esac