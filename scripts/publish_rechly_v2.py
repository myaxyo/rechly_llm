#!/usr/bin/env python3
"""Build the Hugging Face bundle (and model card) for a packaged Rechly v2 model.

Run package_rechly_v2.py first. This collects into models/hf-<name>/:
  - the merged checkpoint (safetensors, tokenizer, configs) for transformers / MLX
  - the Ollama GGUF files (Q4_K_M weights + vision projector) and a portable Modelfile
  - README.md model card
Then upload with:  hf upload <user>/<name> models/hf-<name> .
and push to Ollama with:  ollama cp <name> <user>/<name> && ollama push <user>/<name>

Usage:
    python scripts/publish_rechly_v2.py --name rechly-v2-2b --base Qwen/Qwen3.5-2B --user jonprompter
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build_rechly_dataset import SYSTEM  # noqa: E402

RESULTS = {
    "rechly-v2-0.8b": {"full": "181/220 (82%)", "checks": "96.2%", "ram": "~0.6 GB"},
    "rechly-v2-2b": {"full": "186/220 (85%)", "checks": "96.5%", "ram": "~1.6 GB"},
}

CARD = """---
license: apache-2.0
language:
  - de
base_model: {base}
pipeline_tag: image-text-to-text
library_name: transformers
tags:
  - rechly
  - invoicing
  - german
  - accounting
  - tool-calling
  - ollama
  - gguf
---

# {name}

**{name}** is a small German invoicing assistant for [Rechly](https://rechly.de), fine-tuned from
[{base}](https://huggingface.co/{base}) with LoRA on Apple silicon. It runs fully on-device through Ollama,
transformers or MLX, and keeps the base model's image input.

It is trained on every AI call the Rechly web and desktop apps make, using their exact prompts:

- turning a sentence into an invoice draft (JSON)
- invoice notes, payment terms and payment reminders
- line item descriptions and replies to clients about overdue invoices
- the 14 Rechly MCP tools: clients, invoices, products, expenses and statistics, with a
  preview-then-confirm flow for status changes
- questions about Rechly's help guides
- German tax clauses, SKR03/SKR04 expense accounts, XRechnung, GoBD checks and DATEV lines

Missing information stays `null` or gets asked for. The model is trained not to invent it.

## Results

Here are the results on 220 held-out test cases. "Fully correct" means every fact check for
the case passed: ids, amounts, VAT, units, due days, tool names and arguments, dates and
invoice numbers.

| | {name} | rechly-de-1.5b (prompt-only Qwen2.5-1.5B) |
| :--- | ---: | ---: |
| Fully correct | **{full}** | 32/220 (15%) |
| Fact checks passed | {checks} | 53.2% |
| Prompt tokens per call | 677 | 6,652 |
| RAM in Ollama (4k context) | {ram} | ~1.2 GB |

The test cases come from the same synthetic generator as the training data. They show that
the model learned Rechly's formats, not how it handles every real-world phrasing. The
weakest areas are SKR account choice and DATEV booking lines.

## Use with Ollama

```bash
ollama run {user}/{name}
```

Or build it from this repo's GGUF files:

```bash
hf download {user}/{name} --include "gguf/*" --local-dir {name}
cd {name}/gguf && ollama create {name} -f Modelfile
```

Ollama turns thinking on for Qwen3.5 models by default. The model closes its empty think
block by itself in normal chat. With JSON mode (`format: "json"`), send `"think": false`,
or the answer ends up in the `thinking` field.

## Use with transformers

```python
from transformers import AutoProcessor, AutoModelForImageTextToText

model = AutoModelForImageTextToText.from_pretrained("{user}/{name}", torch_dtype="auto")
processor = AutoProcessor.from_pretrained("{user}/{name}")
messages = [
    {{"role": "system", "content": "{system}"}},
    {{"role": "user", "content": "Rechnung an Müller GmbH: 3 Std. Beratung à 90 €, zahlbar in 14 Tagen."}},
]
inputs = processor.apply_chat_template(messages, add_generation_prompt=True, tokenize=True,
                                       return_dict=True, return_tensors="pt", enable_thinking=False)
out = model.generate(**inputs, max_new_tokens=400)
print(processor.decode(out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True))
```

## Training

- Data: 4,147 synthetic training examples built by `scripts/build_rechly_dataset.py` in
  [myaxyo/rechly_llm](https://github.com/myaxyo/rechly_llm).
- Method: LoRA (rank 16, scale 2) on all attention, linear-attention and MLP projections.
  The prompt is masked from the loss. Learning rate 2e-4 with cosine decay, about 1 epoch,
  sequence length 2,560.
- Hardware: Apple M1 Pro with MLX. A chunkwise-parallel gated-delta training path kept memory
  under 5 GB.
- Quantization for Ollama: Q4_K_M.

## License and notices

Apache 2.0, the same as the base model {base} by the Qwen team (Alibaba Cloud).

This is an open-source productivity tool, not tax advice (keine Steuerberatung). Check
generated invoices, tax wording and bookings before you use them. Rechly is not affiliated
with Alibaba Cloud, DATEV eG or any tax authority.
"""


def ollama_blobs(name):
    mf = subprocess.run(["ollama", "show", "--modelfile", name], capture_output=True, text=True, check=True).stdout
    return [line.split(" ", 1)[1].strip() for line in mf.splitlines() if line.startswith("FROM ")]


def link(src, dst):
    if dst.exists() or dst.is_symlink():
        dst.unlink()
    os.link(src, dst) if os.stat(src).st_dev == os.stat(dst.parent).st_dev else shutil.copy(src, dst)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--name", required=True)
    ap.add_argument("--base", required=True)
    ap.add_argument("--user", required=True)
    args = ap.parse_args()

    merged = ROOT / "models" / f"{args.name}-merged"
    out = ROOT / "models" / f"hf-{args.name}"
    (out / "gguf").mkdir(parents=True, exist_ok=True)
    for f in merged.iterdir():
        if f.name != "README.md":
            link(f, out / f.name)

    blobs = ollama_blobs(args.name)
    main_blob, proj_blob = sorted(blobs, key=lambda b: -os.path.getsize(b))[:2]
    gguf = f"{args.name}-q4_k_m.gguf"
    mmproj = f"mmproj-{args.name}.gguf"
    link(Path(main_blob), out / "gguf" / gguf)
    link(Path(proj_blob), out / "gguf" / mmproj)
    (out / "gguf" / "Modelfile").write_text("\n".join([
        f"FROM ./{gguf}", f"FROM ./{mmproj}", "RENDERER qwen3.5", "PARSER qwen3.5",
        "PARAMETER temperature 0.2", "PARAMETER top_p 0.9", "PARAMETER top_k 20", "PARAMETER num_ctx 8192",
        f'SYSTEM """{SYSTEM}"""', ""]))

    r = RESULTS[args.name]
    (out / "README.md").write_text(CARD.format(name=args.name, base=args.base, user=args.user,
                                               system=SYSTEM.replace('"', '\\"'), **r))
    print(json.dumps({"bundle": str(out), "files": sorted(p.name for p in out.rglob("*") if p.is_file())}, indent=1))


if __name__ == "__main__":
    main()
