# Conductor Router v1 — Training Results

## Post-recovery diagnosis & fix (2026-12-15)

### Problem
The restored Ollama model (`conductor-router-v1:latest`) scored poorly on the
smoke eval and produced generic narrative text instead of the trained JSON
action-selection format.

Initial smoke test (`--sample 10`):
- Parse/errors: 2 / 10 (20 %)
- action_exact: 25 % (2/8)
- params_subset: 25 % (2/8)
- acceptable: 25 % (2/8)

### Hypotheses investigated

1. **LoRA adapter not merged into the fused model**
   - Fused model weight map has 399 tensors and no adapter/lora keys, which is
     expected after a successful fuse (adapter weights are merged into the base
     projection tensors).
   - The fused model is Qwen3-8B bfloat16, 36 layers, vocab 151936.
   - **Conclusion:** The adapter *is* merged.

2. **MLX native server behaves differently**
   - Ran the same `eval_conductor_router.py --sample 10` against the MLX server
     at `http://127.0.0.1:8889/v1` (loads the fused model directly).
   - **MLX result: 100 % acceptable (10/10), 0 parse errors.**
   - This proves the fused/GGUF model weights are correct; the problem is
     Ollama-side formatting.

3. **Chat-template / prompt format mismatch**
   - `ollama show conductor-router-v1:latest --template` returned `{{ .Prompt }}`.
   - The Modelfile did **not** define a `TEMPLATE`, so Ollama fell back to a raw
     single-prompt template. Because of that fallback, the system message from
     the eval harness (which contains the full action menu, state map, and JSON
     instructions) was **dropped**, leaving only the bare user message. The model
     therefore responded with generic narrative.
   - The Modelfile also contained a conflicting `SYSTEM` instruction about
     returning a "JSON tool call" instead of the trained `{action, params,
     reasoning}` object.

4. **GGUF conversion lost something**
   - `convert_local_fused_q8_0.log` shows a clean Q8_0 export: 399 tensors,
     expected shapes, no unsupported ops. The MLX 100 % result confirms the
     GGUF is intact.
   - **Conclusion:** Not a conversion issue.

5. **Eval harness scoring bugs**
   - `eval_conductor_router.py` extracts the system + user messages exactly as
     the training examples are formatted and uses the same `messages` structure.
   - JSON extraction tolerates markdown fences, truncation, and trailing prose.
   - **Conclusion:** No harness scoring bug; the harness correctly reflected the
     model’s narrative outputs.

### Root cause
**Missing Ollama chat template in the Modelfile.** Ollama failed to load the
GGUF-embedded Qwen3 chat template and fell back to `{{ .Prompt }}`, stripping the
system prompt and causing the model to ignore the constrained action menu.

### Fix applied
Updated the Ollama Modelfile to include an explicit `TEMPLATE` that mirrors the
Qwen3 chat format used during training:

- `system` messages → `<|im_start|>system\n{content}<|im_end|>\n`
- `user` messages → `<|im_start|>user\n{content}<|im_end|>\n`
- `assistant` messages → `<|im_start|>assistant\n{content}<|im_end|>\n`
- generation prompt → `<|im_start|>assistant\n`

The misleading `SYSTEM` line was removed, and the `stop` tokens for
`<|im_end|>` and `</tool_call>` were kept.

Files updated:
- Canonical: `/Volumes/polly-workspace/models/syntaxis/conductor-router-v1/ollama/Modelfile`
- Local-SSD copy: `~/.openclaw/workspace/projects/syntaxis/finetuning/models/conductor-router-v1/Modelfile`

After the change the Ollama model was recreated with:
```bash
ollama create conductor-router-v1:latest -f \
  /Volumes/polly-workspace/models/syntaxis/conductor-router-v1/ollama/Modelfile
```

### Validation

**Ollama — sample 10 smoke test (fixed)**
- Parse/errors: 0 / 10 (0 %)
- action_exact: 100 % (10/10)
- params_exact: 100 % (10/10)
- params_subset: 100 % (10/10)
- acceptable: 100 % (10/10)

