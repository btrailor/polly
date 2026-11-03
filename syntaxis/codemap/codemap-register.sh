#!/usr/bin/env bash
# codemap-register.sh — Register a codebase for automatic codemap injection
#
# Usage:
#   codemap-register.sh <name> <root-path> [options]
#
# Options:
#   --mode compact|full       Codemap density (default: compact)
#   --invalidate-on git-head|mtime  Cache invalidation strategy (default: git-head)
#   --max-sigs N              Max function signatures
#   --max-deps N              Max dependency edges
#   --max-types N             Max type definitions
#   --no-deps                 Skip dependency graph
#   --no-types                Skip type index
#   --no-callgraph            Skip call graph
#
# Adds or updates a codebase entry in ~/.openclaw/codemaps/registry.json

set -uo pipefail

REGISTRY="$HOME/.openclaw/codemaps/registry.json"
mkdir -p "$(dirname "$REGISTRY")"

if [[ $# -lt 2 ]]; then
  echo "Usage: codemap-register.sh <name> <root-path> [options]" >&2
  exit 1
fi

NAME="$1"
ROOT="$2"
shift 2

# Expand ~ in root
ROOT="${ROOT/#\~/$HOME}"

if [[ ! -d "$ROOT" ]]; then
  echo "Error: root path '$ROOT' does not exist" >&2
  exit 1
fi

# Defaults
MODE="compact"
INVALIDATE_ON="git-head"
OPTS_JSON="{}"

# Parse options
while [[ $# -gt 0 ]]; do
  case "$1" in
    --mode)          MODE="$2"; shift 2 ;;
    --invalidate-on) INVALIDATE_ON="$2"; shift 2 ;;
    --max-sigs)      OPTS_JSON=$(echo "$OPTS_JSON" | python3 -c "import json,sys; d=json.load(sys.stdin); d['--max-sigs']=$2; print(json.dumps(d))"); shift 2 ;;
    --max-deps)      OPTS_JSON=$(echo "$OPTS_JSON" | python3 -c "import json,sys; d=json.load(sys.stdin); d['--max-deps']=$2; print(json.dumps(d))"); shift 2 ;;
    --max-types)     OPTS_JSON=$(echo "$OPTS_JSON" | python3 -c "import json,sys; d=json.load(sys.stdin); d['--max-types']=$2; print(json.dumps(d))"); shift 2 ;;
    --no-deps)       OPTS_JSON=$(echo "$OPTS_JSON" | python3 -c "import json,sys; d=json.load(sys.stdin); d['--no-deps']=True; print(json.dumps(d))"); shift ;;
    --no-types)      OPTS_JSON=$(echo "$OPTS_JSON" | python3 -c "import json,sys; d=json.load(sys.stdin); d['--no-types']=True; print(json.dumps(d))"); shift ;;
    --no-callgraph)  OPTS_JSON=$(echo "$OPTS_JSON" | python3 -c "import json,sys; d=json.load(sys.stdin); d['--no-callgraph']=True; print(json.dumps(d))"); shift ;;
    *)
      echo "Unknown option: $1" >&2
      exit 1
      ;;
  esac
done

# Normalize root path
ROOT="$(cd "$ROOT" && pwd)"

# Update registry
python3 -c "
import json, os

registry_path = '$REGISTRY'

# Load existing registry or create new
if os.path.exists(registry_path):
    with open(registry_path) as f:
        data = json.load(f)
else:
    data = {'\$schema': 'codemap-registry-v1', 'version': 1, 'codebases': {}, 'defaults': {'mode': 'compact', 'invalidateOn': 'git-head', 'options': {'--no-callgraph': True, '--max-sigs': 300, '--max-deps': 150, '--max-types': 100}}}

opts = json.loads('''$OPTS_JSON''')

data['codebases']['$NAME'] = {
    'root': '$ROOT',
    'cachePath': '~/.openclaw/codemaps/$NAME.md',
    'mode': '$MODE',
    'invalidateOn': '$INVALIDATE_ON',
    'lastGenerated': None,
    'lastGitHead': None,
    'options': opts
}

with open(registry_path, 'w') as f:
    json.dump(data, f, indent=2)
    f.write('\n')

print(f'Registered codebase: $NAME -> $ROOT')
print(f'  Mode: $MODE')
print(f'  Invalidation: $INVALIDATE_ON')
print(f'  Cache: ~/.openclaw/codemaps/$NAME.md')
"