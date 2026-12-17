#!/usr/bin/env python3
"""
Test the served Conductor Router model with a realistic conductor-style prompt
that matches the training distribution.
"""
import json
import sys
import urllib.request

URL = "http://127.0.0.1:8888/v1/chat/completions"

SYSTEM_PROMPT = """You are an orchestration agent. You orchestrate a multi-step pipeline by selecting actions from a fixed action menu.

## DOMAIN: loom

The Loom creative writing pipeline. Generate scenes, validate story continuity, review story state, and manage craft lessons.

## CURRENT STATE

{
  "domain": "loom",
  "services": {
    "loom_api": "running",
    "muse_glimmer": "running",
    "ollama": "running"
  },
  "project_count": 8,
  "projects": [
    {
      "slug": "foldback",
      "path": "/Volumes/polly-workspace/vault/Projects/The Loom/Stories/Fold Back",
      "scene_count": 4,
      "drafted": 4,
      "final": 1,
      "outline_scenes": 6,
      "pending_scenes": ["5", "6"]
    }
  ]
}

## GOAL

run continuity checks on Fold Back

## AVAILABLE ACTIONS

You must respond with a single JSON object selecting one action. No prose, no explanation outside the JSON.

Action selection format (respond with ONLY this):
```json
{
  "action": "<action_id>",
  "params": {},
  "reasoning": "one sentence explaining why this action is next"
}
```

Special actions:
- {"action": "done"} — when THE GOAL has been achieved.
- {"action": "help"} — if you are unsure what to do next.

### Actions

- **review_state**: Get current story state — characters, settings, outline, scene statuses, arc progress, world bible summary.
  Params: project (required), scene (optional)
- **generate_scene**: Generate a scene draft for a story project.
  Params: project (required), scene (required), words (optional, default 2000)
- **validate_arc**: Check scene continuity — numbering, POV consistency, settings, arc coverage, word counts, outline sync.
  Params: project (required)
- **search_corpus**: Search the Loom ebook corpus for passages.
  Params: query (required), top_k (optional, default 5)
- **list_projects**: List all story project slugs.
  Params: none
- **revise_quality**: Run a two-pass revision pipeline across all scenes.
  Params: project (required), pass (optional), skip_scenes (optional)
- **revise_scene**: Revise an existing scene with feedback.
  Params: project (required), scene (required), feedback (required), words (optional)
- **done**: Terminal action. Params: none

## ORCHESTRATION HISTORY

(no actions taken yet)
"""

def main():
    payload = {
        "model": "conductor-router-v1",
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": "Step 1. Select the next action to achieve: run continuity checks on Fold Back"}
        ],
        "temperature": 0.0,
        "max_tokens": 256
    }
    req = urllib.request.Request(
        URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            print(json.dumps(body, indent=2))
            if "choices" in body and body["choices"]:
                content = body["choices"][0].get("message", {}).get("content", "")
                print("\n--- parsed assistant content ---")
                print(content)
            return 0
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())