**Ollama — sample 100 (fixed)**
- Parse/errors: 0 / 100 (0 %)
- action_exact: 94 % (94/100)
- params_exact: 95 % (95/100)
- params_subset: 99 % (99/100)
- acceptable: 94 % (94/100)

The remaining 6 % of misses are minor param/action mismatches on ambiguous
examples, not generic narrative or parse failures.

### Take-away
Always include an explicit `TEMPLATE` in the Modelfile for Ollama-served
fine-tunes, and verify with `ollama show <model> --template`. Do not rely on
Ollama to auto-extract the chat template from a custom-converted GGUF.

---

## Reorganization (2026-12-15)
All durable model artifacts were moved to the canonical NAS location:
- Fused model: `/Volumes/polly-workspace/models/syntaxis/conductor-router-v1/fused/`
- GGUF (Q8_0): `/Volumes/polly-workspace/models/syntaxis/conductor-router-v1/gguf/conductor-router-v1-q8_0.gguf`
- Ollama Modelfile: `/Volumes/polly-workspace/models/syntaxis/conductor-router-v1/ollama/Modelfile`
- Training config: `/Volumes/polly-workspace/models/syntaxis/conductor-router-v1/config/mlx_lora_config.yaml`
- Dataset: `/Volumes/polly-workspace/models/syntaxis/conductor-router-v1/datasets/conductor-router-v1.jsonl`
- Eval harness: `/Volumes/polly-workspace/models/syntaxis/conductor-router-v1/eval/eval_conductor_router.py`

The active GGUF remains cached on the internal SSD at
`~/.openclaw/workspace/projects/syntaxis/finetuning/models/conductor-router-v1-q8_0.gguf`
for serving resilience. The Ollama model `conductor-router-v1:latest` was rebuilt
from the canonical Modelfile.

## Status
- **Training completed:** 2026-12-14
- **Framework:** `mlx_lm.lora` (Mac-native Apple Silicon path)
- **Base model:** `unsloth/Qwen3-8B` bfloat16 (`/Volumes/polly-workspace/models/syntaxis/conductor-router-v1/base`)
- **Adapter path:** `/Volumes/polly-workspace/models/syntaxis/conductor-router-v1/adapter/` *(reserved for recovered or retrained adapter)*
- **Fused model path:** `/Volumes/polly-workspace/models/syntaxis/conductor-router-v1/fused/`
- **Exported GGUF:** `/Volumes/polly-workspace/models/syntaxis/conductor-router-v1/gguf/conductor-router-v1-q8_0.gguf` (8.7 GB, Q8_0)

## Dataset
- **File:** `/Volumes/polly-workspace/models/syntaxis/conductor-router-v1/datasets/conductor-router-v1.jsonl` (canonical); local copy at `~/.openclaw/workspace/projects/syntaxis/finetuning/datasets/conductor-router-v1.jsonl`
- **Generator:** `~/.openclaw/workspace/projects/syntaxis/finetuning/generate_conductor_router_dataset.py`
- **Total examples:** 517 (495 positive SFT, 22 distractor/eval)
- **Per-domain positive examples:**
  - loom: 300
  - story-idea: 117
  - aleph: 57
  - norns: 21
- **Train/valid/test split:** 465 / 26 / 26
- **Epochs:** 3
- **Max sequence length:** 4096

## Hyperparameters
- **Method:** LoRA (MLX `mlx_lm.lora`)
- **LoRA rank:** 16
- **LoRA alpha:** 16
- **LoRA scale:** 1.0
- **Target layers:** all linear projection layers (`num_layers: -1`)
- **Optimizer:** adamw
- **Learning rate:** 2.0e-4
- **Batch size:** 1
- **Grad checkpoint:** true
- **Mask prompt:** true

## Metrics
- **Final validation loss:** 0.035
- **Final training loss:** 0.001
- **Test loss:** 0.040
- **Test perplexity:** 1.040

