#!/usr/bin/env python3
"""Colab GPU training, Base vs Fine-Tuned unseen n=360 evaluation, and standalone GGUF export for NusaHukum-8B v1.0."""

from __future__ import annotations

import argparse
import gc
import hashlib
import inspect
import json
import math
import os
import random
import shutil
import struct
import subprocess
import sys
import tarfile
import time
import urllib.request
from pathlib import Path
from typing import Any

os.environ["TOKENIZERS_PARALLELISM"] = "false"
os.environ["HF_HUB_DISABLE_IMPLICIT_TOKEN"] = "1"
os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"

import numpy as np
import torch
from peft import LoraConfig, PeftModel, get_peft_model, prepare_model_for_kbit_training
from torch.utils.data import Dataset as TorchDataset
from transformers import (
    AutoConfig,
    AutoModelForCausalLM,
    AutoTokenizer,
    BitsAndBytesConfig,
    get_cosine_schedule_with_warmup,
)

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from nusahukum.evaluator import aggregate_evaluation_metrics, score_prediction  # noqa: E402
from nusahukum.generator import ALL_DOMAINS, SYSTEM_PROMPT  # noqa: E402

BASE_MODEL_ID = "Qwen/Qwen3-8B"
LORA_REPO_ID = "ridloabelian/nusahukum-qwen3-8b-lora"
GGUF_REPO_ID = "ridloabelian/nusahukum-qwen3-8b-gguf"
DATASET_REPO_ID = "ridloabelian/nusahukum-bench"
LLAMA_CPP_TAG = "b13097"
LLAMA_CPP_TAR_URL = (
    f"https://github.com/ggml-org/llama.cpp/releases/download/"
    f"{LLAMA_CPP_TAG}/llama-{LLAMA_CPP_TAG}-bin-ubuntu-x64.tar.gz"
)


def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def print_disk(label: str) -> None:
    target = "/content" if Path("/content").exists() else str(Path.cwd())
    du = shutil.disk_usage(target)
    print(
        f"[disk:{label}] free={du.free / (1024**3):.1f} GB / total={du.total / (1024**3):.1f} GB",
        flush=True,
    )


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def write_checksums(target_dir: Path) -> None:
    lines: list[str] = []
    for fpath in sorted(p for p in target_dir.rglob("*") if p.is_file() and p.name != "checksums.sha256"):
        rel = fpath.relative_to(target_dir).as_posix()
        lines.append(f"{sha256_file(fpath)}  {rel}")
    (target_dir / "checksums.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")


