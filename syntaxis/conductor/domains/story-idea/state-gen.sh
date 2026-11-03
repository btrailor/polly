#!/bin/bash
# Story-idea state-map generator.
# Scans the Loom vault and workspace fallback for story projects,
# focusing on idea/brief.md and world-bible/ population. Emits compact
# JSON to stdout (target: under 4KB).
#
# Environment:
#   CONDUCTOR_WORKSPACE — working directory
#   CONDUCTOR_DOMAIN    — domain id ("story-idea")

set -euo pipefail

LOOM_SCRIPTS="$HOME/.openclaw/workspace/projects/the-loom/scripts"
PYTHON="/Library/Frameworks/Python.framework/Versions/3.11/bin/python3"

# Discover story projects from both vault base and workspace fallback,
# top-level and one level deep (World/Book/ layout).
projects=$($PYTHON -c "
import sys, json
sys.path.insert(0, '${LOOM_SCRIPTS}')
from loom_config import get_stories_base, WORKSPACE_STORIES, _is_project_dir
from pathlib import Path

bases = [get_stories_base()]
if WORKSPACE_STORIES not in bases:
    bases.append(WORKSPACE_STORIES)

projects = []
for base in bases:
    if not base.exists():
        continue
    for d in base.iterdir():
        if not d.is_dir() or d.name.startswith('.'):
            continue
        if _is_project_dir(d):
            projects.append((d.name, str(d)))
        for sub in d.iterdir():
            if not sub.is_dir() or sub.name.startswith('.'):
                continue
            if _is_project_dir(sub):
                projects.append((sub.name, str(sub)))

# Deduplicate by path, keep first
seen = set()
out = []
for name, path in projects:
    if path not in seen:
        seen.add(path)
        out.append((name, path))

print(json.dumps(out))
")

# Build project summaries in Python
project_summaries="[]"
if [ "$(echo "$projects" | "$PYTHON" -c "import json,sys; print(len(json.load(sys.stdin)))")" -gt 0 ]; then
  project_summaries=$(echo "$projects" | "$PYTHON" -c "
import json, re, sys
from pathlib import Path
from datetime import datetime

projects = json.load(sys.stdin)
summaries = []

DOMAIN_NAMES = ['genre','geography','societies','culture','history','myth','religion','magic','technology','collapse','tropes']

for name, proj_path in projects:
    proj_dir = Path(proj_path)
    info = {'slug': name.lower().strip().replace(' ', '-'), 'path': str(proj_dir)}

    # Brief
    brief_path = proj_dir / 'idea' / 'brief.md'
    has_brief = brief_path.exists()
    info['has_brief'] = has_brief
    info['premise'] = ''
    info['title'] = ''
    info['form'] = ''
    info['created'] = ''
    if has_brief:
        try:
            text = brief_path.read_text(encoding='utf-8', errors='replace')
            # frontmatter
            fm = {}
            if text.startswith('---'):
                end = text.find('---', 3)
                if end > 0:
                    for line in text[3:end].strip().split('\\n'):
                        if ':' in line:
                            k, v = line.split(':', 1)
                            fm[k.strip()] = v.strip().strip('\"').strip(\"'\")
            info['title'] = fm.get('title', '')[:80]
            info['form'] = fm.get('form', '')[:20]
            info['created'] = fm.get('created', '')[:10]
            # premise snippet
            m = re.search(r'^## Premise\\s*\\n(.*?)(?=^\\n?## |\\Z)', text, re.S | re.M)
            premise = m.group(1).strip() if m else ''
            info['premise'] = premise[:200]
            # days since idea
            try:
                created_dt = datetime.strptime(fm.get('created', ''), '%Y-%m-%d')
                info['days_since_idea'] = (datetime.now() - created_dt).days
            except Exception:
                info['days_since_idea'] = -1
        except Exception:
            pass
    else:
        info['days_since_idea'] = -1

    # World bible skeleton
    wb_dir = proj_dir / 'world-bible'
    info['has_world_bible'] = wb_dir.is_dir() and (wb_dir / 'world-bible.md').exists()
    info['has_project_json'] = (proj_dir / 'project.json').exists()

    populated = []
    empty = []
    if info['has_world_bible']:
        for dom in DOMAIN_NAMES:
            dom_dir = wb_dir / dom
            if not dom_dir.is_dir():
                empty.append(dom)
                continue
            files = sorted([f for f in dom_dir.glob('*.md') if f.is_file()])
            word_counts = []
            for f in files:
                try:
                    txt = f.read_text(encoding='utf-8', errors='replace')
                    # strip frontmatter for word count
                    if txt.startswith('---'):
                        end = txt.find('---', 3)
                        if end > 0:
                            txt = txt[end+3:]
                    words = len(re.findall(r\"\\w+\", txt))
                    word_counts.append(words)
                except Exception:
                    pass
            if any(w >= 200 for w in word_counts):
                populated.append(dom)
            else:
                empty.append(dom)

    info['world_bible_domains'] = populated
    info['world_bible_domains_empty'] = empty

    # Index current?
    index_path = wb_dir / 'world-bible.md'
    info['has_index'] = index_path.exists()
    info['index_current'] = False
    if info['has_index'] and info['has_world_bible']:
        try:
            index_mtime = index_path.stat().st_mtime
            newest_domain_mtime = 0
            for dom_dir in wb_dir.iterdir():
                if not dom_dir.is_dir():
                    continue
                for f in dom_dir.glob('*.md'):
                    try:
                        mt = f.stat().st_mtime
                        if mt > newest_domain_mtime:
                            newest_domain_mtime = mt
                    except Exception:
                        pass
            info['index_current'] = index_mtime >= newest_domain_mtime
        except Exception:
            pass

    summaries.append(info)

print(json.dumps(summaries, ensure_ascii=False))
")
fi

# Check if Ollama is running
ollama_status="unknown"
if curl -s -o /dev/null -w '%{http_code}' http://localhost:11434/api/tags 2>/dev/null | grep -q 200; then
  ollama_status="running"
else
  ollama_status="stopped"
fi

# Emit state
project_count=$(echo "$project_summaries" | "$PYTHON" -c "import json,sys; print(len(json.load(sys.stdin)))")

cat <<EOF
{
  "domain": "story-idea",
  "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "services": {
    "ollama": "$ollama_status"
  },
  "project_count": $project_count,
  "projects": $project_summaries
}
EOF