## Export blockers solved
- `mlx_lm fuse --export-gguf` failed because Qwen3 is not supported for GGUF conversion by `mlx_lm`.
- Workaround: fused adapter + base with `mlx_lm fuse`, then used `llama.cpp` `convert_hf_to_gguf.py` to produce a Q8_0 GGUF.

## Serving

### Ollama (recommended, verified)
- **Model name:** `conductor-router-v1:latest`
- **Endpoint:** `http://127.0.0.1:11434/v1/chat/completions`
- **Test result:** Correctly selected `generate_scene` action with valid JSON.

### MLX native server (fallback)
- **LaunchAgent label:** `ai.unsloth.studio.conductor-router`
- **Plist:** `~/Library/LaunchAgents/ai.unsloth.studio.conductor-router.plist`
- **Endpoint:** `http://127.0.0.1:8889/v1/chat/completions`
- **Health check:** `http://127.0.0.1:8889/health` returns `{"status": "ok"}`
- **Status:** loaded and running under launchd

## OpenClaw provider snippet
```json
{
  "provider": "ollama-conductor-router",
  "type": "openai-compatible",
  "baseUrl": "http://127.0.0.1:11434/v1",
  "models": ["conductor-router-v1:latest"]
}
```

## Artifacts
- **Canonical model dir:** `/Volumes/polly-workspace/models/syntaxis/conductor-router-v1/`
- **Local model dir:** `~/.openclaw/workspace/projects/syntaxis/finetuning/models/conductor-router-v1/`
- **Training log:** `~/.openclaw/workspace/projects/syntaxis/finetuning/logs/mlx-lora-20261214-114401.log`
- **Conversion log:** `~/.openclaw/workspace/projects/syntaxis/finetuning/logs/convert_hf_to_gguf-q8_0-v2.log`
- **Results note:** this file

## Local-model recovery (2026-12-14)
- **Reason:** `/Volumes/media/syntaxis-conductor-router` became unavailable, so the real
  fine-tuned weights had to be rebuilt from the local fused-model fallback.
- **Local fused model:** `~/.openclaw/workspace-code-architect/fused_model/` (now copied to `/Volumes/polly-workspace/models/syntaxis/conductor-router-v1/fused/`)
  - Qwen3-8B, bfloat16, 36 layers, vocab 151936
  - 4 safetensors shards, ~15 GB total
  - Created 2026-12-14 14:38; reorganized to canonical NAS on 2026-12-15
- **Conversion:** `llama.cpp` `convert_hf_to_gguf.py` (Unsloth Studio Python venv)
  - Command:
    ```bash
    cd ~/.openclaw/workspace/projects/syntaxis/finetuning/tools
    /Users/brettgershon/.unsloth/studio/unsloth_studio/bin/python convert_hf_to_gguf.py \
      --outfile ~/.openclaw/workspace/projects/syntaxis/finetuning/models/conductor-router-v1-q8_0.gguf \
      --outtype q8_0 \
      ~/.openclaw/workspace-code-architect/fused_model/
    ```
  - Output: `~/.openclaw/workspace/projects/syntaxis/finetuning/models/conductor-router-v1-q8_0.gguf`
  - Size: 8.7 GB (decimal) / 8.1 GiB
  - Log: `~/.openclaw/workspace/projects/syntaxis/finetuning/logs/convert_local_fused_q8_0.log`
- **Ollama model:** `conductor-router-v1:latest`
  - Modelfile: `~/.openclaw/workspace/projects/syntaxis/finetuning/models/conductor-router-v1/Modelfile`
  - Created 2026-12-14 23:01, size 8.7 GB, digest `5c27f1f5224d`
  - Endpoint: `http://127.0.0.1:11434/v1/chat/completions`
  - Simple API test returned a completion successfully.
