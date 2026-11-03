#!/usr/bin/env python3
"""MLX benchmark harness for EdgeLLM EXP-001+.

Measures prompt eval and generation throughput using mlx-lm on Apple Silicon.
Outputs rows compatible with experiments/exp-001/results.csv.

Usage:
    python3 harness/mlx_bench.py --model mlx-community/Qwen3-8B-Instruct-4bit --prompt-file experiments/exp-001/test_prompts.json --n-predict 128 --out-csv experiments/exp-001/results.csv

Requirements:
    pip3 install mlx-lm psutil
"""

import argparse
import csv
import json
import os
import re
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import List, Optional

try:
    import psutil
except ImportError:
    psutil = None

# mlx_lm is intentionally imported only when needed so that --help works quickly.

ROOT = Path("/Users/brettgershon/.openclaw/workspace/projects/edgelldesk")
DEFAULT_PROMPT_FILE = ROOT / "experiments" / "exp-001" / "test_prompts.json"


@dataclass
class Result:
    backend: str = "mlx"
    model: str = ""
    quantization: str = ""
    prompt_id: str = ""
    prompt_toks: float = 0.0
    gen_toks: float = 0.0
    peak_memory_mb: Optional[float] = None
    model_size_mb: float = 0.0
    wall_clock_s: float = 0.0
    perplexity: Optional[float] = None
    accuracy_score: Optional[float] = None
    error: str = ""
    raw_log_file: str = ""


def load_prompts(path: Path) -> List[dict]:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data.get("prompts", data)


def quant_from_model_id(model_id: str) -> str:
    """Infer quantization label from an mlx-community model id."""
    lower = model_id.lower()
    for token in ["4bit", "6bit", "8bit", "bf16", "fp16", "q4_k_m", "q5_k_m", "q6_k", "q8_0"]:
        if token in lower:
            return token.upper() if token.startswith("q") else token
    return "unknown"


def score_accuracy(prompt_id: str, text: str) -> Optional[float]:
    if prompt_id == "reasoning_problem":
        return 1.0 if re.search(r"\b9\b", text) else 0.0
    if prompt_id == "multi_turn_instruction":
        return 1.0 if "done" in text.lower() else 0.0
    return None


def benchmark_prompt(
    model,
    tokenizer,
    model_id: str,
    prompt_id: str,
    prompt: str,
    n_predict: int,
    log_dir: Path,
    temp: float = 0.7,
    top_p: float = 0.9,
) -> Result:
    from mlx_lm import generate

    log_file = log_dir / f"mlx_{model_id.replace('/', '__').replace(':', '_')}_{prompt_id}.log"
    quant = quant_from_model_id(model_id)

    try:
        # Apply chat template if available, otherwise raw prompt.
        if hasattr(tokenizer, "apply_chat_template") and tokenizer.chat_template:
            messages = [{"role": "user", "content": prompt}]
            formatted = tokenizer.apply_chat_template(messages, add_generation_prompt=True, tokenize=False)
        else:
            formatted = prompt

        mem_before = psutil.Process().memory_info().rss if psutil else 0
        t0 = time.perf_counter()

        response = generate(
            model,
            tokenizer,
            prompt=formatted,
            max_tokens=n_predict,
            temp=temp,
            top_p=top_p,
            verbose=False,
        )

        t1 = time.perf_counter()
        mem_after = psutil.Process().memory_info().rss if psutil else None

        wall = t1 - t0
        n_input = len(tokenizer.encode(formatted))
        n_output = len(tokenizer.encode(response))

        log_data = {
            "model": model_id,
            "prompt_id": prompt_id,
            "n_input": n_input,
            "n_output": n_output,
            "wall_clock_s": wall,
            "peak_memory_mb": (mem_after - mem_before) / (1024 * 1024.0) if mem_after else None,
            "response": response,
        }
        log_file.write_text(json.dumps(log_data, indent=2), encoding="utf-8")

        return Result(
            backend="mlx",
            model=model_id.split("/")[-1] if "/" in model_id else model_id,
            quantization=quant,
            prompt_id=prompt_id,
            prompt_toks=n_input / wall if wall > 0 else 0.0,
            gen_toks=n_output / wall if wall > 0 else 0.0,
            peak_memory_mb=(mem_after - mem_before) / (1024 * 1024.0),
            model_size_mb=0.0,  # populated later if cache dir known
            wall_clock_s=wall,
            accuracy_score=score_accuracy(prompt_id, response),
            raw_log_file=str(log_file),
        )
    except Exception as e:
        log_file.write_text(f"ERROR: {e}", encoding="utf-8")
        return Result(
            backend="mlx",
            model=model_id.split("/")[-1] if "/" in model_id else model_id,
            quantization=quant,
            prompt_id=prompt_id,
            error=f"EXCEPTION: {e}",
            raw_log_file=str(log_file),
        )


def append_csv(results: List[Result], csv_path: Path):
    fieldnames = [
        "backend", "model", "quantization", "prompt_id", "prompt_toks", "gen_toks",
        "peak_memory_mb", "model_size_mb", "wall_clock_s", "perplexity",
        "accuracy_score", "error", "raw_log_file",
    ]
    file_exists = csv_path.exists() and csv_path.stat().st_size > 0
    with open(csv_path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()
        for r in results:
            writer.writerow({k: getattr(r, k) for k in fieldnames})


def main():
    parser = argparse.ArgumentParser(description="Benchmark an MLX model on EdgeLLM prompts.")
    parser.add_argument("--model", required=True, help="mlx-community model id or local path")
    parser.add_argument("--prompt-file", type=Path, default=DEFAULT_PROMPT_FILE)
    parser.add_argument("--n-predict", type=int, default=128)
    parser.add_argument("--out-csv", type=Path, default=ROOT / "experiments" / "exp-001" / "results.csv")
    parser.add_argument("--log-dir", type=Path, default=ROOT / "experiments" / "exp-001" / "logs")
    parser.add_argument("--temp", type=float, default=0.7)
    parser.add_argument("--top-p", type=float, default=0.9)
    parser.add_argument("--warmup", action="store_true", help="Run a short warmup before timing")
    args = parser.parse_args()

    if not args.prompt_file.exists():
        print(f"Prompt file not found: {args.prompt_file}", file=sys.stderr)
        sys.exit(1)

    args.log_dir.mkdir(parents=True, exist_ok=True)

    print(f"Loading MLX model: {args.model} ...")
    from mlx_lm import load
    model, tokenizer = load(args.model)

    prompts = load_prompts(args.prompt_file)

    if args.warmup and prompts:
        print("Running warmup...")
        benchmark_prompt(
            model, tokenizer, args.model, "warmup", prompts[0]["prompt"],
            min(32, args.n_predict), args.log_dir, args.temp, args.top_p,
        )

    results: List[Result] = []
    for p in prompts:
        print(f"  prompt {p['id']}")
        res = benchmark_prompt(
            model, tokenizer, args.model, p["id"], p["prompt"],
            args.n_predict, args.log_dir, args.temp, args.top_p,
        )
        results.append(res)
        print(
            f"    -> eval {res.prompt_toks:.2f} tok/s, gen {res.gen_toks:.2f} tok/s, "
            f"wall {res.wall_clock_s:.2f}s, acc {res.accuracy_score}, err={res.error!r}"
        )

    append_csv(results, args.out_csv)
    print(f"Appended {len(results)} rows to {args.out_csv}")


if __name__ == "__main__":
    main()
