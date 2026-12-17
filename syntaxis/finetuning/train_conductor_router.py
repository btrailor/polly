#!/usr/bin/env python3
"""
Unsloth SFT training script for the Syntaxis Conductor Router model.

Runs QLoRA-style SFT on top of the local cached unsloth/Qwen3-8B-GGUF Q4_K_M
weights using Unsloth's PyTorch/CPU backend (the only Unsloth backend on
Apple Silicon that can fine-tune a GGUF checkpoint).  The base weights are
de-quantized to 16-bit at load and kept frozen; only LoRA adapters are trained.
"""

# Canonical NAS artifact tree for durable model storage:
#   base/      : /Volumes/polly-workspace/models/syntaxis/conductor-router-v1/base
#   adapter/   : /Volumes/polly-workspace/models/syntaxis/conductor-router-v1/adapter
#   fused/     : /Volumes/polly-workspace/models/syntaxis/conductor-router-v1/fused
#   gguf/      : /Volumes/polly-workspace/models/syntaxis/conductor-router-v1/gguf
#   ollama/    : /Volumes/polly-workspace/models/syntaxis/conductor-router-v1/ollama
#   config/    : /Volumes/polly-workspace/models/syntaxis/conductor-router-v1/config
#   eval/      : /Volumes/polly-workspace/models/syntaxis/conductor-router-v1/eval
#   datasets/  : /Volumes/polly-workspace/models/syntaxis/conductor-router-v1/datasets
# Local working cache:
#   project_root : ~/.openclaw/workspace/projects/syntaxis/finetuning

import os
import sys
import json
import time
import logging
from pathlib import Path

# Force Unsloth to use the PyTorch code path and CPU fallback on Apple Silicon.
# Without this, macOS arm64 picks the MLX backend, which cannot load GGUF files.
os.environ.setdefault("UNSLOTH_FORCE_GPU_PATH", "1")
os.environ.setdefault("UNSLOTH_FORCE_CPU", "1")

# PEFT 0.18.1 imports torchao.quantization.LinearActivationQuantizedTensor,
# but torchao 0.18.0 removed that symbol.  The CPU-loaded weights are plain
# bf16 Parameters, so the torchao LoRA dispatcher is not actually needed.
# Provide a stub so get_peft_model() can fall through to the normal LoRA path.
import torchao.quantization as _tao_q
if not hasattr(_tao_q, "LinearActivationQuantizedTensor"):
    class _LinearActivationQuantizedTensor:
        pass
    _tao_q.LinearActivationQuantizedTensor = _LinearActivationQuantizedTensor

import unsloth
from unsloth import FastLanguageModel
from datasets import load_dataset
from trl import SFTTrainer
from transformers import TrainingArguments


def setup_logging(log_file: Path) -> None:
    log_file.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[
            logging.FileHandler(log_file, mode="a"),
            logging.StreamHandler(sys.stdout),
        ],
    )