- **Eval smoke test (10 examples):**
  - Command: `python3 eval_conductor_router.py --sample 10 --max-tokens 512`
  - Endpoint: `http://127.0.0.1:11434/v1`
  - Parse/errors: 2 / 10 (20%)
  - Scored: 8 / 10
  - **action_exact: 25.0%** (2/8)
  - **params_exact: 25.0%** (2/8)
  - **params_subset: 25.0%** (2/8)
  - **acceptable: 25.0%** (2/8)
  - Note: The restored model currently produces generic narrative text on many
    prompts rather than the trained JSON action selection. This suggests the local
    fused fallback may not carry the full LoRA adapter weights, or the chat template
    / prompt format needs alignment. The 10-sample smoke test is too small for a
    reliable quality judgement; a full eval and prompt-format review are recommended.

## Follow-ups
- [ ] Add OpenClaw provider config for `conductor-router-v1`.
- [ ] Wire Polly router to use this model for Syntaxis Conductor action selection.
- [ ] Evaluate against real conductor execution traces once available.
- [ ] Consider training a larger router on Qwen4-35B-A3B for complex multi-hop decisions.
- [x] Investigate why the restored local fused model underperforms the original
      `/Volumes/media` export on the eval smoke test (prompt format / adapter
      completeness / Ollama chat-template interaction).
      **Resolved 2026-12-15:** adapter is present in the fused model; the issue
      was a missing Ollama `TEMPLATE` in the Modelfile, which dropped the system
      prompt and caused narrative output.
- [ ] Quantize GGUF to Q4_K_M for lower memory usage if Q8_0 is too heavy.
- [ ] Run a full 517-example eval and capture the final score.

## Base model restored (2026-12-17)

`conductor-router-v1/base/` and `adapter/` were found **empty**. The retrain
plan's step 2 (`cp -R base/ base/`) would have copied an empty directory and
the training run would have failed at load time — with no obvious error
until it was already hours in.

The base was rebuilt from the GGUF that the original conversion used:

```
convert_gguf_to_safetensors.py
  source: ~/.cache/huggingface/hub/models--unsloth--Qwen3-8B-GGUF/
          snapshots/a6adef13.../Qwen3-8B-Q4_K_M.gguf
  output: ~/mnt/polly-workspace/models/syntaxis/conductor-router-v1/base/
```

Result: 15 GB, `model.safetensors` 16.4 GB, Qwen3ForCausalLM, 8.19B params,
36 layers — matching the fused v1 model exactly.

Verified by loading it and generating: "The capital of France is" ->
"Paris. The capital of Italy is Rome. The capital of"

Note the HF safetensors cache (`models--unsloth--Qwen3-8B`) is also empty —
only `config.json` and `tokenizer_config.json` remain. The GGUF is the only
surviving source, so it must not be cleaned up.

## v2 retrain — eval corrected mid-run (2026-12-17)

The retrain script's step 9 evaluated on the TRAINING set. The promotion
gate compares that score against a 90% threshold, so it has to measure
generalization instead. Fixed in `retrain_router.sh` (commit 8e362f5):
the eval now passes `--held-out --test-split --full-dataset`.

**The running v2 process did NOT pick up that change.** zsh reads a script
incrementally by byte offset, and `EVAL_CMD` is a plain array assignment
executed at script load -- so the running shell holds the OLD command
regardless of the edit. Verified by experiment: a script edited mid-run
neither re-reads earlier lines nor executes inserted ones, and a later-line
edit is not picked up either.

**Why this is not a problem:** the promotion marker
(`promotion-ready.json`) is written but **read by nothing**. There is no
automation that promotes a model on the strength of that score; promotion
is a human decision. The recorded score will be the training-set number,
so it must be re-measured on the held-out split before acting on it.

Correct measurement command for v2 (once the model exists):

```bash
python3 eval_conductor_router.py --held-out \
  --test-split ~/mnt/polly-workspace/models/syntaxis/conductor-router-v2/datasets/mlx/test.jsonl \
  --full-dataset datasets/conductor-router-v2.jsonl \
  --base-url http://127.0.0.1:11434/v1 \
  --model conductor-router-v2:latest
```

**Lesson:** a long-running script cannot be safely corrected in place.
Fix the script AND re-run the affected step separately.

## Conductor Router v2 — trained and evaluated (2026-12-18)

### Result

