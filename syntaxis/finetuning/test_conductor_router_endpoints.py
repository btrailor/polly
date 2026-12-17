#!/usr/bin/env python3
"""
Test both the launchd MLX endpoint and the Ollama endpoint for the Conductor Router model.
Uses a realistic conductor-style prompt that matches the training distribution.
"""
import json
import sys
import urllib.request

MLX_URL = "http://127.0.0.1:8889/v1/chat/completions"
OLLAMA_URL = "http://127.0.0.1:11434/v1/chat/completions"
MLX_MODEL = "/Users/brettgershon/mnt/polly-workspace/models/syntaxis/conductor-router-v1/fused"
OLLAMA_MODEL = "conductor-router-v1"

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
      "path": "/Users/brettgershon/mnt/polly-workspace/vault/Projects/The Loom/Stories/Fold Back",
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

USER_PROMPT = "Step 1. Select the next action to achieve: run continuity checks on Fold Back"


def test_endpoint(url, model, timeout=180):
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": USER_PROMPT},
        ],
        "temperature": 0.0,
        "max_tokens": 256,
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            content = (
                body.get("choices", [{}])[0]
                .get("message", {})
                .get("content", "")
            )
            return {"status": "ok", "response": body, "content": content}
    except Exception as e:
        return {"status": "error", "error": str(e)}


def main():
    results = {}
    print("Testing MLX launchd endpoint...")
    results["mlx"] = test_endpoint(MLX_URL, MLX_MODEL, timeout=300)
    print(json.dumps(results["mlx"], indent=2))

    print("\nTesting Ollama endpoint...")
    results["ollama"] = test_endpoint(OLLAMA_URL, OLLAMA_MODEL, timeout=300)
    print(json.dumps(results["ollama"], indent=2))

    out_path = "/tmp/conductor-router-endpoints-test.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(f"\nResults written to {out_path}")

    if results["mlx"]["status"] != "ok":
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
