# Conductor Router v1 Evaluation Harness

This directory holds evaluation results for the Syntaxis Conductor Router v1 fine-tuned model.

## Script

- `../eval_conductor_router.py` — the main evaluation harness.

## Quick start

```bash
# List models at the default Ollama endpoint (health check)
python3 eval_conductor_router.py --list-models

# Smoke test on 10 examples
python3 eval_conductor_router.py --sample 10

# Evaluate the default 100-example subset
python3 eval_conductor_router.py

# Evaluate the full 517-example dataset
python3 eval_conductor_router.py --full

# Use the MLX native server instead of Ollama
python3 eval_conductor_router.py --sample 10 --base-url http://127.0.0.1:8889/v1
```

## Metrics

- `action_exact` — predicted `action` equals ground-truth `action`.
- `params_exact` — predicted `params` deeply equal ground-truth `params`.
- `params_subset` — every ground-truth param key/value is present in the prediction.
- `acceptable` — `action_exact` AND `params_subset`.

## Output

Detailed results are written to:

```
~/.openclaw/workspace/projects/syntaxis/finetuning/eval/conductor-router-v1-eval-<timestamp>.jsonl
```

Each line contains:

- `example_index` — index in the original dataset.
- `input_messages` — system + user messages sent to the model.
- `ground_truth` — parsed JSON from the dataset's assistant message.
- `predicted` — parsed JSON from the model response.
- `raw_response` — raw assistant content.
- `scores` — `action_exact`, `params_exact`, `params_subset`, `acceptable`.
- `metadata` — domain, goal, selected_action, etc.
- `duration_seconds` — inference + parsing time.
- `error` — error message if parsing or inference failed.

## Environment variables

- `CONDUCTOR_ROUTER_BASE_URL` — default endpoint.
- `CONDUCTOR_ROUTER_MODEL` — default model name.