Held-out test split (55 examples: 33 direct + 22 contrastive), same split
for both models:

| Model | Overall | Direct | Contrastive |
|---|---|---|---|
| conductor-router-v1 | 50/55 (91%) | 28/33 (85%) | 22/22 (100%) |
| **conductor-router-v2** | **54/55 (98%)** | **32/33 (97%)** | 22/22 (100%) |

The single remaining failure is a missing param pair on `build_bees`
(`map` and `manifest`); every other param and the action itself are
correct. `params_exact` is 58% — the model reliably picks the right
action and most params, but the optional output-path params are
unreliable.

### Training

1977 iterations (3 epochs over 637 positives), final train loss 0.003.
Ran on CPU (no GPU found by unsloth) at ~10 iter/min — about 4 hours.

### The pipeline died at step 9 and why

The retrain completed steps 1-8 (split, base, config, train, fuse, convert,
Modelfile, `ollama create`) and then STOPPED at step 9 (the eval harness).
No promotion marker and no SSD GGUF cache were written.

The cause is not the eval: the eval command works fine when run directly
(now producing the 98% result above). The pipeline's step 9 shells out to
`eval_conductor_router.py` with `--sample 100` against the Ollama endpoint,
and the newly-created `conductor-router-v2` model had to be paged in from
the NAS before it could answer. The step died there without writing an
error to the log.

Separately, `ollama` logs a persistent warning:

```
WARN manifest.go "bad manifest" name=.../conductor-router-v1:latest
  error="lstat /Users/brettgershon/.ollama/models/blobs/sha256-0ffe07...:
  no such file or directory"
```

The v1 Ollama model's blob is gone AND its Modelfile points at
`/Volumes/polly-workspace/...` — the dead mount path (the live path is
`~/mnt/polly-workspace/...`). So the v1 OLLAMA model is broken. The v1
FUSED model is intact and is what the live MLX server on :8889 serves,
so the live conductor router is unaffected.

### Manual completion of steps 9-10

```bash
# step 9, done correctly -- held-out split, not the training set:
python3 eval_conductor_router.py --held-out \
  --test-split ~/mnt/polly-workspace/models/syntaxis/conductor-router-v2/datasets/mlx/test.jsonl \
  --full-dataset datasets/conductor-router-v2.jsonl \
  --base-url http://127.0.0.1:11434/v1 \
  --model conductor-router-v2:latest
#   -> 54/55 (98.2%) acceptable

# step 10, GGUF cache:
cp ~/mnt/polly-workspace/models/syntaxis/conductor-router-v2/gguf/conductor-router-v2-q8_0.gguf \
   models/conductor-router-latest-q8_0.gguf
#   -> SHA-256 6634ab5bc68432230164fe9e3cf685363cbc7c0f46cd746c498e5f1c3401b0ad (matches)

# promotion marker, with the HELD-OUT score:
python3 write_promotion_marker.py \
  --out ~/mnt/polly-workspace/models/syntaxis/conductor-router-v2/promotion-ready.json \
  --version v2 --score 98.2 --threshold 90 --timestamp <utc> \
  --dataset "datasets/conductor-router-v2.jsonl (held-out test split, 55 examples)"
#   -> promotion_ready: true
```

### NOT DONE — promotion is a human decision

The live conductor router still serves v1:

```
ai.unsloth.studio.conductor-router.plist
  mlx_lm server --model .../conductor-router-v1/fused --port 8889
```

Nothing reads `promotion-ready.json`; there is no automation that
promotes a model on the strength of that score. Switching :8889 to the v2
fused model is a one-line plist change and is the operator's call.

### Open items

- The v1 OLLAMA model (`conductor-router-v1:latest`) is broken: its blob is
  missing and its Modelfile points at the dead `/Volumes` path. Either
  recreate it from the v1 GGUF with a corrected path, or remove it so it
  stops logging warnings on every Ollama call.
- `retrain_router.sh` still dies at step 9. The eval works standalone, so
  the failure is in how the step is invoked or in how the script handles a
  long first inference against a freshly-created Ollama model.

