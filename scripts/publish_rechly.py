#!/usr/bin/env python3
"""Build the Hugging Face bundle (and model card) for a packaged Rechly model.

Run package_rechly_v2.py first. This collects into models/hf-<name>/:
  - the merged checkpoint (safetensors, tokenizer, configs) for transformers / MLX
  - the Ollama GGUF files (Q4_K_M weights + vision projector) and a portable Modelfile
  - README.md model card with all test results and the disclaimer
Then upload with:  hf upload <user>/<name> models/hf-<name> . --exclude Modelfile.hub
and push to Ollama with:  ollama create <user>/<name> -f models/hf-<name>/Modelfile.hub && ollama push <user>/<name>

Usage:
    python scripts/publish_rechly.py --name rechly-v6-2b --base Qwen/Qwen3.5-2B --user jonprompter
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

DISCLAIMER = """This model can be wrong. It is an open-source productivity tool, not tax, legal or accounting advice, and it
does not replace a tax adviser (keine Steuer- oder Rechtsberatung). Check every invoice, amount, tax rate, date and
wording before you use or send it. Do not use it to calculate amounts or to decide tax questions. It is provided "as is",
without warranty of any kind, under the Apache License 2.0. Rechly is not affiliated with Alibaba Cloud, DATEV eG or any
tax authority."""

DISCLAIMER_DE = """Dieses Modell kann falsch liegen. Es ist ein Open-Source-Hilfsmittel und keine Steuer-, Rechts- oder
Buchhaltungsberatung. Es ersetzt keine Steuerberatung. Prüfe jede Rechnung, jeden Betrag, Steuersatz, jedes Datum und jeden
Text, bevor du sie verwendest oder verschickst. Nutze es nicht zum Rechnen und nicht, um Steuerfragen zu entscheiden.
Die Bereitstellung erfolgt ohne Gewähr unter der Apache License 2.0."""

# Numbers are for rechly-v6-2b. A new model needs its own test run and a new card.
CARDS = {"rechly-v6-2b": """---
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
  - tool-calling
  - ollama
  - gguf
---

# {name}

