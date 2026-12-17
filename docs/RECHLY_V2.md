# Rechly v2: small fine-tuned models for the Rechly apps

Rechly v2 is the first set of Rechly models that are actually fine-tuned. The earlier
`rechly-de-*` models are unchanged Qwen2.5 weights with a long system prompt of about 6,600
tokens. v2 learns the Rechly tasks into the weights, so it needs only a two-sentence system
prompt.

| Model | Base | License | Ollama size | RAM (4k context) |
| :--- | :--- | :--- | :--- | :--- |
| `rechly-v2-0.8b` | Qwen3.5-0.8B | Apache 2.0 | 1.1 GB (incl. vision) | ~0.6 GB |
| `rechly-v2-2b` | Qwen3.5-2B | Apache 2.0 | 2.0 GB (incl. vision) | ~1.6 GB |

Both bases are Apache 2.0, so unlike the 3B tier they can be used commercially. Both keep
Qwen3.5's image input, so receipt photos can go to the same model.

## What it was trained on

`scripts/build_rechly_dataset.py` builds 4,587 examples (4,147 train, 220 valid, 220 test):

- Every AI call the Rechly apps make, using the apps' own prompts word for word: the web
  assistant's six actions (invoice draft, invoice note, payment terms, payment reminder,
  line item, overdue reply) and the desktop invoice parser.
- The 14 Rechly MCP tools (`scripts/rechly_tools.py`): finding clients, creating invoices,
  clients, products and expenses, and the two-step confirm flow for status changes.
- Questions about the in-app help guides (`data/sources/rechly_help_guides.json`, taken
  from rechly_web).
- The useful legacy domains (tax clauses, dunning, SKR expenses, XRechnung, GoBD audit,
  DATEV). The legacy domains that taught the model to invent missing data were dropped.

The rule throughout is that missing information stays `null` or gets asked for. Nothing is
invented.

## Results

Here are the results on the 220 held-out test cases, run with `scripts/compare_models.py` on
an M1 Pro via Ollama. "Fully correct" means every fact check for the case passed: ids,
amounts, VAT, units, due days, tool names and arguments, dates and invoice numbers.

| | rechly-v2-0.8b | rechly-v2-2b | rechly-de-1.5b (today) |
| :--- | ---: | ---: | ---: |
| Fully correct cases | **181/220 (82%)** | **186/220 (85%)** | 32/220 (15%) |
| Fact checks passed | 96.2% | 96.5% | 53.2% |
| Prompt tokens per call | 677 | 677 | 6,652 |
| Time for all 220 cases | 434 s | 513 s | 676 s |
| Generation speed | 77 tok/s | 71 tok/s | 73 tok/s |

Some caveats:

- The test cases come from the same generator as the training data. They show that the
  model learned the Rechly formats. They do not show how it handles every real user phrasing.
- The weakest areas for both v2 models are SKR03/SKR04 account choice for expenses and DATEV
  booking lines. Real accounting data would help most there.
- Per-task tables are in `docs/results/compare_rechly-*.txt`.
- **Known issue in this first round (not published):** the narrow training set made both
  models worse at general questions outside the Rechly tasks, for example explaining VAT
  rates. The 2B can also return an empty reply when Ollama leaves thinking on. The next round
  mixes in general questions answered by the base model (self-distillation), uses a gentler
  learning rate and fixes the think boundary.

## Using it from the apps

- Web (`/v1/chat/completions`): works as it is. The model closes its empty think block by
  itself.
- Desktop (`/api/generate` with `format: "json"`): add `think: false` to the request.
  Ollama turns thinking on for Qwen3.5 by default, and JSON mode then sends the whole
  answer to the `thinking` field, which leaves `response` empty. Older non-thinking models
  ignore the flag.

## Rebuild from scratch

```bash
venv/bin/python scripts/build_rechly_dataset.py                 # data/generated/rechly_v2/
venv/bin/python scripts/train_rechly.py -c configs/rechly-v2-2b.yaml   # a few hours on an M1 Pro
venv/bin/python scripts/package_rechly_v2.py --base Qwen/Qwen3.5-2B \
    --adapter adapters/rechly-v2-2b --name rechly-v2-2b --official qwen3.5:2b
venv/bin/python scripts/compare_models.py data/generated/rechly_v2/test.jsonl \
    --models rechly-v2-2b rechly-de-1.5b
```

`train_rechly.py` wraps `mlx_lm lora` with two additions:

- **Chunked linear attention for training.** Qwen3.5's gated-delta-net layers have no
  backward pass for their Metal kernel, and mlx_lm's fallback loop needs about 14 GB per
  1,000 tokens. The chunkwise-parallel form trains at 2,560 tokens in under 5 GB and gives
  the same results. `tests/test_gated_delta_chunked.py` checks this against mlx_lm's
  reference.
- **Think-tag mix.** Half of the records are trained with an open `<think>` prompt. That way
  the model answers directly however Ollama renders the prompt.

`package_rechly_v2.py` merges the LoRA into the original Hugging Face checkpoint, which keeps
the vision tower and the original weight names. It then imports the result into Ollama with
the official `qwen3.5` renderer and parser and quantizes it to Q4_K_M. Nothing is pushed
anywhere.
