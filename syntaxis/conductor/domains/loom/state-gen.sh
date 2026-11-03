#!/bin/bash
# Loom state-map generator.
# Scans the Loom workspace and vault for story projects, scene statuses,
# arc progress, and pending items. Outputs compact JSON to stdout.
#
# Environment:
#   CONDUCTOR_WORKSPACE — working directory (not used much for Loom; stories are in vault)
#   CONDUCTOR_DOMAIN    — domain id ("loom")

set -euo pipefail

LOOM_SCRIPTS="$HOME/.openclaw/workspace/projects/the-loom/scripts"
VAULT_STORIES="/Volumes/polly-workspace/vault/Projects/The Loom/Stories"
LOCAL_STORIES="$HOME/.openclaw/workspace/projects/the-loom/stories"
PYTHON="/Library/Frameworks/Python.framework/Versions/3.11/bin/python3"

# Discover story projects from both locations.
# Scans both top-level (Stories/Project/) and nested (Stories/World/Project/)
# directories. A directory is considered a project if it has outline/arc.md
# or project.json.
projects=()
for dir in "$VAULT_STORIES" "$LOCAL_STORIES"; do
  if [ -d "$dir" ]; then
    # Top-level projects
    for p in "$dir"/*/; do
      [ -d "$p" ] || continue
      name=$(basename "$p")
      [ "$name" = ".DS_Store" ] && continue
      # Check if this is a project dir (has outline/arc.md or project.json)
      if [ -f "$p/outline/arc.md" ] || [ -f "$p/project.json" ]; then
        projects+=("$name:$p")
      fi
      # Scan one level deeper for nested projects (e.g. Underlight/Quarry/)
      for sub in "$p"*/; do
        [ -d "$sub" ] || continue
        subname=$(basename "$sub")
        [ "$subname" = ".DS_Store" ] && continue
        if [ -f "$sub/outline/arc.md" ] || [ -f "$sub/project.json" ]; then
          projects+=("$subname:$sub")
        fi
      done
    done
  fi
done

# Build project summaries
project_summaries="[]"
if [ ${#projects[@]} -gt 0 ]; then
  project_summaries=$("$PYTHON" -c "
import json, os, re, sys
from pathlib import Path

projects = sys.argv[1:]
summaries = []

for proj_str in projects:
    name, proj_path = proj_str.split(':', 1)
    proj_dir = Path(proj_path)
    
    info = {'slug': name.lower(), 'path': str(proj_dir)}
    
    # Count scenes
    scenes_dir = proj_dir / 'scenes'
    scenes = []
    if scenes_dir.is_dir():
        for f in sorted(scenes_dir.glob('*.md')):
            text = f.read_text(encoding='utf-8', errors='replace')
            # Extract frontmatter
            fm = {}
            if text.startswith('---'):
                end = text.find('---', 3)
                if end > 0:
                    for line in text[3:end].strip().split('\n'):
                        if ':' in line:
                            k, v = line.split(':', 1)
                            fm[k.strip()] = v.strip().strip('\"')
            scenes.append({
                'file': f.name,
                'scene': fm.get('scene', '?'),
                'title': fm.get('title', f.stem),
                'status': fm.get('status', 'unknown'),
                'pov': fm.get('pov', ''),
                'words': fm.get('word_count', '?'),
            })
    info['scenes'] = scenes
    info['scene_count'] = len(scenes)
    info['drafted'] = sum(1 for s in scenes if s['status'] == 'draft')
    info['final'] = sum(1 for s in scenes if s['status'] == 'final')
    
    # Count characters
    chars_dir = proj_dir / 'characters'
    char_count = 0
    char_names = []
    if chars_dir.is_dir():
        for f in chars_dir.glob('*.md'):
            char_count += 1
            char_names.append(f.stem.replace('-', ' '))
    info['character_count'] = char_count
    info['characters'] = char_names[:10]
    
    # Outline status
    outline = proj_dir / 'outline' / 'arc.md'
    if outline.exists():
        text = outline.read_text(encoding='utf-8', errors='replace')
        # Count scene rows in table
        rows = re.findall(r'\|\s*\d+\s*\|', text)
        info['outline_scenes'] = len(rows)
        # Find pending scenes
        pending = re.findall(r'\|\s*(\d+)\s*\|[^|]*\|[^|]*pending', text, re.I)
        info['pending_scenes'] = pending[:5]
    else:
        info['outline_scenes'] = 0
        info['pending_scenes'] = []
    
    # World bible
    wb_dir = None
    for candidate in [proj_dir / 'world-bible', proj_dir / 'worldbuilding']:
        if candidate.is_dir():
            wb_dir = candidate
            break
    if not wb_dir:
        # Check for sibling directory with world-bible.md
        parent = proj_dir.parent
        for sibling in parent.iterdir():
            if sibling.is_dir() and sibling.name.lower().endswith('-world-bible'):
                wb_dir = sibling
                break
    info['has_world_bible'] = wb_dir is not None
    if wb_dir:
        info['world_bible_entries'] = len(list(wb_dir.glob('**/*.md')))
    
    summaries.append(info)

print(json.dumps(summaries, ensure_ascii=False))
" "${projects[@]}")
fi

# Check if Loom API is running
api_status="unknown"
if curl -s -o /dev/null -w '%{http_code}' http://localhost:4202/health 2>/dev/null | grep -q 200; then
  api_status="running"
else
  api_status="stopped"
fi

# Check if Muse Glimmer is running
muse_status="unknown"
if curl -s -o /dev/null -w '%{http_code}' http://localhost:4211/v1/models 2>/dev/null | grep -q 200; then
  muse_status="running"
else
  muse_status="stopped"
fi

# Check if Ollama is running
ollama_status="unknown"
if curl -s -o /dev/null -w '%{http_code}' http://localhost:11434/api/tags 2>/dev/null | grep -q 200; then
  ollama_status="running"
else
  ollama_status="stopped"
fi

# Output state as JSON
cat <<EOF
{
  "domain": "loom",
  "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "services": {
    "loom_api": "$api_status",
    "muse_glimmer": "$muse_status",
    "ollama": "$ollama_status"
  },
  "project_count": $(echo "$project_summaries" | "$PYTHON" -c "import json,sys; print(len(json.load(sys.stdin)))"),
  "projects": $project_summaries
}
EOF