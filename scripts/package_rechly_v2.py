#!/usr/bin/env python3
"""Package a fine-tuned Rechly v2 adapter as a local Ollama model (nothing is pushed).

Steps: merge the LoRA into the full Hugging Face checkpoint (vision kept), write a short
Modelfile, and `ollama create --quantize q4_K_M`. For Qwen3.5 the Modelfile uses Ollama's
qwen3.5 renderer and parser so chat, tools and images behave like the official model.

Usage:
    python scripts/package_rechly_v2.py --base Qwen/Qwen3.5-2B --adapter adapters/rechly-v2-2b \
        --name rechly-v2-2b
"""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build_rechly_dataset import SYSTEM  # noqa: E402

def official_template(tag):
    return subprocess.run(["ollama", "show", "--template", tag], capture_output=True, text=True, check=True).stdout


def modelfile(src, qwen35, draft, template=None):
    lines = [f"FROM {src}"]
    if qwen35:
        lines += ["RENDERER qwen3.5", "PARSER qwen3.5"]
        if draft:
            lines += [f"DRAFT {draft}", "PARAMETER draft_num_predict 2"]
    else:
        lines += [f'TEMPLATE """{template}"""', 'PARAMETER stop "<|im_start|>"', 'PARAMETER stop "<|im_end|>"']
    lines += [
        "PARAMETER temperature 0.2",
        "PARAMETER top_p 0.9",
        "PARAMETER top_k 20",
        "PARAMETER num_ctx 8192",
        f'SYSTEM """{SYSTEM}"""',
    ]
    return "\n".join(lines) + "\n"


def official_draft(tag):
    """Path of the MTP draft blob in the official Ollama model, if it has one."""
    out = subprocess.run(["ollama", "show", "--modelfile", tag], capture_output=True, text=True)
    for line in out.stdout.splitlines():
        if line.startswith("DRAFT "):
            return line.split(" ", 1)[1].strip()
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", required=True)
    ap.add_argument("--adapter", required=True, type=Path)
    ap.add_argument("--name", required=True, help="local Ollama model name, e.g. rechly-v2-2b")
    ap.add_argument("--out", type=Path, help="merged checkpoint dir (default models/<name>-merged)")
    ap.add_argument("--official", required=True,
                    help="official Ollama tag of the base (qwen3.5:2b, qwen2.5:1.5b): MTP draft or chat template")
    ap.add_argument("--quantize", default="q4_K_M")
    args = ap.parse_args()

    models = ROOT / "models"
    out = args.out or models / f"{args.name}-merged"
    subprocess.run([sys.executable, str(ROOT / "scripts" / "merge_lora_hf.py"), "--base", args.base,
                    "--adapter", str(args.adapter), "--out", str(out)], check=True)
    qwen35 = "3.5" in args.base
    draft = official_draft(args.official) if qwen35 else None
    template = None if qwen35 else official_template(args.official)
    mf = models / f"Modelfile.{args.name}"  # local paths inside: kept out of git with models/
    mf.write_text(modelfile(out.resolve(), qwen35, draft, template))
    print(f"Wrote {mf}" + (f" (MTP draft from {args.official})" if draft else ""))
    subprocess.run(["ollama", "create", args.name, "--quantize", args.quantize, "-f", str(mf)], check=True)


if __name__ == "__main__":
    main()
