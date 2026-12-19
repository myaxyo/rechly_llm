# Rechly LLM: local German AI for invoicing

[![CI](https://github.com/myaxyo/rechly_llm/actions/workflows/ci.yml/badge.svg)](https://github.com/myaxyo/rechly_llm/actions/workflows/ci.yml)
[![Code license: Apache 2.0](https://img.shields.io/badge/Code-Apache%202.0-blue.svg)](LICENSE)
[![Hugging Face](https://img.shields.io/badge/Hugging%20Face-rechly--v6--2b-yellow.svg)](https://huggingface.co/jonprompter/rechly-v6-2b)
[![Ollama](https://img.shields.io/badge/Ollama-rechly--v6--2b-black.svg)](https://ollama.com/jonprompter/rechly-v6-2b)

This repository holds **`rechly-v6-2b`**, a small German model fine-tuned for the invoicing software
[Rechly](https://rechly.de), plus the training code, the tests and a Python toolkit for German invoices
(ZUGFeRD, XRechnung, DATEV). Everything runs on your own computer.

```bash
ollama run jonprompter/rechly-v6-2b
```

> ## ⚠️ Disclaimer
>
> **The models and tools here can be wrong.** They are open-source productivity tools, not tax, legal or
> accounting advice, and do not replace a tax adviser (keine Steuer- oder Rechtsberatung). About 1 in 7
> calculations by the model is wrong, and it can invent answers on topics it was not trained on. Check every
> invoice, amount, tax rate, account and text before you use it, and calculate amounts in code. Provided "as is",
> without warranty.

## The model: rechly-v6-2b

| | |
| :--- | :--- |
| Base model | [Qwen3.5-2B](https://huggingface.co/Qwen/Qwen3.5-2B), fine-tuned with LoRA |
| License | Apache 2.0 |
| Size | 2.0 GB download, about 1.7 GB of memory in Ollama |
| Speed | about 70 tokens per second on an Apple M1 Pro. Not tested on a weak computer |
| Made for | invoice drafts, notes, reminders, the 14 Rechly tools, short how-to answers about Rechly |
| Not for | tax advice, calculating amounts, SKR03/SKR04 accounts, DATEV lines, general knowledge |

### Test results

| Test | rechly-v6-2b | Qwen3.5 2B, not fine-tuned | rechly-de-1.5b (older) |
| :--- | ---: | ---: | ---: |
| Rechly app tasks, fully correct | **185/203 (91%)** | not tested | 29/203 (14%) |
| Asks before changing a status | **75/75** | not tested | not tested |
| Maths, tax basics and how-to questions | **176/211 (83%)** | 49/211 (23%) | not tested |
| – maths only | 102/120 (85%) | 25/120 (21%) | not tested |
| – German tax basics | 24/31 | 6/31 | not tested |
| – how to use Rechly | 18/22 | 2/22 | not tested |
| Admits it when a topic was never trained | 9/14 | not tested | not tested |

The app tests come from the same synthetic generator as the training data, and 4 of the 203 prompts also occur in
training. They show that the model learned Rechly's formats, not how it handles every real sentence. The tests check
facts, not language, and its German texts can contain grammar mistakes. Nobody independent has checked the tests. All results, limits and the rebuild steps are in
[docs/RECHLY_V2.md](docs/RECHLY_V2.md), and the raw numbers are in [docs/results](docs/results).

### Use it in Rechly

1. In the Rechly web app, open **Einstellungen → KI**.
2. Choose **Ollama (Lokal / DSGVO-konform)** as **KI-Anbieter**.
3. Enter `jonprompter/rechly-v6-2b` as **Modell** and `http://localhost:11434/v1` as **Server-URL**.
4. Save and press **KI testen**.

If you call `/api/generate` with `"format": "json"`, also send `"think": false`. Otherwise the answer lands in the
`thinking` field.

## Older models

The `rechly-de-*` models are **unchanged Qwen2.5 weights with a long system prompt**. They are not fine-tuned. (The extra
MLX file of the 3B contains a 10-step test run, which is too short to matter.) Use `rechly-v6-2b` for Rechly.

| Model | Base | Download | Base model license |
| :--- | :--- | ---: | :--- |
| [rechly-de-3b](https://huggingface.co/jonprompter/rechly-de-3b) | Qwen2.5-3B-Instruct | 1.9 GB | **Qwen Research License, no commercial use** |
| [rechly-de-1.5b](https://huggingface.co/jonprompter/rechly-de-1.5b) | Qwen2.5-1.5B-Instruct | 986 MB | Apache 2.0 |
| [rechly-de-0.5b](https://huggingface.co/jonprompter/rechly-de-0.5b) | Qwen2.5-0.5B-Instruct | 397 MB | Apache 2.0 |

**Known problem:** the published `rechly-de-*` models can suggest outdated SKR03/SKR04 accounts. The prompts in this
repository are corrected. To use them, build the model yourself, for example
`ollama create rechly-de-1.5b -f Modelfile.1.5b`.

## The toolkit

These parts are Python code. Numbers 9, 11 and 12 and the XML export work without a model. The others send a prompt to
a model in Ollama, so check their output.

1. **Text-to-Invoice (Strict JSON Extraction)**:
   Extracts client names, quantities, unit prices, tax rates (19%, 7%, 0%), and payment terms directly from unstructured German notes into Rechly's native schema.
2. **B2B Line Item Description Rewriter**:
   Converts informal, raw notes (`"website schneller gemacht und datenbank geputzt"`) into formal descriptions (`"Performance-Optimierung der Webpräsenz: Bereinigung und Indexierung relationaler Datenbanktabellen sowie Ladezeitreduktion"`).
3. **German Tax & GoBD Compliance Notes**:
   Generates legally mandated statutory clauses (§ 19 UStG Kleinunternehmer, § 13b UStG Steuerschuldnerschaft des Leistungsempfängers, § 4 Nr. 1b i.V.m. § 6a UStG innergemeinschaftliche Lieferung, § 25a UStG Differenzbesteuerung, § 33 UStDV Kleinbetrag, § 147 AO).
4. **Mahnwesen (Dunning Letters & Reminders)**:
   Produces multi-tiered, tone-appropriate German payment reminders (Stufe 1: Freundliche Erinnerung, Stufe 2: 1. Mahnung mit 7-Tage-Nachfrist, Stufe 3: Letzte Mahnung vor Inkasso/Mahnbescheid).
5. **SKR03 / SKR04 Expense Categorization (30+ Accounts)**:
   Assigns DATEV-standard 4-digit accounting codes (Bewirtung, SaaS, GWG, Telekommunikation, Reisekosten, Fachliteratur, Kfz-Kosten, Miete, Nebenkosten, Leasing, Versicherungen, Fortbildung, Fremdleistungen) along with deductibility percentages and receipt guidelines.
6. **German E-Rechnung 2025/2026 Mandate (EN 16931 / XRechnung 3.0)**:
   Extracts structured e-invoices with Leitweg-ID (BT-10), tax category codes (S, AA, E, AE, K), and converts directly to UBL 2.1 XML via `scripts/xrechnung_utils.py`.
7. **GoBD § 14 Abs. 4 UStG Pre-Audit Inspector**:
   Evaluates incoming vendor invoices against all 10 statutory mandatory fields under § 14 Abs. 4 UStG, calculating input VAT deduction risk (`KEIN_RISIKO`, `MITTEL`, `HOCH`) with concrete remediation instructions.
8. **DATEV Buchungssatz CSV Generator (EXTF)**:
   Generates ready-to-import DATEV EXTF / ASCII semicolon-separated booking rows for automated batch import into DATEV Rechnungswesen.
9. **ZUGFeRD 2.3 & Factur-X PDF/A-3 Hybrid Generator**:
   Generates visual ReportLab PDFs with embedded `factur-x.xml` (UN/CEFACT CII XML conforming to ISO 19005-3 and EN 16931) and XMP metadata packets, supporting bidirectional XML extraction and verification.
10. **Multimodal Vision OCR (Receipt-to-DATEV)**:
    Connects local vision SLMs (e.g. Qwen2.5-VL) to extract merchant, invoice date, amounts, and tax breakdowns from receipt images, auto-classifying them to DATEV SKR accounts with GoBD 70% Bewirtungsaufwand caps (§ 4 Abs. 5 EStG).
11. **DATEV EXTF Batch & ZIP Exporter**:
    Generates 27-to-31-field DATEV EXTF 700 CSV batches and `DATEV Unternehmen online` (DUO) ZIP packages with `document.xml` manifests, supporting BU-Schlüssel 9/8/3/2/94 and dual-encoding (CP1252 / UTF-8-SIG).
12. **Cent Reconciler & § 35a Splitter**:
    Enforces commercial rounding (§ 35 UStDV) on odd cent amounts, reconciles multi-rate tax groups (19%/7%/0%), and isolates craftsman labor (§ 35a Abs. 3 EStG Handwerkerleistungen) for 20% tax deduction eligibility (max. 1.200 €).

### Install

```bash
git clone https://github.com/myaxyo/rechly_llm.git
cd rechly_llm
make install          # creates venv/ and installs requirements.txt
make test
```

On an Apple Silicon Mac, `./scripts/setup_mac.sh` also installs MLX for training. See
[docs/MAC_QUICKSTART.md](docs/MAC_QUICKSTART.md).

### Web playground and API

```bash
python scripts/serve_api.py --port 8000 --model rechly-de-3b
```

Then open [http://localhost:8000](http://localhost:8000). With Docker, use `docker compose up -d`. The gateway's prompts
were written for the `rechly-de-*` models and have not been tested with `rechly-v6-2b`.

Endpoints:

- `GET /` & `GET /demo`: Interactive German AI Web Playground UI.
- `GET /health`: Service health and Ollama connection status.
- `POST /api/text-to-invoice`: Natural language description → GoBD invoice JSON.
- `POST /api/enhance-description`: Informal notes → professional B2B service descriptions.
- `POST /api/tax-clause`: Tax scenarios → statutory clauses (§ 19, § 13b, innergemeinschaftlich, etc.).
- `POST /api/dunning-letter`: Overdue details → German payment reminder letter (Stufe 1, 2, 3).
- `POST /api/categorize-expense`: Receipt text → SKR03 and SKR04 DATEV account mapping with deductibility.
- `POST /api/xrechnung`: E-Rechnung description with Leitweg-ID → EN 16931 / XRechnung 3.0 JSON and optional UBL 2.1 XML.
- `POST /api/gobd-audit`: Incoming invoice text → GoBD § 14 Abs. 4 UStG compliance audit report and Vorsteuerabzug risk assessment.
- `POST /api/datev-buchungssatz`: Receipt text and chart → DATEV EXTF / ASCII semicolon-separated booking line.
- `POST /v1/chat/completions`: Standard OpenAI-compatible chat proxy for Rechly web app settings.

### Command line

```bash
# 1. Text-to-Invoice JSON
python scripts/cli.py invoice "Rechnung an WebTech GmbH: 10 Std. Beratung à 100€"

# 2. Line Item Enhancement
python scripts/cli.py enhance "website schneller gemacht und datenbank geputzt"

# 3. Tax Clauses
python scripts/cli.py tax "Kleinunternehmer"

# 4. Dunning Letters
python scripts/cli.py dunning --nr RE-2026-001 --client "Firma GmbH" --amount 1500 --days 14 --stage 1

# 5. DATEV SKR Expense Categorization
python scripts/cli.py expense "Geschäftsessen mit Neukunden im Restaurant 180€"

# 6. System Status Check
python scripts/cli.py status
```

### Python client

```python
from rechly_client import RechlyClient

client = RechlyClient()

# Text to Invoice
invoice = client.text_to_invoice("Rechnung an Kanzlei Schmidt: 5 Std. Beratung à 120€")

# DATEV Expense Categorization
expense = client.categorize_expense("Geschäftsessen mit Kunde im Restaurant 140€")
print(expense["skr03_account"])      # 4650
print(expense["deductible_percent"]) # 70
```

### ZUGFeRD / Factur-X

```python
from scripts.zugferd_generator import create_zugferd_pdf, extract_zugferd_xml

# Generates PDF/A-3 with embedded factur-x.xml
pdf_bytes = create_zugferd_pdf(invoice_data)

# Extracts embedded XML from any incoming hybrid invoice
xml_content, filename = extract_zugferd_xml(pdf_bytes)
```

### Toolkit test

`scripts/benchmark_comprehensive.py` runs 77 synthetic cases. On 19 December 2026 the published `rechly-de-3b` passed
72. The five failures are the outdated accounts described above. 20 of the 77 cases test only the Python code, not a
model, and all 20 pass (`--engine-only`). This is an internal test, not a certification.

## Train it yourself

The steps for `rechly-v6-2b` are in [docs/RECHLY_V2.md](docs/RECHLY_V2.md#rebuild-from-scratch). Other training scripts
(MLX, PyTorch, Colab) are described in [docs/TRAINING.md](docs/TRAINING.md).

## What is where

| Path | Content |
| :--- | :--- |
| `scripts/build_*.py`, `open_*.py`, `mix_*.py` | training data for the fine-tuned models |
| `scripts/train_rechly.py`, `run_rechly_*.sh`, `configs/` | training |
| `scripts/compare_models.py`, `eval_open.py` | model tests |
| `scripts/package_rechly_v2.py`, `publish_rechly.py` | packaging for Ollama and Hugging Face |
| `scripts/serve_api.py`, `cli.py`, `rechly_client.py`, `web/` | API, command line, Python client, web playground |
| `scripts/zugferd_*.py`, `xrechnung_*.py`, `datev_*.py`, `tax_calculator.py`, `receipt_vision_ocr.py` | invoice, DATEV and receipt tools |
| `data/`, `grammars/` | datasets, JSON schemas, GBNF grammars |
| `docs/`, `MODEL_CARD*.md` | documentation and model cards |
| `tests/` | automated tests |

## Legal notes

- **Privacy.** The models run on your device and send nothing to a cloud service. That helps with data protection, but
  it does not make a company GDPR/DSGVO-compliant by itself. The company using the software stays responsible.
- **Licenses.** The code here is Apache 2.0. Model weights keep the license of their base model. Qwen2.5-3B, and so
  `rechly-de-3b`, is for research and evaluation only
  ([license](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct/blob/main/LICENSE)).
- **Trademarks.** DATEV® is a registered trademark of DATEV eG. This project is not affiliated with, endorsed by or
  certified by DATEV eG, FeRD, FNFE-MPE, the Qwen team or any tax authority.

Contributions are welcome, see [CONTRIBUTING.md](CONTRIBUTING.md).
