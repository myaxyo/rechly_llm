# Rechly v2 to v6: small fine-tuned models for the Rechly apps

> **Current model: `rechly-v6-2b`**, published as `jonprompter/rechly-v6-2b` on Ollama and
> Hugging Face. The 0.8B was dropped after round 3 to concentrate on one model. Older rounds are
> kept below for comparison.

> **Disclaimer:** the model can be wrong. It is not tax, legal or accounting advice. Check every
> result, and do not use it to calculate amounts.

## Round 5 and 6 results

Through Ollama on an M1 Pro. The app tests are the same 203 cases as in round 4. The question test
(`scripts/eval_open.py`) uses wordings that are not in training.

| | rechly-v6-2b | rechly-v5-2b | rechly-v4-2b | Qwen3.5 2B |
| :--- | ---: | ---: | ---: | ---: |
| App tasks | 185/203 | 177/203 | **188/203** | not tested |
| Asks before changing a status | 75/75 | 75/75 | 75/75 | not tested |
| Questions, all | **176/211** | 173/211 | 66/211 | 49/211 |
| – maths | 102/120 | 96/120 | 33/120 | 25/120 |
| – German tax basics | 24/31 | 27/31 | 10/31 | 6/31 |
| – how to use Rechly | 18/22 | 16/22 | 3/22 | 2/22 |
| Admits it when a topic was never trained | 9/14 | not tested | not tested | not tested |

Known limits:

- About 1 in 7 calculations is wrong, also the totals in overdue replies (4 of 10). Calculate in code.
- It still invents answers on some topics it never learned. Giving it a checked text to answer from
  works better than asking it directly.
- It has not been tested on a weak device.

What changed:

- **Round 5** added worked maths, checked tax basics and how-to answers (`open_math.py`,
  `open_facts.py`). App tasks got worse.
- **Round 6** used more app tasks, taught division and percentages in small steps, and added topics
  where the right answer is "I have no checked information".

## Round 4 results

The same 203 held-out cases for every model, through Ollama on an M1 Pro. SKR account and DATEV
cases are left out because their reference answers were wrong (see "Accounts" below).

| | rechly-v4-2b | rechly-v3-2b | rechly-v2-2b | rechly-de-1.5b |
| :--- | ---: | ---: | ---: | ---: |
| Fully correct cases | **188/203 (93%)** | 185/203 | 184/203 | 29/203 (14%) |

`rechly-v4-2b` gives the same score with Ollama's thinking default and with `think: false`, and
returned no empty replies. On the separate confirmation test (75 dialogues with user phrasings
that are not in training) it was right in all 75.

Known limits:

- **Maths.** It gets sums, Skonto amounts and VAT totals wrong. "3 hours at 95 € plus 19 %" gave
  104.25 € instead of 339.15 €. Calculate in code.
- **Open questions.** Answers about tax law or how to use Rechly can contain invented details. It
  is not a tax adviser.
- **Accounts.** SKR03/SKR04 accounts and DATEV lines are not trained. Look them up in code.
- The test comes from the same generator as the training data, and at least 4 of the 203 prompts
  also occur in training. It does not show how the model handles every real phrasing.
- It has only been run on an M1 Pro, not on a weak device. `ollama ps` shows about 1.7 GB at 8k
  context.

What changed between the rounds:

- **Round 3** mixed in general questions answered by a larger Qwen3.5 model.
- **Round 3b** fixed empty replies. The think-tag mix had never been applied in rounds 1 to 3,
  because mlx_lm's tokenizer wrapper turns thinking on by default. `train_rechly.py` now stops if
  the mix cannot be applied. This round also broke confirmations: after "Ja" the model said
  "Erledigt" without calling the tool. Do not use it.
- **Round 4** restarts from round 3 with 250 confirmation dialogues (yes, no, failed write).

# Round 1 (v2)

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
- **Known issues in this first round (not published):** worse at general questions than the base
  model, and the 2B can return an empty reply when Ollama leaves thinking on.

## Using it from the apps

- Web (`/v1/chat/completions`): works with `rechly-v6-2b` as it is. The v2 and v3 2B
  models can return empty replies here.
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

For the current model, continue with:

```bash
scripts/run_rechly_v3.sh                         # round 3 (also trains the dropped 0.8B)
venv/bin/python scripts/mix_rechly_v4.py         # data/generated/rechly_v4/
scripts/run_rechly_v4.sh                         # train, package and test round 4
venv/bin/python scripts/build_open_set.py --round 5 && scripts/run_rechly_round.sh 5
venv/bin/python scripts/build_open_set.py --round 6 && scripts/run_rechly_round.sh 6
venv/bin/python scripts/publish_rechly.py --name rechly-v6-2b --base Qwen/Qwen3.5-2B --user jonprompter
```

`train_rechly.py` wraps `mlx_lm lora` with two additions:

- **Chunked linear attention for training.** Qwen3.5's gated-delta-net layers have no
  backward pass for their Metal kernel, and mlx_lm's fallback loop needs about 14 GB per
  1,000 tokens. The chunkwise-parallel form trains at 2,560 tokens in under 5 GB and gives
  the same results. `tests/test_gated_delta_chunked.py` checks this against mlx_lm's
  reference.
- **Think-tag mix.** About 60% of the records are trained with an open `<think>` prompt, so the
  model answers directly however Ollama renders the prompt. This only works since round 3b.

`package_rechly_v2.py` merges the LoRA into the original Hugging Face checkpoint, which keeps
the vision tower and the original weight names. It then imports the result into Ollama with
the official `qwen3.5` renderer and parser and quantizes it to Q4_K_M. Nothing is pushed
anywhere.
