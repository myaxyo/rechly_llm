#!/usr/bin/env python3
"""Merge an MLX LoRA adapter back into the original Hugging Face checkpoint.

`mlx_lm fuse` writes a text-only model with MLX weight names. For Qwen3.5 that drops the
vision tower Rechly can use for receipt photos. This script instead copies the original
checkpoint (vision included, original key names and config) and adds the LoRA deltas
W' = W + scale * (lora_b^T @ lora_a^T) to the adapted language-model weights, so the
result imports into Ollama or llama.cpp exactly like the upstream model.

Usage:
    python scripts/merge_lora_hf.py --base Qwen/Qwen3.5-2B --adapter adapters/rechly-v2-2b \
        --out models/rechly-v2-2b-merged
"""
import argparse
import json
import shutil
from pathlib import Path

import mlx.core as mx
from huggingface_hub import snapshot_download


def hf_key(mlx_module):
    """language_model.model.layers.3.mlp.up_proj -> model.language_model.layers.3.mlp.up_proj.weight"""
    if mlx_module.startswith("language_model.model."):
        return "model.language_model." + mlx_module[len("language_model.model."):] + ".weight"
    if mlx_module.startswith("model."):
        return mlx_module + ".weight"
    raise ValueError(f"Unexpected adapter module {mlx_module}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", required=True, help="HF repo id or local directory of the base model")
    ap.add_argument("--adapter", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    args = ap.parse_args()

    base = Path(args.base) if Path(args.base).is_dir() else Path(snapshot_download(args.base))
    cfg = json.loads((args.adapter / "adapter_config.json").read_text())
    scale = cfg["lora_parameters"]["scale"]
    lora = mx.load(str(args.adapter / "adapters.safetensors"))
    modules = sorted({k.rsplit(".", 1)[0] for k in lora if k.endswith((".lora_a", ".lora_b"))})
    deltas = {}
    for m in modules:
        a, b = lora[m + ".lora_a"], lora[m + ".lora_b"]
        deltas[hf_key(m)] = (scale * b.T.astype(mx.float32)) @ a.T.astype(mx.float32)

    args.out.mkdir(parents=True, exist_ok=True)
    for f in base.iterdir():
        if f.suffix != ".safetensors" and f.name != "model.safetensors.index.json" and f.is_file():
            (args.out / f.name).unlink(missing_ok=True)  # cached files can be read-only
            shutil.copyfile(f, args.out / f.name)

    index = json.loads((base / "model.safetensors.index.json").read_text()) if (base / "model.safetensors.index.json").exists() else None
    shards = sorted({v for v in index["weight_map"].values()}) if index else ["model.safetensors"]
    merged = 0
    for shard in shards:
        weights = mx.load(str(base / shard))
        for k in list(weights):
            if k in deltas:
                w = weights[k]
                if w.shape != deltas[k].shape:
                    raise ValueError(f"{k}: weight {w.shape} vs delta {deltas[k].shape}")
                weights[k] = (w.astype(mx.float32) + deltas[k]).astype(w.dtype)
                merged += 1
        mx.save_safetensors(str(args.out / shard), weights, metadata={"format": "pt"})
    if index:
        (args.out / "model.safetensors.index.json").write_text(json.dumps(index, indent=2))
    if merged != len(deltas):
        raise SystemExit(f"Merged {merged} of {len(deltas)} adapted weights; key mapping is wrong")
    print(f"Merged {merged} LoRA weights (scale {scale}) into {args.out}")


if __name__ == "__main__":
    main()
