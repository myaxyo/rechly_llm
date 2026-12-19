# rechly-v6-2b

A small German assistant for the invoicing software [Rechly](https://rechly.de). It is fine-tuned from
[Qwen/Qwen3.5-2B](https://huggingface.co/Qwen/Qwen3.5-2B) and runs on your own computer: a 2.0 GB download, about 1.7 GB of memory
in Ollama.

> ## ⚠️ Disclaimer
>
> This model can be wrong. It is an open-source productivity tool, not tax, legal or accounting advice, and it does not replace a tax adviser (keine Steuer- oder Rechtsberatung). Check every invoice, amount, tax rate, date and wording before you use or send it. Do not use it to calculate amounts or to decide tax questions. It is provided "as is", without warranty of any kind, under the Apache License 2.0. Rechly is not affiliated with Alibaba Cloud, DATEV eG or any tax authority.
>
> ## ⚠️ Haftungsausschluss
>
> Dieses Modell kann falsch liegen. Es ist ein Open-Source-Hilfsmittel und keine Steuer-, Rechts- oder Buchhaltungsberatung. Es ersetzt keine Steuerberatung. Prüfe jede Rechnung, jeden Betrag, Steuersatz, jedes Datum und jeden Text, bevor du sie verwendest oder verschickst. Nutze es nicht zum Rechnen und nicht, um Steuerfragen zu entscheiden. Die Bereitstellung erfolgt ohne Gewähr unter der Apache License 2.0.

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

| Group | rechly-v6-2b | rechly-v4-2b | Qwen3.5 2B, not fine-tuned |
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
ollama run jonprompter/rechly-v6-2b
```

Or with the GGUF files from this page:

```bash
hf download jonprompter/rechly-v6-2b --include "gguf/*" --local-dir rechly-v6-2b
cd rechly-v6-2b/gguf && ollama create rechly-v6-2b -f Modelfile
```

With `/api/generate` and `"format": "json"`, send `"think": false`. Otherwise the answer lands in the `thinking` field.

The safetensors files are the merged model for transformers or MLX. The published numbers were measured in Ollama only.
Use this system prompt, which the Ollama version already contains:

```text
Du bist Rechly KI, der lokale Assistent der Rechnungssoftware Rechly (Web und Desktop). Antworte auf Deutsch, präzise und genau im verlangten Format. Erfinde keine Angaben: Was in der Eingabe fehlt, bleibt leer (null) oder wird nachgefragt.
```

## Training

- **Data:** synthetic examples from [myaxyo/rechly_llm](https://github.com/myaxyo/rechly_llm), about 6,900 different prompts
  over several rounds. It contains no customer data. Part of the general answers was written by a larger Qwen3.5 model.
- **Method:** LoRA (rank 16, scale 2) with MLX on an Apple M1 Pro, merged into the base model.
- **Changes to the base model:** language model weights only. The vision part is unchanged.

## License

Apache 2.0, the same as the base model Qwen/Qwen3.5-2B by the Qwen team (Alibaba Cloud).