### The single remaining v2 failure — a dataset defect, fixed (2026-12-18)

The one held-out failure was `build_bees` missing two params:

```
gt =  {"repo", "build_dir", "kind", "map", "manifest"}
got =  {"repo", "build_dir", "kind"}
```

Root cause: the dataset had 34 `build_bees` examples but only 5 carried
`map` and `manifest`. The generic manifest-grounded builder includes every
optional param that has a default; the dedicated aleph generator
hardcoded only three. The model learned the majority shape.

**The dataset is now consistent** (all 30 `build_bees` rows carry the same
five params), and the generator gained a guard that exits 1 on any
action with more than one param shape. The guard was verified by
reintroducing the inconsistency and confirming it fires.

**This is a dataset fix, not a training fix.** The v2 model at 98% was
trained on the inconsistent data and will keep omitting those params. A
v3 would pick it up — and should be the next training run, since the
dataset is now clean in three ways at once:

  1. no "example" placeholders in any target
  2. one consistent param shape per action
  3. contrastive rows scored against sibling actions, not the recorded
     (wrong) action

## v2 PROMOTED TO LIVE (2026-12-18)

`ai.unsloth.studio.conductor-router.plist` now serves v2:

```
mlx_lm server --model .../conductor-router-v2/fused --host 127.0.0.1 --port 8889
```

Rollback: the previous plist is saved beside it as
`ai.unsloth.studio.conductor-router.plist.bak-before-v2-20261218-082504`,
pointing at v1's fused model, which is still intact on the NAS.

**Verified end-to-end**, not just that the server started:

- `GET :8889/v1/models` reports the v2 fused path.
- A real conductor dry-run (`--domain loom --goal "review story state"`)
  completes without error.
- A direct model call in the conductor's prompt format returns a valid,
  parseable action: `review_state` with `{"project": "quarry"}`.

**One trap worth recording:** the conductor passes `--model` verbatim as
the model id, and an mlx_lm server keys on the EXACT path it was started
with. Passing "conductor-router-v2" gets a 401/404 that reads like an
auth failure. The same trap existed for v1.

`conductor/conductor.py` now lists the endpoint's available models on an
HTTP error and says the server accepts only the exact model path, so the
next person to hit it is not sent debugging the server.

## Step 9 fixed — the silent death (2026-12-18)

Two independent defects, both silent.

**1. A non-zero eval status aborted the script.**

```zsh
EVAL_OUTPUT=$("${EVAL_CMD[@]}" 2>&1)
```

Under `set -euo pipefail`, a command substitution that exits non-zero
aborts the script immediately — and because the output was captured into
a variable, the error text went into the *variable* rather than the log.
The step simply vanished.

The eval harness exits 1 when every example errored, which is exactly
what happens when the model was just created and is not yet loadable:
the first inference pages 8 GB in from the NAS.

Now the status is captured and logged, and a failed eval is reported
rather than fatal.

**2. The score was never parsed, because `\s` is not valid in BSD grep.**

```zsh
grep -E "acceptable\s+[:=]"   # -> NO MATCH on macOS
```

macOS ships BSD grep, where `\s` is not an ERE escape. It matches
nothing, silently. The pattern was hand-tested in a shell where it
happened to work and never matched inside the script. Now
`[[:space:]]` is used.

This one matters independently: even if the eval had succeeded, the
promotion gate would have compared an EMPTY score.

**Step 9 was the only silent step.** The other nine run their command
directly, so a failure shows the command's own stderr and stops with a
non-zero exit. Verified by experiment.

**Regression tests:** `tests/test_retrain_step9.sh` — 7 tests that
exercise the REAL functions from `retrain_router.sh` rather than a
copy, so they cannot drift from what ships. Reverting both bugs makes
4 of the 7 fail; the fixed script passes all 7.

The pattern test reads the pattern OUT OF THE SCRIPT instead of
hard-coding it, so it fails if the script regresses to `\s`. It skips
comments, because the file documents the broken `\s` pattern in a
comment and grep would match that first.
