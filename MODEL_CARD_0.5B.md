---
language:
- de
- en
license: apache-2.0
base_model: Qwen/Qwen2.5-0.5B-Instruct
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
model_name: Rechly-DE-0.5B
pipeline_tag: text-generation
inference: false
---

<div align="center">

> **There is a newer model:** [`rechly-v6-2b`](https://huggingface.co/jonprompter/rechly-v6-2b) is fine-tuned for Rechly. This one is unchanged Qwen2.5 weights with a long system prompt.

# 🇩🇪 Rechly-DE-0.5B (Nano): Small German Accounting Assistant

[![Hugging Face](https://img.shields.io/badge/Hugging%20Face-jonprompter%2Frechly--de--0.5b-yellow?style=for-the-badge&logo=huggingface&logoColor=white)](https://huggingface.co/jonprompter/rechly-de-0.5b)
[![GitHub](https://img.shields.io/badge/GitHub-myaxyo%2Frechly__llm-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/myaxyo/rechly_llm)
[![License](https://img.shields.io/badge/License-Apache%202.0-blue?style=for-the-badge)](LICENSE)
[![Privacy by Design](https://img.shields.io/badge/Privacy%20by%20Design-100%25%20Local%20(Zero%20Egress)-blueviolet?style=for-the-badge)](#-legal-gdpr--benchmark-disclaimers)

**A 0.5-billion-parameter base model with a German accounting prompt for German Invoicing, the 2025/2026 E-Rechnung Mandate (EN 16931, XRechnung 3.0), and DATEV SKR03/04 Bookkeeping.**

*Runs on your own computer through Ollama. Uses about 0.9 GB of memory. **Its answers are often wrong, so it is only useful for experiments.***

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
huggingface-cli download jonprompter/rechly-de-0.5b rechly-de-0.5b-q4_k_m.gguf Modelfile --local-dir .
ollama create rechly-de-0.5b -f Modelfile
ollama run rechly-de-0.5b
```

### 2. Test an invoice in one line:
```bash
ollama run rechly-de-0.5b "Rechnung an Blumenladen Rose: 5 Stunden Schaufensterdeko à 55€, Kleinunternehmer ohne USt."
```

### 3. Python 4-Liner:
```python
import requests

resp = requests.post("http://localhost:11434/api/chat", json={
    "model": "rechly-de-0.5b",
    "messages": [{"role": "user", "content": "Kategorisiere für SKR03: 'Google Workspace Cloud monatlich 72€'"}],
    "stream": False,
    "options": {"temperature": 0.0}
})
print(resp.json()["message"]["content"])
```

---

## ⚡ Specifications

| Parameter | Specification |
| :--- | :--- |
| **Base Architecture** | `Qwen/Qwen2.5-0.5B-Instruct` (Apache 2.0 open-weights) |
| **Quantization** | GGUF `Q4_K_M` (398 MB file) |
| **Memory** | about 0.9 GB in Ollama with the default 32k context. Not tested on a Raspberry Pi or a weak computer |
| **Speed** | about 125 tokens per second on an Apple M1 Pro |
| **Quality** | No full test. In three quick tries on 19 December 2026, it left out the invoice items and did not stop writing in one, and invented payment terms in another |
| **Python tools** | The ZUGFeRD generator, DATEV exporter and rounding tool in the GitHub repository work without a model |

---

## 🎯 Supported Accounting Domains

These are the tasks the prompt asks for. Check every answer.

1. **Text-to-Invoice**: Extraction of client name, prices, quantities, and due dates.
2. **DATEV Account Matching**: SKR03 and SKR04 accounts. Some of the published model's accounts are outdated, so check them.
3. **GoBD Pre-Auditing**: Checks incoming supplier receipts for missing details.
4. **B2B Position Text Formalizer**: Rewrites colloquial notes into standard invoice descriptions.

---

## ⚖️ Legal, GDPR & Benchmark Disclaimers

### 1. No Tax Advice (Keine Steuerberatung)
*Rechly-DE-0.5B provides automated text extraction and schema formatting based on public statutory standards. It is an open-source productivity tool and **does not replace certified tax advice** by an authorized Steuerberater (gem. StBerG / RDG).*

### 2. GDPR / DSGVO Notice
*The model runs locally on-device with zero network egress, supporting **Data Protection by Design & Default (Art. 25 GDPR)**. However, legal GDPR compliance remains the responsibility of the entity acting as the **Data Controller (Art. 4(7) GDPR)**.*

### 3. Internal Synthetic Benchmark Notice
*Reported performance figures represent **internal, synthetic test cases** developed within this project. They do not constitute an official government audit or certified third-party endorsement.*

### 4. Trademarks & Third-Party Notice
*DATEV® is a registered trademark of DATEV eG. ZUGFeRD is a registered specification of FeRD / AWV e.V. This project is an independent community project and is not affiliated with or endorsed by DATEV eG or FeRD.*

---

## 🔒 License & Open Source

Licensed under the **Apache 2.0 License**. Built by the [Rechly](https://rechly.de) team for privacy-first, on-premise German accounting.
