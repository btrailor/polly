# Syntaxis Conductor Router — Finetuning Dataset v1

**Date:** 2026-12-14  
**Dataset:** `~/.openclaw/workspace/projects/syntaxis/finetuning/datasets/conductor-router-v1.jsonl`  
**Generator:** `~/.openclaw/workspace/projects/syntaxis/finetuning/generate_conductor_router_dataset.py`

## Goal

Train a small custom model based on **Qwen3-8B** to act as a **Syntaxis Conductor Router**: given a user goal, a machine-generated domain state map, and a constrained action menu, the model selects the single next action (and required params) to advance the goal.

The model will be fine-tuned with Unsloth and served on Brett Gershon's Mac Studio as an OpenClaw provider.

## What was inspected

- `~/.openclaw/workspace/projects/syntaxis/conductor/conductor.py` — core orchestration loop, prompt builder, action validation, gate executor.
- `~/.openclaw/workspace/projects/syntaxis/conductor/flow_runner.py` — flow-style conductor runner.
- Domain packs under `~/.openclaw/workspace/projects/syntaxis/conductor/domains/`:
  - `loom/` — Loom story writer (8 actions)
  - `aleph/` — Aleph AVR32/Blackfin firmware build tools (7 actions)
  - `norns/` — Norns Lua script tools (3 actions)
  - `story-idea/` — Story-idea capture / world-bible scaffolding (6 actions)
- `domains/syntaxis-pack/` exists but contains **no `manifest.json`**; it was excluded from the dataset.

### Real logs / traces

No usable real session logs, execution traces, or chat logs were found. The dataset is therefore **synthetic**, but it is grounded in the real domain manifests and state-map shapes. Every action id, parameter schema, gate reference, and state-map key matches the live Conductor packs.

## Dataset format

Each line is a standalone JSON object in the **Unsloth chat-completion style**:

```json
{
  "messages": [
    {"role": "system",  "content": "..."},
    {"role": "user",    "content": "..."},
    {"role": "assistant", "content": "{\"action\": ..., \"params\": ..., \"reasoning\": ...}"}
  ],
  "metadata": {
    "domain": "loom",
    "domain_name": "Loom",
    "goal": "generate scene 9 for Quarry",
    "selected_action": "generate_scene",
    "step": 1,
    "synthetic": true,
    "source": "conductor_manifest_grounded",
    "distractor": false
  }
}
```

### System prompt

Mirrors the Conductor `PromptBuilder.system_prompt()`:

- Domain identity and description
- Current state map (machine-generated JSON)
- Goal
- Available actions with params, types, defaults, and gates
- Decision points (if any)
- Orchestration history with gate results
- Rules: one action per response, `done` is valid when the goal is achieved, recover from gate failures, no invented actions

### Assistant content

The assistant is trained to emit **only** a JSON object:

```json
{
  "action": "generate_scene",
  "params": {"project": "quarry", "scene": 9, "words": 2000},
  "reasoning": "Scene 9 is pending in the outline; generate it now."
}
```

Special actions `done` and `help` are included.

## Dataset statistics

| Metric | Value |
|---|---|
| Total examples | 517 |
| Positive SFT examples | 495 |
| Distractor / eval examples | 22 |
| Domains | 4 |

### Positive examples per domain

| Domain | Count |
|---|---|
| loom | 300 |
| story-idea | 117 |
| aleph | 57 |
| norns | 21 |

### Distractor examples

22 plausible-but-wrong selections are included with `metadata.distractor: true`. They are meant for contrastive evaluation / negative sampling, not as SFT labels. They cover common confusions:

- Loom: `search_corpus` vs `list_projects`, `generate_scene` vs `validate_arc`, `revise_scene` vs `revise_quality`, etc.
- Aleph: `build_bees` vs `build_module`, `list_operators` vs `build_bees`, `add_operator` vs `build_bees`, etc.
- Story-idea: `capture_idea` vs `list_ideas`, `scaffold_project` vs `capture_idea`, `build_world_domain` vs `review_world_bible`, etc.
- Norns: `generate_script` vs `validate_script`, `list_projects` vs `validate_script`, etc.

## Mapping to Unsloth SFT / ChatML

Unsloth accepts datasets where each row contains a `messages` list of `{role, content}` dicts. This dataset is already in that format.

For a Qwen3 base with Unsloth, the typical loading pattern will be:

```python
from datasets import load_dataset
from unsloth import FastLanguageModel, is_bfloat16_supported

dataset = load_dataset("json", data_files="/Users/brettgershon/.openclaw/workspace/projects/syntaxis/finetuning/datasets/conductor-router-v1.jsonl", split="train")

# Qwen3-8B with Unsloth
model, tokenizer = FastLanguageModel.from_pretrained(
    model_name="unsloth/Qwen3-8B",
    max_seq_length=4096,
    dtype=None,
    load_in_4bit=False,
)

model = FastLanguageModel.get_peft_model(
    model,
    r=16,
    target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
    lora_alpha=16,
    lora_dropout=0,
    bias="none",
    use_gradient_checkpointing="unsloth",
    random_state=3407,
)

trainer = SFTTrainer(
    model=model,
    tokenizer=tokenizer,
    train_dataset=dataset,
    dataset_text_field="messages",
    max_seq_length=4096,
    ...
)
```

The model is expected to learn:
1. Follow the system prompt's constrained action menu.
2. Map natural-language goals to the correct action id.
3. Fill params according to the declared schema.
4. Choose `done` when the goal is already satisfied by history.
5. Prefer recovery/retry when gate failures appear in history.

## Synthetic sourcing note

Examples were generated by `generate_conductor_router_dataset.py`, which reads each domain's `manifest.json` directly and uses its `actions`, `params`, `gates`, and `decision_points` to build prompts and labels. State maps are hand-shaped but use the same keys and structures produced by the real `state-gen.sh` scripts. No actual inference traces were used.

## Next training step

1. Start the Unsloth SFT run on `Qwen3-8B` using the dataset above. Recommended first run:
   - LoRA r=16, alpha=16, no dropout, target all linear layers
   - max_seq_length=4096
   - 3–5 epochs, eval split from the 22 distractors plus a held-out 10% of positives
   - Train on `messages`, instruction-tuned style (assistant only)
2. Export the adapter / merged model.
3. Serve via Unsloth on the Mac Studio (`http://127.0.0.1:8888/v1` or a dedicated port).
4. Register the endpoint as an OpenClaw provider and validate against live Conductor goals.

## Files

- Dataset: `~/.openclaw/workspace/projects/syntaxis/finetuning/datasets/conductor-router-v1.jsonl`
- Generator: `~/.openclaw/workspace/projects/syntaxis/finetuning/generate_conductor_router_dataset.py`
- This note: `~/.openclaw/workspace/projects/syntaxis/finetuning/notes/conductor-router-v1.md`