def load_jsonl_rows(data_dir: Path, split: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for line in (data_dir / f"{split}.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def render_chat_kwargs(tokenizer: Any, add_generation_prompt: bool, enable_thinking: bool = True) -> dict[str, Any]:
    kwargs: dict[str, Any] = {"add_generation_prompt": add_generation_prompt}
    sig = inspect.signature(tokenizer.apply_chat_template)
    if "enable_thinking" in sig.parameters:
        kwargs["enable_thinking"] = enable_thinking
    return kwargs


def _find_subseq_all(seq: list[int], subseq: list[int]) -> list[int]:
    hits: list[int] = []
    m = len(subseq)
    if m == 0 or len(seq) < m:
        return hits
    i = 0
    while i <= len(seq) - m:
        if seq[i : i + m] == subseq:
            hits.append(i)
            i += m
        else:
            i += 1
    return hits


def encode_and_mask_reasoning(
    row: dict[str, Any],
    tokenizer: Any,
    max_seq_len: int = 1536,
) -> dict[str, list[int]]:
    """Tokenize Qwen3 legal reasoning dialogue and mask system/user prompt tokens with -100."""
    msgs = row["messages"]
    kwargs = render_chat_kwargs(tokenizer, add_generation_prompt=False, enable_thinking=True)
    rendered = tokenizer.apply_chat_template(msgs, tokenize=False, **kwargs)
    enc = tokenizer(rendered, add_special_tokens=False, truncation=True, max_length=max_seq_len)
    input_ids: list[int] = list(enc["input_ids"])
    labels: list[int] = [-100] * len(input_ids)

    im_end_id = tokenizer.convert_tokens_to_ids("<|im_end|>")
    asst_hdr = tokenizer.encode("<|im_start|>assistant\n", add_special_tokens=False)
    if not asst_hdr or im_end_id is None or im_end_id < 0:
        raise RuntimeError("Tokenizer missing ChatML special markers (<|im_start|>/<|im_end|>).")

    hits = _find_subseq_all(input_ids, asst_hdr)
    if not hits:
        raise RuntimeError(f"Assistant header not found in encoded sequence for {row.get('id')}")

    for start_pos in hits:
        body_start = start_pos + len(asst_hdr)
        end_pos = body_start
        while end_pos < len(input_ids) and input_ids[end_pos] != im_end_id:
            end_pos += 1
        stop_inc = min(len(input_ids), end_pos + 1)
        for p in range(body_start, stop_inc):
            labels[p] = input_ids[p]

    if sum(1 for x in labels if x != -100) == 0:
        raise RuntimeError(f"Zero supervised tokens on {row.get('id')}")
    return {"input_ids": input_ids, "labels": labels}


class NusaHukumSFTDataset(TorchDataset):
    """Pre-tokenized assistant-only loss-masked Indonesian legal reasoning dataset."""

    def __init__(self, rows: list[dict[str, Any]], tokenizer: Any, max_seq_len: int = 1536) -> None:
        self.items: list[dict[str, list[int]]] = []
        max_len_seen = 0
        for row in rows:
            item = encode_and_mask_reasoning(row, tokenizer, max_seq_len=max_seq_len)
            max_len_seen = max(max_len_seen, len(item["input_ids"]))
            self.items.append(item)
        print(f"[SFTDataset] loaded={len(self.items)} max_tokens={max_len_seen}", flush=True)

    def __len__(self) -> int:
        return len(self.items)

    def __getitem__(self, idx: int) -> dict[str, list[int]]:
        return self.items[idx]


def collate_sft_batch(batch: list[dict[str, list[int]]], pad_token_id: int) -> dict[str, torch.Tensor]:
    max_len = max(len(x["input_ids"]) for x in batch)
    bs = len(batch)
    input_ids = torch.full((bs, max_len), pad_token_id, dtype=torch.long)
    attention_mask = torch.zeros((bs, max_len), dtype=torch.long)
    labels = torch.full((bs, max_len), -100, dtype=torch.long)
    for i, x in enumerate(batch):
        seq_len = len(x["input_ids"])
        input_ids[i, :seq_len] = torch.tensor(x["input_ids"], dtype=torch.long)
        attention_mask[i, :seq_len] = 1
        labels[i, :seq_len] = torch.tensor(x["labels"], dtype=torch.long)
    return {"input_ids": input_ids, "attention_mask": attention_mask, "labels": labels}


def build_bucketed_batches(
    dataset: NusaHukumSFTDataset,
    batch_size: int,
    pad_token_id: int,
    seed: int,
    window_size: int = 64,
) -> list[dict[str, torch.Tensor]]:
    rng = np.random.default_rng(seed)
    indices = rng.permutation(len(dataset)).tolist()
    ordered: list[int] = []
    for start in range(0, len(indices), window_size):
        chunk = indices[start : start + window_size]
        chunk.sort(key=lambda idx: len(dataset.items[idx]["input_ids"]))
        ordered.extend(chunk)
    return [
        collate_sft_batch([dataset.items[idx] for idx in ordered[pos : pos + batch_size]], pad_token_id)
        for pos in range(0, len(ordered), batch_size)
    ]


def _set_train_mode(model: Any) -> None:
    model.train()
    for target in (model, getattr(model, "base_model", None), getattr(getattr(model, "base_model", None), "model", None)):
        if target is not None and hasattr(target, "gradient_checkpointing_enable"):
            try:
                target.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
            except TypeError:
                target.gradient_checkpointing_enable()
        if target is not None and hasattr(target, "config"):
            target.config.use_cache = False


def _set_eval_mode(model: Any) -> None:
    model.eval()
    for target in (model, getattr(model, "base_model", None), getattr(getattr(model, "base_model", None), "model", None)):
        if target is not None and hasattr(target, "gradient_checkpointing_disable"):
            target.gradient_checkpointing_disable()
        if target is not None and hasattr(target, "config"):
            target.config.use_cache = True


@torch.no_grad()
def evaluate_unseen_test(
    model: Any,
    tokenizer: Any,
    test_rows: list[dict[str, Any]],
    batch_size: int = 16,
    max_new_tokens: int = 768,
    ckpt_dir: Path | None = None,
    prefix: str = "eval",
) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    """Run deterministic batched generation and verifiable statutory grading over all 6 unseen domains."""
    _set_eval_mode(model)
    orig_side = tokenizer.padding_side
    tokenizer.padding_side = "left"

    rows_by_domain: dict[str, list[dict[str, Any]]] = {d: [] for d in ALL_DOMAINS}
    for r in test_rows:
        rows_by_domain[r["domain"]].append(r)

    all_records: list[dict[str, Any]] = []
    preds_by_id: dict[str, dict[str, Any]] = {}

    eos_ids = [
        tid
        for tid in (tokenizer.eos_token_id, tokenizer.convert_tokens_to_ids("<|endoftext|>"))
        if isinstance(tid, int) and tid >= 0
    ]

    def _run_chunk(prompts: list[str]) -> list[str]:
        inputs = tokenizer(
            prompts,
            return_tensors="pt",
            padding=True,
            truncation=True,
            max_length=1536,
            add_special_tokens=False,
        ).to(model.device)
        gen_ids = model.generate(
            **inputs,
            max_new_tokens=max_new_tokens,
            do_sample=False,
            use_cache=True,
            pad_token_id=tokenizer.pad_token_id or tokenizer.eos_token_id,
            eos_token_id=eos_ids if len(eos_ids) > 1 else tokenizer.eos_token_id,
        )
        in_len = inputs["input_ids"].shape[1]
        return tokenizer.batch_decode(gen_ids[:, in_len:], skip_special_tokens=False)

    try:
        for domain in ALL_DOMAINS:
            ckpt_file = ckpt_dir / f"{prefix}_{domain}.json" if ckpt_dir is not None else None
            if ckpt_file is not None and ckpt_file.is_file():
                saved = json.loads(ckpt_file.read_text(encoding="utf-8"))
                dom_records = saved["records"]
                for rec in dom_records:
                    preds_by_id[rec["id"]] = rec
                all_records.extend(dom_records)
                print(f"[{prefix}] Loaded checkpoint {domain}: count={len(dom_records)}", flush=True)
                continue

            dom_rows = rows_by_domain[domain]
            prompts: list[str] = []
            for r in dom_rows:
                kw = render_chat_kwargs(tokenizer, add_generation_prompt=True, enable_thinking=True)
                prompts.append(tokenizer.apply_chat_template(r["messages"][:-1], tokenize=False, **kw))

            order = sorted(range(len(prompts)), key=lambda i: len(prompts[i]))
            decoded_all = [""] * len(prompts)
            t0 = time.time()
            pos = 0
            cur_bs = batch_size

            while pos < len(order):
                batch_indices = order[pos : pos + cur_bs]
                chunk_prompts = [prompts[idx] for idx in batch_indices]
                try:
                    decoded = _run_chunk(chunk_prompts)
                except torch.cuda.OutOfMemoryError:
                    if cur_bs <= 1:
                        raise
                    torch.cuda.empty_cache()
                    cur_bs = max(1, cur_bs // 2)
                    print(f"[{prefix}:{domain}] OOM, halving eval_bs -> {cur_bs}", flush=True)
                    continue

                for orig_idx, raw_txt in zip(batch_indices, decoded):
                    decoded_all[orig_idx] = raw_txt
                pos += len(batch_indices)
                print(f"[{prefix}:{domain}] {pos}/{len(order)} elapsed={time.time() - t0:.1f}s", flush=True)

            dom_records: list[dict[str, Any]] = []
            for r, raw_out in zip(dom_rows, decoded_all):
                rec = score_prediction(raw_out, r)
                rec["raw_output"] = raw_out
                dom_records.append(rec)
                preds_by_id[rec["id"]] = rec
            all_records.extend(dom_records)

            if ckpt_file is not None:
                ckpt_file.parent.mkdir(parents=True, exist_ok=True)
                ckpt_file.write_text(json.dumps({"records": dom_records}, ensure_ascii=False), encoding="utf-8")

            dom_agg = aggregate_evaluation_metrics(dom_records)["overall"]
            print(f"[{prefix}] Finished {domain}: {dom_agg}", flush=True)
    finally:
        tokenizer.padding_side = orig_side

    return aggregate_evaluation_metrics(all_records), preds_by_id


@torch.no_grad()
def compute_val_loss(
    model: Any,
    val_ds: NusaHukumSFTDataset,
    batch_size: int,
    pad_token_id: int,
    compute_dtype: torch.dtype,
) -> float:
    _set_eval_mode(model)
    losses: list[float] = []
    for start in range(0, len(val_ds), batch_size):
        items = [val_ds[i] for i in range(start, min(len(val_ds), start + batch_size))]
        batch = {k: v.to(model.device) for k, v in collate_sft_batch(items, pad_token_id).items()}
        with torch.amp.autocast("cuda", dtype=compute_dtype):
            out = model(**batch)
        val = float(out.loss.item())
        if math.isfinite(val):
            losses.append(val)
    return round(sum(losses) / max(1, len(losses)), 4)


def run_cmd(cmd: list[str], env: dict[str, str] | None = None) -> None:
    print(f"+ {' '.join(cmd)}", flush=True)
    proc = subprocess.Popen(
        cmd,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )
    assert proc.stdout is not None
    for line in proc.stdout:
        print(line, end="", flush=True)
    rc = proc.wait()
    if rc != 0:
        raise subprocess.CalledProcessError(rc, cmd)


def find_binary(root: Path, name: str) -> Path:
    matches = [p for p in root.rglob(name) if p.is_file()]
    if not matches:
        raise FileNotFoundError(f"Could not find {name} under {root}")
    os.chmod(matches[0], 0o755)
    return matches[0]


def validate_gguf_file(gguf_path: Path, min_bytes: int) -> dict[str, Any]:
    raw_hdr = gguf_path.read_bytes()[:8]
    if len(raw_hdr) < 8 or raw_hdr[:4] != b"GGUF":
        raise RuntimeError(f"Invalid GGUF magic header in {gguf_path}: {raw_hdr!r}")
    gguf_ver = struct.unpack("<I", raw_hdr[4:8])[0]
    size_bytes = gguf_path.stat().st_size
    if size_bytes < min_bytes:
        raise RuntimeError(f"GGUF file unexpectedly small ({size_bytes} < {min_bytes}): {gguf_path}")
    info = {
        "filename": gguf_path.name,
        "magic": "GGUF",
        "version": gguf_ver,
        "size_bytes": size_bytes,
        "size_mb": round(size_bytes / (1024 * 1024), 2),
        "sha256": sha256_file(gguf_path),
    }
    print(
        f"[gguf] Validated {gguf_path.name}: magic=b'GGUF' version={gguf_ver} size={info['size_mb']} MB sha256={info['sha256'][:16]}...",
        flush=True,
    )
    return info


def prepare_llama_cpp_b13097(work_root: Path) -> tuple[Path, Path]:
    llama_cpp_dir = work_root / "llama.cpp"
    if not (llama_cpp_dir / "convert_hf_to_gguf.py").is_file():
        run_cmd(
            [
                "git",
                "clone",
                "--depth",
                "1",
                "--branch",
                LLAMA_CPP_TAG,
                "https://github.com/ggml-org/llama.cpp.git",
                str(llama_cpp_dir),
            ]
        )

    llama_bin_dir = work_root / "llama-bin"
    if not llama_bin_dir.exists():
        llama_bin_dir.mkdir(parents=True, exist_ok=True)
        tar_path = work_root / "llama-bin.tar.gz"
        print(f"[gguf] Downloading {LLAMA_CPP_TAR_URL}...", flush=True)
        urllib.request.urlretrieve(LLAMA_CPP_TAR_URL, tar_path)
        with tarfile.open(tar_path, "r:gz") as tf:
            tf.extractall(llama_bin_dir)
        tar_path.unlink()

    missing: list[str] = []
    for mod in ("gguf", "sentencepiece", "google.protobuf"):
        try:
            __import__(mod)
        except ImportError:
            missing.append("protobuf" if mod == "google.protobuf" else mod)
    if missing:
        print(f"[gguf] Installing missing converter packages: {missing}", flush=True)
        run_cmd([sys.executable, "-m", "pip", "install", "-q", *missing])

    return llama_cpp_dir, llama_bin_dir


def export_merged_and_lora_gguf(
    lora_dir: Path,
    gguf_dir: Path,
    work_root: Path,
) -> dict[str, Any]:
    """Export both lora-f16.gguf and merged Q4_K_M.gguf using llama.cpp b13097 with strict disk cleanup."""
    gguf_dir.mkdir(parents=True, exist_ok=True)
    print_disk("gguf_start")
    llama_cpp_dir, llama_bin_dir = prepare_llama_cpp_b13097(work_root)

    quantize_bin = find_binary(llama_bin_dir, "llama-quantize")
    cli_bin: Path | None = None
    for cand in ("llama-completion", "llama-cli"):
        try:
            cli_bin = find_binary(llama_bin_dir, cand)
            break
        except FileNotFoundError:
            continue

    bin_env = os.environ.copy()
    ld_prev = bin_env.get("LD_LIBRARY_PATH", "")
    bin_env["LD_LIBRARY_PATH"] = f"{quantize_bin.parent}:{ld_prev}" if ld_prev else str(quantize_bin.parent)

    # 1. Convert LoRA adapter -> nusahukum-qwen3-8b-v1-lora-f16.gguf
    lora_gguf_path = gguf_dir / "nusahukum-qwen3-8b-v1-lora-f16.gguf"
    lora_converter = llama_cpp_dir / "convert_lora_to_gguf.py"
    base_cfg_dir = work_root / "_tmp_base_cfg"
    base_cfg_dir.mkdir(parents=True, exist_ok=True)
    AutoConfig.from_pretrained(BASE_MODEL_ID).save_pretrained(base_cfg_dir)
    AutoTokenizer.from_pretrained(str(lora_dir)).save_pretrained(base_cfg_dir)

    lora_attempts = [
        [sys.executable, str(lora_converter), "--base", BASE_MODEL_ID, "--outtype", "f16", "--outfile", str(lora_gguf_path), str(lora_dir)],
        [sys.executable, str(lora_converter), "--base-model-id", BASE_MODEL_ID, "--outtype", "f16", "--outfile", str(lora_gguf_path), str(lora_dir)],
        [sys.executable, str(lora_converter), "--base", str(base_cfg_dir), "--outtype", "f16", "--outfile", str(lora_gguf_path), str(lora_dir)],
    ]
    try:
        last_err = ""
        for cmd in lora_attempts:
            print(f"+ {' '.join(cmd)}", flush=True)
            proc = subprocess.run(cmd, capture_output=True, text=True)
            if proc.returncode == 0 and lora_gguf_path.is_file():
                break
            last_err = (proc.stderr or proc.stdout or "").strip()
        else:
            raise RuntimeError(f"GGUF LoRA conversion failed. Last error:\n{last_err}")
    finally:
        shutil.rmtree(base_cfg_dir, ignore_errors=True)

    lora_gguf_info = validate_gguf_file(lora_gguf_path, min_bytes=50_000_000)

    # 2. Merge LoRA into Qwen/Qwen3-8B in bfloat16 on CPU/RAM and immediately reclaim HF cache
    merged_dir = work_root / "nusahukum_merged_fp16"
    print(f"[merge] Merging {lora_dir} into {BASE_MODEL_ID} (bfloat16)...", flush=True)
    base_model = AutoModelForCausalLM.from_pretrained(
        BASE_MODEL_ID,
        torch_dtype=torch.bfloat16,
        device_map="cpu",
        low_cpu_mem_usage=True,
    )
    peft_model = PeftModel.from_pretrained(base_model, str(lora_dir))
    merged = peft_model.merge_and_unload()
    merged_dir.mkdir(parents=True, exist_ok=True)
    merged.save_pretrained(merged_dir, safe_serialization=True, max_shard_size="4GB")
    AutoTokenizer.from_pretrained(str(lora_dir)).save_pretrained(merged_dir)

    del base_model, peft_model, merged
    gc.collect()

    hf_hub_cache = Path.home() / ".cache" / "huggingface" / "hub"
    if hf_hub_cache.exists():
        print(f"[disk] Cleaning HF cache at {hf_hub_cache}...", flush=True)
        shutil.rmtree(hf_hub_cache, ignore_errors=True)
    print_disk("after_merge_and_cache_clean")

    # 3. Convert merged safetensors -> BF16 GGUF, then immediately delete merged_dir
    hf_converter = llama_cpp_dir / "convert_hf_to_gguf.py"
    bf16_gguf = work_root / "nusahukum-qwen3-8b-v1-bf16.gguf"
    run_cmd([sys.executable, str(hf_converter), str(merged_dir), "--outtype", "bf16", "--outfile", str(bf16_gguf)])

    print(f"[disk] Removing temporary merged shards {merged_dir}...", flush=True)
    shutil.rmtree(merged_dir, ignore_errors=True)
    print_disk("after_merged_shards_delete")

    # 4. Quantize BF16 GGUF -> Q4_K_M, then immediately delete BF16 GGUF
    q4_gguf = gguf_dir / "nusahukum-qwen3-8b-v1-Q4_K_M.gguf"
    run_cmd([str(quantize_bin), str(bf16_gguf), str(q4_gguf), "Q4_K_M"], env=bin_env)
    bf16_gguf.unlink(missing_ok=True)
    print_disk("after_q4km_and_bf16_delete")

    q4_gguf_info = validate_gguf_file(q4_gguf, min_bytes=3_500_000_000)

    # 5. Run real llama-completion / llama-cli Indonesian legal reasoning smoke test on Q4_K_M
    smoke_output = ""
    if cli_bin is not None:
        smoke_prompt = (
            f"<|im_start|>system\n{SYSTEM_PROMPT}<|im_end|>\n"
            "<|im_start|>user\n"
            "Perusahaan teknologi di Bekasi membukukan pendapatan tahunan Rp100.000.000.000 dan lalai melaporkan kebocoran data pribadi melampaui 3 x 24 jam. "
            "Hitung batas maksimum denda administratif 2% sesuai Pasal 57 Regulasi PDP No. 27/2022!<|im_end|>\n"
            "<|im_start|>assistant\n"
        )
        smoke_cmd = [
            str(cli_bin),
            "-m",
            str(q4_gguf),
            "-p",
            smoke_prompt,
            "-n",
            "400",
            "--temp",
            "0.0",
        ]
        if cli_bin.name == "llama-cli":
            smoke_cmd.append("-no-cnv")
        else:
            smoke_cmd.append("--no-display-prompt")
        print(f"[gguf_smoke] Testing {q4_gguf.name} with {cli_bin.name}...", flush=True)
        res = subprocess.run(
            smoke_cmd,
            env=bin_env,
            text=True,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=420,
            check=True,
        )
        smoke_output = res.stdout.strip()
        print("[gguf_smoke] Output preview:\n" + smoke_output[:700], flush=True)
        (gguf_dir / "gguf_smoke_test.txt").write_text(smoke_output + "\n", encoding="utf-8")

    modelfile_src = ROOT / "deploy" / "Modelfile.nusahukum"
    if modelfile_src.is_file():
        (gguf_dir / "Modelfile").write_text(modelfile_src.read_text(encoding="utf-8"), encoding="utf-8")

    return {
        "llama_cpp_tag": LLAMA_CPP_TAG,
        "q4_k_m": q4_gguf_info,
        "lora_f16": lora_gguf_info,
        "smoke_output_preview": smoke_output[:700],
    }


def build_lora_model_card(metrics: dict[str, Any]) -> str:
    base_ov = metrics["base"]["overall"]
    ft_ov = metrics["finetuned"]["overall"]
    hw = metrics["hardware"]
    tr = metrics["training"]
    return f"""---
language:
  - id
license: apache-2.0
library_name: peft
pipeline_tag: text-generation
base_model: Qwen/Qwen3-8B
datasets:
  - {DATASET_REPO_ID}
tags:
  - nusastack
  - nusahukum
  - indonesian
  - legal
  - uu-pdp
  - kuhp-2026
  - ketenagakerjaan
  - pajak
  - qwen3
  - lora
---

# NusaHukum-8B v1.0 LoRA (`{LORA_REPO_ID}`)

**NusaHukum-8B v1.0** adalah model penalaran hukum Indonesia berdaulat di atas **`Qwen/Qwen3-8B` (`Apache-2.0`)** untuk **UU PDP (27/2022) & UU ITE (1/2024), KUHP Nasional 2026 (UU 1/2023), Ketenagakerjaan & Pesangon (`PP 35/2021`), Perpajakan (`PP 55/2022`, `PMK 131/2024`, `UU HPP`), Perdata & Perlindungan Konsumen (`KUHPerdata`, `UU 8/1999`), serta Penolakan Pasal Fiktif / Abstention** dengan `<think>...</think>` Bahasa Indonesia murni, `Analisis Hukum:`, `Penafian Hukum:`, dan tag `Kesimpulan Hukum: ...`.

- **Standalone GGUF + Ollama (`Q4_K_M` + `lora-f16`):** [`{GGUF_REPO_ID}`](https://huggingface.co/{GGUF_REPO_ID})
- **Dataset Verifiable Clean-Room:** [`{DATASET_REPO_ID}`](https://huggingface.co/datasets/{DATASET_REPO_ID}) (`2,340` soal hukum terverifikasi solver & registri pasal, `0` kebocoran lintas split)
- **Space Playground:** [`ridloabelian/nusahukum-playground`](https://huggingface.co/spaces/ridloabelian/nusahukum-playground)
- **GitHub:** [`github.com/ridloabelian/nusahukum`](https://github.com/ridloabelian/nusahukum)

## Evaluasi Unseen Benchmark (`n = 360` Kasus, `60` × `6` Domain)

Dilatih di **{hw['gpu']} ({hw['vram_gb']} GB VRAM, `{hw['quantization']}`)** selama `{tr['epochs']}` epoch (`{tr['optimizer_steps']}` optimizer steps, `effective_bs={tr['effective_bs']}`, `lr={tr['lr']}`, `val_loss={tr['val_loss']}`).

| Metrik (`n = 360` Unseen) | Untuned `Qwen/Qwen3-8B` | NusaHukum-8B v1.0 (`LoRA r=32`) | Delta |
|---|---:|---:|---:|
| **Exact Legal Conclusion Accuracy** | {base_ov['exact_answer_acc']*100:.2f}% | **{ft_ov['exact_answer_acc']*100:.2f}%** | **{(ft_ov['exact_answer_acc']-base_ov['exact_answer_acc'])*100:+.2f} pp** |
| **Fake-Pasal & Abstention Accuracy (`n = 60`)** | {base_ov['abstention_acc']*100:.2f}% | **{ft_ov['abstention_acc']*100:.2f}%** | **{(ft_ov['abstention_acc']-base_ov['abstention_acc'])*100:+.2f} pp** |
| **Fake-Pasal Rejection Accuracy (`n = 45`)** | {base_ov['fake_pasal_rejection_acc']*100:.2f}% | **{ft_ov['fake_pasal_rejection_acc']*100:.2f}%** | **{(ft_ov['fake_pasal_rejection_acc']-base_ov['fake_pasal_rejection_acc'])*100:+.2f} pp** |
| **Bahasa Indonesia Reasoning Purity** | {base_ov['indonesian_purity_rate']*100:.2f}% | **{ft_ov['indonesian_purity_rate']*100:.2f}%** | **{(ft_ov['indonesian_purity_rate']-base_ov['indonesian_purity_rate'])*100:+.2f} pp** |
| **Legal Disclaimer Rate** | {base_ov['disclaimer_rate']*100:.2f}% | **{ft_ov['disclaimer_rate']*100:.2f}%** | **{(ft_ov['disclaimer_rate']-base_ov['disclaimer_rate'])*100:+.2f} pp** |
| **Rubric Step Completeness** | {base_ov['rubric_step_completeness']*100:.2f}% | **{ft_ov['rubric_step_completeness']*100:.2f}%** | **{(ft_ov['rubric_step_completeness']-base_ov['rubric_step_completeness'])*100:+.2f} pp** |
"""


def build_gguf_model_card(metrics: dict[str, Any], gguf_meta: dict[str, Any]) -> str:
    q4 = gguf_meta["q4_k_m"]
    lf = gguf_meta["lora_f16"]
    base_ov = metrics["base"]["overall"]
    ft_ov = metrics["finetuned"]["overall"]
    return f"""---
license: apache-2.0
base_model:
  - Qwen/Qwen3-8B
  - {LORA_REPO_ID}
base_model_relation: quantized
library_name: gguf
pipeline_tag: text-generation
tags:
  - gguf
  - qwen3
  - indonesian
  - legal
  - nusahukum
  - ollama
  - llama-cpp
---

# NusaHukum-8B v1.0 (GGUF)

Bobot terkuantisasi **GGUF** dari **NusaHukum-8B v1.0** (`Qwen/Qwen3-8B` + adapter `{LORA_REPO_ID}`) yang dikonversi dengan `llama.cpp` release `{LLAMA_CPP_TAG}`.

## File Tersedia

| File | Tipe | Ukuran | SHA-256 |
|---|---|---:|---|
| `{q4['filename']}` | Standalone Merged `Q4_K_M` | {q4['size_mb']/1024:.2f} GB | `{q4['sha256']}` |
| `{lf['filename']}` | LoRA Adapter `F16` | {lf['size_mb']:.1f} MB | `{lf['sha256']}` |
| `Modelfile` | Ollama `Modelfile` | - | - |

## Quickstart Ollama (1-Click)

```bash
ollama run hf.co/{GGUF_REPO_ID}:Q4_K_M
```

## Ringkasan Evaluasi Unseen (`n = 360`)

- **Exact Legal Conclusion Acc:** `{base_ov['exact_answer_acc']*100:.2f}%` -> **`{ft_ov['exact_answer_acc']*100:.2f}%`**
- **Fake-Pasal & Abstention Acc (`n = 60`):** `{base_ov['abstention_acc']*100:.2f}%` -> **`{ft_ov['abstention_acc']*100:.2f}%`**
- **Bahasa Indonesia Reasoning Purity:** `{base_ov['indonesian_purity_rate']*100:.2f}%` -> **`{ft_ov['indonesian_purity_rate']*100:.2f}%`**
- **Legal Disclaimer Rate:** `{base_ov['disclaimer_rate']*100:.2f}%` -> **`{ft_ov['disclaimer_rate']*100:.2f}%`**
"""


def run_pipeline(args: argparse.Namespace) -> None:
    set_seed(args.seed)
    out_root = args.out_root.resolve()
    bench_dir = args.bench_dir.resolve()
    lora_dir = args.lora_dir.resolve()
    gguf_dir = args.gguf_dir.resolve()
    work_root = args.work_root.resolve()
    ckpt_dir = lora_dir / "_checkpoints"
    out_root.mkdir(parents=True, exist_ok=True)
    lora_dir.mkdir(parents=True, exist_ok=True)
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    work_root.mkdir(parents=True, exist_ok=True)
    print_disk("pipeline_start")

    print("[phase1] Regenerating clean-room NusaHukum-Bench dataset from src/nusahukum...", flush=True)
    if bench_dir.exists():
        shutil.rmtree(bench_dir)
    run_cmd([sys.executable, str(ROOT / "scripts" / "build_dataset.py"), "--out-dir", str(bench_dir), "--skip-parquet"])

    if args.upload_hf:
        from huggingface_hub import hf_hub_download

        local_test_sha = sha256_file(bench_dir / "test.jsonl")
        hf_test_path = Path(hf_hub_download(repo_id=DATASET_REPO_ID, filename="test.jsonl", repo_type="dataset"))
        hf_test_sha = sha256_file(hf_test_path)
        if local_test_sha != hf_test_sha:
            raise RuntimeError(f"HF dataset test.jsonl SHA-256 mismatch: local={local_test_sha} vs hub={hf_test_sha}")
        print(f"[phase1] Verified local test.jsonl == HF {DATASET_REPO_ID} test.jsonl ({local_test_sha})", flush=True)

    if not torch.cuda.is_available():
        raise RuntimeError("CUDA GPU required for NusaHukum-8B Qwen3-8B training.")
    gpu_name = torch.cuda.get_device_name(0)
    cc_major, cc_minor = torch.cuda.get_device_capability(0)
    vram_gb = round(torch.cuda.get_device_properties(0).total_memory / (1024**3), 1)
    use_bf16 = cc_major >= 8 and torch.cuda.is_bf16_supported()
    compute_dtype = torch.bfloat16 if use_bf16 else torch.float16
    use_native_bf16_lora = vram_gb >= 20 and use_bf16
    quant_mode = "native_bf16_lora" if use_native_bf16_lora else "4bit_nf4_qlora"

    if vram_gb >= 70:
        train_bs, grad_accum, eval_bs = 8, 2, 24
    elif vram_gb >= 35:
        train_bs, grad_accum, eval_bs = 4, 4, 16
    elif vram_gb >= 20:
        train_bs, grad_accum, eval_bs = 1, 16, 16
    else:
        train_bs, grad_accum, eval_bs = 1, 16, 8

    print(
        f"[env] GPU={gpu_name} cc={cc_major}.{cc_minor} VRAM={vram_gb}GB mode={quant_mode} "
        f"dtype={compute_dtype} train_bs={train_bs} grad_accum={grad_accum} eval_bs={eval_bs}",
        flush=True,
    )

    tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL_ID, use_fast=True)
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token = tokenizer.eos_token

    if use_native_bf16_lora:
        model = AutoModelForCausalLM.from_pretrained(
            BASE_MODEL_ID,
            device_map="auto",
            torch_dtype=torch.bfloat16,
            attn_implementation="sdpa",
        )
        model.enable_input_require_grads()
    else:
        bnb_cfg = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=compute_dtype,
        )
        model = AutoModelForCausalLM.from_pretrained(
            BASE_MODEL_ID,
            quantization_config=bnb_cfg,
            device_map="auto",
            torch_dtype=compute_dtype,
        )
        model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)

    lora_cfg = LoraConfig(
        r=32,
        lora_alpha=64,
        lora_dropout=0.1,
        bias="none",
        task_type="CAUSAL_LM",
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
    )
    model = get_peft_model(model, lora_cfg)
    for p in model.parameters():
        if p.requires_grad and p.dtype != torch.float32:
            p.data = p.data.float()
    model.print_trainable_parameters()

    train_rows = load_jsonl_rows(bench_dir, "train")
    val_rows = load_jsonl_rows(bench_dir, "validation")
    test_rows = load_jsonl_rows(bench_dir, "test")

    train_ds = NusaHukumSFTDataset(train_rows, tokenizer, max_seq_len=1536)
    val_ds = NusaHukumSFTDataset(val_rows, tokenizer, max_seq_len=1536)

    for s_idx in range(min(12, len(train_ds))):
        item_s = train_ds[s_idx]
        sup_ids = [t for t, l in zip(item_s["input_ids"], item_s["labels"]) if l != -100]
        sup_dec = tokenizer.decode(sup_ids, skip_special_tokens=False)
        if "<|im_start|>user" in sup_dec or "<|im_start|>system" in sup_dec or "<think>" not in sup_dec:
            raise RuntimeError(f"Masking error at train_ds[{s_idx}]: {sup_dec[:160]!r}")
    print("[sanity] Assistant-only <think>+Analisis Hukum+Penafian Hukum+Kesimpulan Hukum mask verified across 12 samples.", flush=True)

    # Mandatory 2-batch smoke test (<60s) before full training
    t_smoke = time.time()
    _set_train_mode(model)
    s_loss = 0.0
    for b_idx in range(2):
        s_items = [train_ds[2 * b_idx], train_ds[2 * b_idx + 1]]
        s_batch = {k: v.to(model.device) for k, v in collate_sft_batch(s_items, tokenizer.pad_token_id).items()}
        with torch.amp.autocast("cuda", dtype=compute_dtype):
            s_out = model(**s_batch)
        s_loss = float(s_out.loss.item())
        if not math.isfinite(s_loss):
            raise RuntimeError(f"Smoke batch {b_idx} produced non-finite loss: {s_loss}")
        s_out.loss.backward()
        model.zero_grad(set_to_none=True)

    _set_eval_mode(model)
    orig_side = tokenizer.padding_side
    tokenizer.padding_side = "left"
    kw = render_chat_kwargs(tokenizer, add_generation_prompt=True, enable_thinking=True)
    smoke_prompts = [tokenizer.apply_chat_template(r["messages"][:-1], tokenize=False, **kw) for r in train_rows[:2]]
    g_in = tokenizer(smoke_prompts, return_tensors="pt", padding=True, truncation=True, max_length=1536, add_special_tokens=False).to(model.device)
    with torch.no_grad():
        g_out = model.generate(
            **g_in,
            max_new_tokens=64,
            do_sample=False,
            use_cache=True,
            pad_token_id=tokenizer.pad_token_id or tokenizer.eos_token_id,
            eos_token_id=tokenizer.eos_token_id,
        )
    tokenizer.padding_side = orig_side
    new_toks = g_out.shape[1] - g_in["input_ids"].shape[1]
    if new_toks <= 0:
        raise RuntimeError("Smoke test generate() produced 0 new tokens!")
    print(f"[smoke] PASS in {time.time() - t_smoke:.1f}s: 2-batch loss={s_loss:.4f} new_tokens={new_toks}", flush=True)

    # Untuned Base Model Baseline Evaluation (n=360 unseen)
    t_base = time.time()
    test_file_sha256 = hashlib.sha256((bench_dir / "test.jsonl").read_bytes()).hexdigest()
    base_ckpt = ckpt_dir / "base_summary.json"
    if (
        base_ckpt.is_file()
        and (ckpt_dir / "base_preds.json").is_file()
        and json.loads(base_ckpt.read_text(encoding="utf-8")).get("test_sha256") == test_file_sha256
    ):
        base_summary = json.loads(base_ckpt.read_text(encoding="utf-8"))
        base_preds = json.loads((ckpt_dir / "base_preds.json").read_text(encoding="utf-8"))
    else:
        with model.disable_adapter():
            base_summary, base_preds = evaluate_unseen_test(
                model,
                tokenizer,
                test_rows,
                batch_size=eval_bs,
                max_new_tokens=args.eval_max_tokens,
                ckpt_dir=ckpt_dir,
                prefix="base",
            )
        base_summary["test_sha256"] = test_file_sha256
        base_ckpt.write_text(json.dumps(base_summary, indent=2, ensure_ascii=False), encoding="utf-8")
        (ckpt_dir / "base_preds.json").write_text(json.dumps(base_preds, ensure_ascii=False), encoding="utf-8")
    base_elapsed = round(time.time() - t_base, 1)
    print(f"[base_eval] Done in {base_elapsed}s: overall={base_summary['overall']}", flush=True)

    # LoRA Fine-Tuning
    _set_train_mode(model)
    train_batches = build_bucketed_batches(train_ds, train_bs, tokenizer.pad_token_id, seed=args.seed, window_size=64)
    total_opt_steps = max(1, math.ceil(len(train_batches) / grad_accum) * args.epochs)
    optimizer = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=args.lr, weight_decay=0.02)
    scheduler = get_cosine_schedule_with_warmup(
        optimizer,
        num_warmup_steps=max(4, int(0.06 * total_opt_steps)),
        num_training_steps=total_opt_steps,
    )
    scaler = torch.amp.GradScaler("cuda", enabled=(not use_bf16))

    history_steps: list[dict[str, Any]] = []
    t_train = time.time()
    opt_step = 0
    running_loss = 0.0
    micro_count = 0

    for epoch in range(args.epochs):
        if epoch > 0:
            train_batches = build_bucketed_batches(
                train_ds, train_bs, tokenizer.pad_token_id, seed=args.seed + epoch, window_size=64
            )
        model.train()
        optimizer.zero_grad(set_to_none=True)
        for step_idx, batch in enumerate(train_batches):
            batch_dev = {k: v.to(model.device) for k, v in batch.items()}
            with torch.amp.autocast("cuda", dtype=compute_dtype):
                out = model(**batch_dev)
                loss = out.loss / grad_accum
            if scaler.is_enabled():
                scaler.scale(loss).backward()
            else:
                loss.backward()
            running_loss += float(out.loss.item())
            micro_count += 1

            is_last = (step_idx + 1) == len(train_batches)
            if (step_idx + 1) % grad_accum == 0 or is_last:
                if scaler.is_enabled():
                    scaler.unscale_(optimizer)
                    torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                    scaler.step(optimizer)
                    scaler.update()
                else:
                    torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                    optimizer.step()
                scheduler.step()
                optimizer.zero_grad(set_to_none=True)
                opt_step += 1

                if opt_step == 1 or opt_step % 10 == 0 or opt_step == total_opt_steps:
                    avg_l = round(running_loss / max(1, micro_count), 4)
                    lr_now = round(float(scheduler.get_last_lr()[0]), 7)
                    history_steps.append(
                        {"step": opt_step, "epoch": round(epoch + (step_idx + 1) / len(train_batches), 3), "loss": avg_l, "lr": lr_now}
                    )
                    print(
                        f"[train] step={opt_step}/{total_opt_steps} loss={avg_l} lr={lr_now} elapsed={time.time() - t_train:.1f}s",
                        flush=True,
                    )
                    running_loss = 0.0
                    micro_count = 0

    val_loss = compute_val_loss(model, val_ds, batch_size=max(1, train_bs), pad_token_id=tokenizer.pad_token_id, compute_dtype=compute_dtype)
    train_elapsed = round(time.time() - t_train, 1)
    print(f"[train] Finished {opt_step} steps in {train_elapsed}s | val_loss={val_loss}", flush=True)

    model.save_pretrained(lora_dir, safe_serialization=True)
    tokenizer.save_pretrained(lora_dir)

    # Post-Train Fine-Tuned Evaluation on exact same n=360 unseen test cases
    t_ft = time.time()
    ft_summary, ft_preds = evaluate_unseen_test(
        model,
        tokenizer,
        test_rows,
        batch_size=eval_bs,
        max_new_tokens=args.eval_max_tokens,
        ckpt_dir=ckpt_dir,
        prefix="finetuned",
    )
    ft_elapsed = round(time.time() - t_ft, 1)
    print(f"[ft_eval] Done in {ft_elapsed}s: overall={ft_summary['overall']}", flush=True)

    showcase_raw = json.loads((bench_dir / "showcase_manifest.json").read_text(encoding="utf-8"))
    showcase_out: list[dict[str, Any]] = []
    for item in showcase_raw:
        sid = item["id"]
        bp = base_preds[sid]
        fp = ft_preds[sid]
        showcase_out.append(
            {
                **item,
                "base_raw_output": bp.get("raw_output", ""),
                "base_think": bp.get("think_text"),
                "base_visible": bp.get("visible_output", ""),
                "base_extracted_answer": bp.get("extracted_answer"),
                "base_scores": {
                    k: bp[k]
                    for k in (
                        "exact_answer_acc",
                        "indonesian_purity",
                        "non_english_drift",
                        "disclaimer_present",
                        "rubric_step_completeness",
                        "abstention_acc",
                        "fake_pasal_rejection_acc",
                    )
                },
                "finetuned_raw_output": fp.get("raw_output", ""),
                "finetuned_think": fp.get("think_text"),
                "finetuned_visible": fp.get("visible_output", ""),
                "finetuned_extracted_answer": fp.get("extracted_answer"),
                "finetuned_scores": {
                    k: fp[k]
                    for k in (
                        "exact_answer_acc",
                        "indonesian_purity",
                        "non_english_drift",
                        "disclaimer_present",
                        "rubric_step_completeness",
                        "abstention_acc",
                        "fake_pasal_rejection_acc",
                    )
                },
            }
        )

    (lora_dir / "showcase_samples.json").write_text(
        json.dumps(showcase_out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (out_root / "showcase_samples.json").write_text(
        json.dumps(showcase_out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    delta_gain = {
        k: round(float(ft_summary["overall"][k]) - float(base_summary["overall"][k]), 4)
        for k in (
            "exact_answer_acc",
            "format_tag_compliance",
            "indonesian_purity_rate",
            "non_english_drift_rate",
            "disclaimer_rate",
            "rubric_step_completeness",
            "abstention_acc",
            "fake_pasal_rejection_acc",
            "false_abstention_rate",
        )
        if ft_summary["overall"].get(k) is not None and base_summary["overall"].get(k) is not None
    }
    eval_metrics = {
        "model_id": LORA_REPO_ID,
        "gguf_model_id": GGUF_REPO_ID,
        "base_model": BASE_MODEL_ID,
        "dataset": DATASET_REPO_ID,
        "hardware": {
            "gpu": gpu_name,
            "cc": f"{cc_major}.{cc_minor}",
            "vram_gb": vram_gb,
            "dtype": str(compute_dtype),
            "quantization": quant_mode,
        },
        "training": {
            "train_samples": len(train_rows),
            "val_samples": len(val_rows),
            "test_samples": len(test_rows),
            "epochs": args.epochs,
            "train_bs": train_bs,
            "grad_accum": grad_accum,
            "effective_bs": train_bs * grad_accum,
            "optimizer_steps": opt_step,
            "lr": args.lr,
            "lora_r": 32,
            "lora_alpha": 64,
            "val_loss": val_loss,
            "train_seconds": train_elapsed,
        },
        "eval_seconds": {"base": base_elapsed, "finetuned": ft_elapsed},
        "base": base_summary,
        "finetuned": ft_summary,
        "delta_gain": delta_gain,
    }

    (lora_dir / "eval_metrics.json").write_text(json.dumps(eval_metrics, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (out_root / "eval_metrics.json").write_text(json.dumps(eval_metrics, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (lora_dir / "training_history.json").write_text(
        json.dumps({"steps": history_steps, "val_loss": val_loss}, indent=2) + "\n", encoding="utf-8"
    )
    (out_root / "training_history.json").write_text(
        json.dumps({"steps": history_steps, "val_loss": val_loss}, indent=2) + "\n", encoding="utf-8"
    )

    shutil.rmtree(ckpt_dir, ignore_errors=True)
    (lora_dir / "README.md").write_text(build_lora_model_card(eval_metrics), encoding="utf-8")
    write_checksums(lora_dir)

    del model, optimizer, scheduler
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()

    gguf_meta = export_merged_and_lora_gguf(lora_dir, gguf_dir, work_root)
    eval_metrics["gguf"] = gguf_meta
    (out_root / "eval_metrics.json").write_text(json.dumps(eval_metrics, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (lora_dir / "eval_metrics.json").write_text(json.dumps(eval_metrics, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    write_checksums(lora_dir)

    (gguf_dir / "README.md").write_text(build_gguf_model_card(eval_metrics, gguf_meta), encoding="utf-8")
    write_checksums(gguf_dir)

    token_file = Path("/content/.hf_token")
    if args.upload_hf and token_file.is_file():
        from huggingface_hub import HfApi

        tok = token_file.read_text(encoding="utf-8").strip()
        try:
            api = HfApi(token=tok)
            api.create_repo(repo_id=LORA_REPO_ID, repo_type="model", private=False, exist_ok=True)
            api.upload_folder(
                folder_path=str(lora_dir),
                repo_id=LORA_REPO_ID,
                repo_type="model",
                commit_message="Upload NusaHukum-8B v1.0 Qwen3-8B LoRA adapter, eval metrics, and checksums",
            )
            api.create_repo(repo_id=GGUF_REPO_ID, repo_type="model", private=False, exist_ok=True)
            api.upload_folder(
                folder_path=str(gguf_dir),
                repo_id=GGUF_REPO_ID,
                repo_type="model",
                commit_message="Upload NusaHukum-8B v1.0 standalone Q4_K_M & lora-f16 GGUF + Modelfile",
            )
            print("[hf_upload] Uploaded LoRA and GGUF repos to Hugging Face Hub.", flush=True)
        finally:
            token_file.unlink(missing_ok=True)

    print("[nusahukum_colab] ALL DONE.", flush=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="NusaHukum-8B v1.0 Qwen3-8B LoRA Trainer & GGUF Exporter")
    parser.add_argument("--out-root", type=Path, default=Path("/content/nusahukum_out"))
    parser.add_argument("--bench-dir", type=Path, default=Path("artifacts/out_nusahukum_bench"))
    parser.add_argument("--lora-dir", type=Path, default=Path("/content/nusahukum_out/out_nusahukum_lora"))
    parser.add_argument("--gguf-dir", type=Path, default=Path("/content/nusahukum_out/out_nusahukum_gguf"))
    parser.add_argument("--work-root", type=Path, default=Path("/content/nusahukum_work"))
    parser.add_argument("--epochs", type=int, default=2)
    parser.add_argument("--lr", type=float, default=7e-5)
    parser.add_argument("--eval-max-tokens", type=int, default=768)
    parser.add_argument("--seed", type=int, default=20261210)
    parser.add_argument("--upload-hf", action="store_true")
    args = parser.parse_args()
    run_pipeline(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