def main() -> None:
    timestamp = time.strftime("%Y%m%d-%H%M%S")
    project_root = Path("~/.openclaw/workspace/projects/syntaxis/finetuning").expanduser()
    canonical_model_root = Path("/Volumes/polly-workspace/models/syntaxis/conductor-router-v1")
    canonical_model_root.mkdir(parents=True, exist_ok=True)
    dataset_path = canonical_model_root / "datasets" / "conductor-router-v1.jsonl"
    output_dir = canonical_model_root / "working"
    output_dir.mkdir(parents=True, exist_ok=True)
    log_dir = project_root / "logs"
    log_file = log_dir / f"train-conductor-router-{timestamp}.log"
    setup_logging(log_file)

    max_seq_length = 4096
    lora_r = 16
    lora_alpha = 16
    num_epochs = 3
    learning_rate = 2e-4
    random_seed = 3407

    gguf_snapshot = Path(
        "~/.cache/huggingface/hub/models--unsloth--Qwen3-8B-GGUF/"
        "snapshots/a6adef130ffb23ddaf1a62fec9dced968c9bc482"
    ).expanduser()
    gguf_file = "Qwen3-8B-Q4_K_M.gguf"

    logging.info("=" * 60)
    logging.info("Syntaxis Conductor Router SFT training start")
    logging.info("Project root : %s", project_root)
    logging.info("Dataset      : %s", dataset_path)
    logging.info("Output dir   : %s", output_dir)
    logging.info("Log file     : %s", log_file)
    logging.info("Max seq len  : %d", max_seq_length)
    logging.info("LoRA r/alpha : %d / %d", lora_r, lora_alpha)
    logging.info("Epochs       : %d", num_epochs)
    logging.info("Learning rate: %g", learning_rate)
    logging.info("Backend      : Unsloth PyTorch CPU (GGUF dequantized)")
    logging.info("=" * 60)

    logging.info("Loading base GGUF model from %s/%s", gguf_snapshot, gguf_file)
    model, tokenizer = FastLanguageModel.from_pretrained(
        model_name=str(gguf_snapshot),
        gguf_file=gguf_file,
        max_seq_length=max_seq_length,
        dtype=None,
        load_in_4bit=False,
    )
    logging.info("Base model loaded: %s", model.__class__.__name__)

    logging.info("Applying LoRA to all linear projection layers")
    model = FastLanguageModel.get_peft_model(
        model,
        r=lora_r,
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj",
                        "gate_proj", "up_proj", "down_proj"],
        lora_alpha=lora_alpha,
        lora_dropout=0,
        bias="none",
        use_gradient_checkpointing=False,
        random_state=random_seed,
        max_seq_length=max_seq_length,
    )

    logging.info("Loading dataset")
    dataset = load_dataset("json", data_files=str(dataset_path), split="train")
    logging.info("Dataset examples: %d", len(dataset))

    def format_chat(example):
        return {
            "text": tokenizer.apply_chat_template(
                example["messages"],
                tokenize=False,
                add_generation_prompt=False,
            )
        }

    dataset = dataset.map(format_chat, remove_columns=dataset.column_names, num_proc=2)

    logging.info("Starting SFT training")
    training_args = TrainingArguments(
        per_device_train_batch_size=1,
        gradient_accumulation_steps=1,
        num_train_epochs=num_epochs,
        learning_rate=learning_rate,
        fp16=False,
        bf16=False,
        logging_steps=1,
        optim="adamw_torch",
        weight_decay=0.01,
        lr_scheduler_type="linear",
        warmup_ratio=0.03,
        seed=random_seed,
        output_dir=str(output_dir / "checkpoints"),
        logging_dir=str(output_dir / "tensorboard"),
        save_strategy="epoch",
        save_total_limit=2,
        report_to="none",
    )

    trainer = SFTTrainer(
        model=model,
        tokenizer=tokenizer,
        train_dataset=dataset,
        dataset_text_field="text",
        max_seq_length=max_seq_length,
        dataset_num_proc=2,
        packing=False,
        args=training_args,
    )

    train_result = trainer.train()
    final_loss = float(train_result.training_loss)
    train_runtime = float(train_result.metrics.get("train_runtime", 0.0))

    logging.info("Training complete")
    logging.info("Final loss     : %.4f", final_loss)
    logging.info("Train runtime  : %.1f seconds", train_runtime)
    logging.info("Final metrics  : %s", json.dumps(train_result.metrics, indent=2, default=str))

    adapter_dir = canonical_model_root / "adapter"
    adapter_dir.mkdir(parents=True, exist_ok=True)
    logging.info("Saving LoRA adapter to %s", adapter_dir)
    model.save_pretrained(str(adapter_dir))
    tokenizer.save_pretrained(str(adapter_dir))

    # The merged 16-bit checkpoint would be ~16 GB and does not fit on the
    # local disk (only ~13 GB free).  It can be generated post-hoc on external
    # storage or exported directly to GGUF once disk space is available.
    # merged_dir = output_dir / "merged_16bit"
    # model.save_pretrained_merged(str(merged_dir), tokenizer, save_method="merged_16bit")

    summary = {
        "timestamp": timestamp,
        "base_model": "unsloth/Qwen3-8B-GGUF:Q4_K_M",
        "base_model_local_path": str(gguf_snapshot / gguf_file),
        "max_seq_length": max_seq_length,
        "lora_r": lora_r,
        "lora_alpha": lora_alpha,
        "lora_dropout": 0,
        "target_modules": ["q_proj", "k_proj", "v_proj", "o_proj",
                           "gate_proj", "up_proj", "down_proj"],
        "num_epochs": num_epochs,
        "learning_rate": learning_rate,
        "random_seed": random_seed,
        "final_loss": final_loss,
        "train_runtime_seconds": train_runtime,
        "canonical_model_root": str(canonical_model_root),
        "adapter_path": str(adapter_dir),
        "log_file": str(log_file),
    }
    summary_path = canonical_model_root / "training_summary.json"
    with open(summary_path, "w") as f:
        json.dump(summary, f, indent=2)
    logging.info("Training summary written to %s", summary_path)


if __name__ == "__main__":
    main()
