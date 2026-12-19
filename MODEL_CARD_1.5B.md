---
language:
- de
- en
license: apache-2.0
base_model: Qwen/Qwen2.5-1.5B-Instruct
tags:
- e-rechnung
- xrechnung
- zugferd
- factur-x
- en16931
- datev
- skr03
- skr04
- gobd
- ustg
- accounting
- finance
- tax
- invoice
- text-to-invoice
- german
- qwen2.5
- gguf
- ollama
- dsgvo
- gdpr
model_name: Rechly-DE-1.5B
pipeline_tag: text-generation
inference: false
---

<div align="center">

> **There is a newer model:** [`rechly-v6-2b`](https://huggingface.co/jonprompter/rechly-v6-2b) is fine-tuned for Rechly. This one is unchanged Qwen2.5 weights with a long system prompt.

# 🇩🇪 Rechly-DE-1.5B (Slim): Local German Accounting Assistant

[![Hugging Face](https://img.shields.io/badge/Hugging%20Face-jonprompter%2Frechly--de--1.5b-yellow?style=for-the-badge&logo=huggingface&logoColor=white)](https://huggingface.co/jonprompter/rechly-de-1.5b)
[![GitHub](https://img.shields.io/badge/GitHub-myaxyo%2Frechly__llm-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/myaxyo/rechly_llm)
[![License](https://img.shields.io/badge/License-Apache%202.0-blue?style=for-the-badge)](LICENSE)
[![Privacy by Design](https://img.shields.io/badge/Privacy%20by%20Design-100%25%20Local%20(Zero%20Egress)-blueviolet?style=for-the-badge)](#-legal-gdpr--benchmark-disclaimers)

**A 1.5-billion-parameter base model with a German accounting prompt for German Invoicing, the 2025/2026 E-Rechnung Mandate (EN 16931, XRechnung 3.0, ZUGFeRD 2.3), GoBD Pre-Audit, and DATEV SKR03/04 Bookkeeping.**

*Runs on your own computer through Ollama. Uses about 2.1 GB of memory.*

</div>

---

### 🏛️ The Older Rechly Models
- [rechly-de-3b](https://huggingface.co/jonprompter/rechly-de-3b): 1.9 GB, research and evaluation only, no commercial use
- [rechly-de-1.5b](https://huggingface.co/jonprompter/rechly-de-1.5b): 986 MB, Apache 2.0
- [rechly-de-0.5b](https://huggingface.co/jonprompter/rechly-de-0.5b): 398 MB, Apache 2.0

---

## ⚡ 10-Second Quickstart

### 1. Run with Ollama:
```bash
# Clone and build local Ollama model
huggingface-cli download jonprompter/rechly-de-1.5b rechly-de-1.5b-q4_k_m.gguf Modelfile --local-dir .
ollama create rechly-de-1.5b -f Modelfile
ollama run rechly-de-1.5b
```

### 2. Test an invoice in one line:
```bash
ollama run rechly-de-1.5b "Rechnung an Kanzlei Schmidt: 10 Std. IT-Forensik à 140€ und 1x Anfahrt Pauschal 80€, zahlbar in 14 Tagen."
```

### 3. Python 4-Liner:
```python
import requests

resp = requests.post("http://localhost:11434/api/chat", json={
    "model": "rechly-de-1.5b",
    "messages": [{"role": "user", "content": "Kategorisiere für SKR03 und SKR04: 'Geschäftsessen im Restaurant 140€ mit Kunde'"}],
    "stream": False,
    "options": {"temperature": 0.0}
})
print(resp.json()["message"]["content"])
```

---

## ⚡ Specifications

| Parameter | Specification |
| :--- | :--- |
| **Base Architecture** | `Qwen/Qwen2.5-1.5B-Instruct` (Apache 2.0 open-weights) |
| **Quantization** | GGUF `Q4_K_M` (986 MB file) |
| **Memory** | about 2.1 GB in Ollama with the default 32k context. Not tested on a VPS or a weak computer |
| **Speed** | about 73 tokens per second on an Apple M1 Pro |
| **Rechly app tasks** | 29 of 203 fully correct (14%) in an internal synthetic test. `rechly-v6-2b`: 185 of 203 |
| **Python tools** | The ZUGFeRD generator, DATEV exporter and rounding tool in the GitHub repository work without a model |

---

## 🎯 Supported Accounting Domains

These are the tasks the prompt asks for. Expect many mistakes and check every answer.

1. **Text-to-Invoice (Strict JSON Extraction)**: Automatic detection of Kleinunternehmer (§ 19 UStG), Reverse Charge (§ 13b UStG, § 3a UStG), and Export (§ 4 Nr. 1a UStG).
2. **E-Rechnung EN 16931 / XRechnung 3.0**: Leitweg-ID extraction. The GitHub repository has the UBL 2.1 XML export.
3. **DATEV SKR03 / SKR04 Mapping**: 30+ accounts. Some of the published model's accounts are outdated, so check them.
4. **GoBD § 14 Abs. 4 Pre-Audit**: Pre-checks incoming invoices to assist in identifying missing mandatory items.
5. **Multi-Stage Mahnwesen**: Dunning letters for Stufe 1, 2, and 3.
6. **B2B Line Item Rewriter**: Formalizes informal notes into professional position texts.

---

## ⚖️ Legal, GDPR & Benchmark Disclaimers

### 1. No Tax Advice (Keine Steuerberatung)
*Rechly-DE-1.5B provides automated text extraction and schema formatting based on public statutory standards. It is an open-source productivity tool and **does not replace certified tax advice** by an authorized Steuerberater (gem. StBerG / RDG).*

### 2. GDPR / DSGVO Notice
*The model runs locally on-device with zero network egress, supporting **Data Protection by Design & Default (Art. 25 GDPR)**. However, legal GDPR compliance remains the responsibility of the entity acting as the **Data Controller (Art. 4(7) GDPR)**.*

### 3. Internal Synthetic Benchmark Notice
*Reported benchmark figures represent **internal, synthetic test suites** developed within this project. They do not constitute an official government audit or certified third-party endorsement.*

### 4. Trademarks & Third-Party Notice
*DATEV® is a registered trademark of DATEV eG. ZUGFeRD is a registered specification of FeRD / AWV e.V. This project is an independent community project and is not affiliated with or endorsed by DATEV eG or FeRD.*

---

## 🔒 License & Open Source

Licensed under the **Apache 2.0 License**. Built by the [Rechly](https://rechly.de) team for privacy-first, on-premise German accounting.