A small German assistant for the invoicing software [Rechly](https://rechly.de). It is fine-tuned from
[{base}](https://huggingface.co/{base}) and runs on your own computer: a 2.0 GB download, about 1.7 GB of memory
in Ollama.

> ## ⚠️ Disclaimer
>
> {disclaimer}
>
> ## ⚠️ Haftungsausschluss
>
> {disclaimer_de}

## What it is for

- turning a sentence into an invoice draft (JSON)
- invoice notes, payment terms, payment reminders and line item texts
- calling the 14 Rechly tools (clients, invoices, products, expenses, statistics), asking before it changes a status
- short how-to answers about Rechly that it was trained on

**Not for:** tax advice, calculating amounts, account numbers (SKR03/SKR04), DATEV lines, or general knowledge.

## Test results

All tests ran on 18 December 2026 through Ollama (Q4_K_M, temperature 0) on an Apple M1 Pro.

### Rechly app tasks

A case only counts if every check in it passes: ids, amounts, VAT, units, due days, tool names and arguments.

| Task | Fully correct |
| :--- | ---: |
| Invoice draft, web app | 43/45 |
| Invoice draft, desktop app | 27/30 |
| Tool calls | 47/50 |
| Invoice notes | 10/10 |
| Line item texts | 12/12 |
| Payment reminders | 12/12 |
| Payment terms | 8/10 |
| Replies about overdue invoices | 6/10 |
| Tax clauses | 4/6 |
| Dunning | 6/6 |
| XRechnung data | 4/6 |
| GoBD checks | 6/6 |
| **Total** | **185/203 (91%)** |
| Single checks passed | 1,768/1,788 (98.9%) |
| Asks first, then changes the status only after a yes | 75/75 |

With `"think": false` the total is 186/203. The earlier version rechly-v4-2b, which was not published, had 188/203. The
older prompt-only rechly-de-1.5b had 29/203.

### Maths, tax basics and how-to questions

| Group | {name} | rechly-v4-2b | Qwen3.5 2B, not fine-tuned |
| :--- | ---: | ---: | ---: |
| Maths, all | 102/120 (85%) | 33/120 | 25/120 |
| – net to gross | 18/18 | 0/18 | 6/18 |
| – hours × rate + VAT | 21/24 | 5/24 | 2/24 |
| – several items | 21/24 | 18/24 | 6/24 |
| – percent | 7/12 | 4/12 | 1/12 |
| – discount and Skonto | 16/18 | 0/18 | 5/18 |
| – sums | 11/12 | 6/12 | 5/12 |
| – gross to net | 8/12 | 0/12 | 0/12 |
| German tax basics | 24/31 | 10/31 | 6/31 |
| How to use Rechly | 18/22 | 3/22 | 2/22 |
| Says when it cannot know something | 8/8 | 2/8 | 3/8 |
| Answers from a given text | 17/20 | 17/20 | 8/20 |
| Says when the text has no answer | 7/10 | 1/10 | 5/10 |
| **Total** | **176/211 (83%)** | 66/211 | 49/211 |
| Admits it when a topic was never trained | 9/14 | not tested | not tested |

### Speed

About 70 tokens per second on an Apple M1 Pro. **It has not been tested on a weak computer.**

## Known limits

- **About 1 in 7 calculations is wrong.** Calculate amounts in your own code.
- **It can invent answers.** It did so on 5 of 14 topics it was not trained on, for example on trade tax (Gewerbesteuer).
  Wrong answers sound as sure as right ones.
- Totals in replies about overdue invoices are often wrong (4 of 10).
- German texts can contain grammar mistakes, mostly outside the prompts the Rechly apps use. The tests check facts, not
  language.
- Tax rules change. Its tax basics were checked in December 2026 and will go out of date.
- It answers in German, usually also when asked in English.
- Image input comes from the base model. It was not trained or tested for this model.

## How to read these numbers

- The app tests come from the same synthetic generator as the training data. They show that the model learned Rechly's
  formats, not how it handles every real sentence. Four of the 203 prompts also occur in the training data.
- The maths, tax and how-to questions are worded differently from the training questions, but cover the same topics. The
  checks look for key facts and can miss a wrong detail.
- The tests were written as part of this project. Nobody independent has checked them.

## Use with Ollama

```bash
ollama run {user}/{name}
```

Or with the GGUF files from this page:

```bash
hf download {user}/{name} --include "gguf/*" --local-dir {name}
cd {name}/gguf && ollama create {name} -f Modelfile
```

With `/api/generate` and `"format": "json"`, send `"think": false`. Otherwise the answer lands in the `thinking` field.

The safetensors files are the merged model for transformers or MLX. The published numbers were measured in Ollama only.
Use this system prompt, which the Ollama version already contains:

```text
{system}
```

## Training

- **Data:** synthetic examples from [myaxyo/rechly_llm](https://github.com/myaxyo/rechly_llm), about 6,900 different prompts
  over several rounds. It contains no customer data. Part of the general answers was written by a larger Qwen3.5 model.
- **Method:** LoRA (rank 16, scale 2) with MLX on an Apple M1 Pro, merged into the base model.
- **Changes to the base model:** language model weights only. The vision part is unchanged.

## License

Apache 2.0, the same as the base model {base} by the Qwen team (Alibaba Cloud).
"""}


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

    quoted = {k: v.replace("\n", " ") for k, v in (("disclaimer", DISCLAIMER), ("disclaimer_de", DISCLAIMER_DE))}
    (out / "README.md").write_text(CARDS[args.name].format(name=args.name, base=args.base, user=args.user, system=SYSTEM, **quoted))
    # Ollama shows this text with "ollama show --license" and on the model's page
    license_text = (merged / "LICENSE").read_text()
    (out / "Modelfile.hub").write_text(f'FROM {args.name}\nLICENSE """DISCLAIMER\n\n{DISCLAIMER}\n\n{DISCLAIMER_DE}\n"""\n'
                                       f'LICENSE """{license_text}"""\n')
    print(json.dumps({"bundle": str(out), "files": sorted(p.name for p in out.rglob("*") if p.is_file())}, indent=1))


if __name__ == "__main__":
    main()
