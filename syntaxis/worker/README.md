# Syntaxis Worker v1

A general-purpose Syntaxis Worker fine-tuned from `unsloth/Qwen4-35B-A3B-MLX-4bit` to perform generation tasks for the Loom, Aleph, Norns, and story-idea Conductor domains.

## Directory layout

```
~/.openclaw/workspace/projects/syntaxis/worker/
  datasets/
    raw/                    # per-domain synthetic golden examples
    train/
      syntaxis-worker-v1.jsonl
    eval/                   # eval results JSONL
  tools/                    # dataset generators and helpers
  notes/                    # scratch notes and results
  models/                   # local SSD cache of final GGUF
  config/                   # MLX LoRA config and Ollama Modelfile templates
  retrain_worker.sh         # full training pipeline
  eval_worker.py            # lightweight eval harness
```

NAS durable tree:

```
/Volumes/polly-workspace/models/syntaxis/syntaxis-worker-v1/
  base/
  adapter/
  fused/
  gguf/
  ollama/
  config/
  working/
  logs/
  datasets/
```

## Dataset schema

Each training example is a chat-style JSON object:

```json
{
  "messages": [
    {"role": "system", "content": "..."},
    {"role": "user", "content": "..."},
    {"role": "assistant", "content": "..."}
  ],
  "metadata": {
    "domain": "loom|aleph|norns|story-idea",
    "task": "generate_scene|revise_scene|...",
    "source": "golden|synthetic|human_edited",
    "project": "optional project slug",
    "id": "unique example id"
  }
}
```

## Quick commands

Generate per-domain examples and combine:

```bash
cd ~/.openclaw/workspace/projects/syntaxis/worker
python3 tools/generate_loom_examples.py --count 60 --out datasets/raw/loom.jsonl
python3 tools/generate_aleph_examples.py --count 55 --out datasets/raw/aleph.jsonl
python3 tools/generate_norns_examples.py --count 55 --out datasets/raw/norns.jsonl
python3 tools/generate_story_idea_examples.py --count 55 --out datasets/raw/story-idea.jsonl
python3 tools/combine_worker_dataset.py
python3 tools/validate_worker_dataset.py datasets/train/syntaxis-worker-v1.jsonl
```

Dry-run the training pipeline:

```bash
./retrain_worker.sh --version v1 --dataset datasets/train/syntaxis-worker-v1.jsonl --dry-run
```

Evaluate a served model:

```bash
python3 eval_worker.py --sample 8 --model syntaxis-worker-v1:latest
```
