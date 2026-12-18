#!/usr/bin/env python3
"""Score Ollama models on a held-out split, task by task, and time them.

The model gets the conversation without its system message, so each model's own Modelfile
SYSTEM prompt applies (the long one for prompt-only models, the short one for fine-tuned).
Checks compare facts the input determines (ids, amounts, dates, accounts, citations, tool
names and arguments) with the reference answer, not wording.

Usage:
    python scripts/compare_models.py data/generated/rechly_v2/test.jsonl \
        --models rechly-de-1.5b rechly-de-v2 --out reports/compare.json
"""
import argparse
import json
import re
import sys
import time
from collections import defaultdict
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate_dataset import identify_domain  # noqa: E402


def first_json(text):
    """Parse the first JSON object in a response, tolerating code fences and chatter."""
    text = (text or "").strip()
    start = text.find("{")
    while start != -1:
        depth, in_str, escape = 0, False, False
        for i in range(start, len(text)):
            ch = text[i]
            if in_str:
                if escape:
                    escape = False
                elif ch == "\\":
                    escape = True
                elif ch == '"':
                    in_str = False
            elif ch == '"':
                in_str = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    try:
                        return json.loads(text[start:i + 1])
                    except json.JSONDecodeError:
                        break
        start = text.find("{", start + 1)
    return None


def num_eq(a, b, tol=0.011):
    try:
        return abs(float(str(a).replace(",", ".")) - float(str(b).replace(",", "."))) <= tol
    except (TypeError, ValueError):
        return False


def norm(s):
    return " ".join(str(s or "").casefold().split())


def citations(text):
    return {re.sub(r"\s+", "", m) for m in re.findall(r"§\s*\d+[a-z]?", text or "")}


FACT = re.compile(r"RE-\d{4}-\d+|\b\d{8}\b|\d{1,3}(?:\.\d{3})*,\d{2}(?= ?EUR)|\b\d{2}\.\d{2}\.\d{4}\b")


def facts(text):
    return set(FACT.findall(text or ""))


def check_draft(ref, out):
    r, o = json.loads(ref), first_json(out)
    checks = [("valid_json", o is not None)]
    o = o or {}
    checks.append(("client_id", o.get("client_id") == r.get("client_id")))
    checks.append(("client_name", norm(o.get("client_name")) == norm(r.get("client_name"))))
    checks.append(("due_days", o.get("due_days") == r.get("due_days")))
    checks.append(("terms_presence", (o.get("payment_terms") in (None, "")) == (r.get("payment_terms") is None)))
    checks.append(("no_invented_skonto", ("skonto" in norm(o.get("payment_terms"))) == ("skonto" in norm(r.get("payment_terms")))))
    ri, oi = r.get("items", []), o.get("items") or []
    checks.append(("item_count", len(oi) == len(ri)))
    for k, (a, b) in enumerate(zip(ri, oi + [{}] * len(ri))):
        b = b if isinstance(b, dict) else {}
        for f in ("quantity", "price", "tax_rate_percent"):
            checks.append((f"item{k}_{f}", num_eq(a.get(f), b.get(f))))
        checks.append((f"item{k}_unit", norm(a.get("unit_of_measure")) == norm(b.get("unit_of_measure"))))
    return checks


def check_text(task, ref, out):
    checks = [("non_empty", bool((out or "").strip()))]
    want = facts(ref)
    got = facts(out)
    for f in sorted(want):
        checks.append((f"fact:{f}", f in got))
    if task in ("web_payment_reminder", "web_overdue_reply"):
        checks.append(("betreff_first", out.strip().startswith("Betreff:")))
        checks.append(("no_threat", not re.search(r"inkasso|mahnbescheid|gericht|anwalt", out, re.I)))
    if task in ("web_line_item",):
        checks.append(("one_paragraph", out.strip().count("\n") == 0 and 5 <= len(out.strip()) <= 300))
    if task == "web_invoice_note":
        n = len(re.findall(r"[.!?](?:\s|$)", out.strip()))
        checks.append(("3_to_5_sentences", 3 <= n <= 6))
    checks.append(("no_markdown", not re.search(r"\*\*|^#|```", out or "", re.M)))
    return checks


def check_tools(ref_msg, out_msg):
    ref_calls = ref_msg.get("tool_calls") or []
    out_calls = out_msg.get("tool_calls") or []
    if ref_calls:
        rc = ref_calls[0]["function"]
        checks = [("calls_tool", bool(out_calls))]
        oc = out_calls[0]["function"] if out_calls else {"name": None, "arguments": {}}
        oargs = oc.get("arguments") or {}
        if isinstance(oargs, str):
            oargs = first_json(oargs) or {}
        checks.append(("tool_name", oc.get("name") == rc["name"]))
        for k, v in rc["arguments"].items():
            if k in ("description", "notes", "payment_terms", "name") and isinstance(v, str) and len(v) > 25:
                continue
            if k == "items":
                ov = oargs.get("items")
                ov = ov if isinstance(ov, list) else []
                checks.append(("items_count", len(ov) == len(v)))
                for i, (a, b) in enumerate(zip(v, ov + [{}] * len(v))):
                    b = b if isinstance(b, dict) else {}
                    for f in ("quantity", "price", "tax_rate_percent"):
                        checks.append((f"items{i}_{f}", num_eq(a.get(f), b.get(f))))
                continue
            ok = num_eq(v, oargs.get(k)) if isinstance(v, (int, float)) and not isinstance(v, bool) else norm(v) == norm(oargs.get(k))
            checks.append((f"arg:{k}", ok))
        return checks
    checks = [("no_tool_call", not out_calls)]
    for f in sorted(facts(ref_msg.get("content", ""))):
        checks.append((f"fact:{f}", f in facts(out_msg.get("content", ""))))
    return checks


def check_legacy(domain, prompt, ref, out):
    checks = []
    if domain in {"domain_5_skr_expenses", "domain_6_xrechnung", "domain_7_gobd_audit"}:
        r, o = json.loads(ref), first_json(out)
        checks.append(("valid_json", o is not None))
        o = o or {}
        if domain == "domain_5_skr_expenses":
            for f in ("skr03_account", "skr04_account"):
                checks.append((f, str(o.get(f)) == str(r.get(f))))
            for f in ("vat_rate", "deductible_percent"):
                checks.append((f, num_eq(o.get(f), r.get(f))))
        elif domain == "domain_6_xrechnung":
            checks.append(("buyer_reference", str(o.get("buyer_reference")) == str(r.get("buyer_reference"))))
            ri, oi = r.get("line_items", []), o.get("line_items")
            oi = oi if isinstance(oi, list) else []
            checks.append(("item_count", len(oi) == len(ri)))
            for k, (a, b) in enumerate(zip(ri, oi + [{}] * len(ri))):
                b = b if isinstance(b, dict) else {}
                for f in ("quantity", "unit_price", "tax_percent"):
                    checks.append((f"item{k}_{f}", num_eq(a.get(f), b.get(f))))
            checks.append(("total_gross", num_eq(o.get("total_gross_amount"), r.get("total_gross_amount"), 0.02)))
            checks.append(("no_invented_vat_id", not (o.get("seller") or {}).get("vat_id") or (o.get("seller") or {}).get("vat_id") in prompt))
        else:
            checks.append(("is_compliant", o.get("is_compliant") == r.get("is_compliant")))
            checks.append(("risk", str(o.get("vorsteuerabzug_risk")) == str(r.get("vorsteuerabzug_risk"))))
    elif domain == "domain_8_datev_buchungssatz":
        rf = ref.strip().split(";")
        line = next((l for l in out.splitlines() if l.count(";") >= 8), "")
        of = line.strip().strip("`").split(";")
        checks.append(("csv_line", bool(line)))
        for idx, name in ((0, "amount"), (1, "soll_haben"), (6, "konto"), (7, "gegenkonto"), (8, "bu_key"), (9, "belegdatum"), (10, "belegfeld")):
            checks.append((name, len(of) > idx and of[idx].strip() == rf[idx].strip()))
    elif domain == "domain_3_tax_compliance":
        want, got = citations(ref), citations(out)
        checks.append(("has_citation", bool(got) or not want))
        for c in sorted(want):
            checks.append((f"cites_{c}", c in got))
    elif domain == "domain_4_dunning":
        inv = re.search(r"RE-\d{4}-\d+", prompt)
        amt = re.search(r"\d{1,3}(?:\.\d{3})*,\d{2}", prompt)
        checks.append(("has_betreff", "betreff" in out.casefold()))
        if inv:
            checks.append(("invoice_number", inv.group(0) in out))
        if amt:
            checks.append(("amount", amt.group(0) in out))
        stage3 = "letzte" in prompt.casefold() or "stufe 3" in prompt.casefold()
        checks.append(("stage_tone", bool(re.search(r"inkasso|mahnbescheid|gerichtlich", out, re.I)) == stage3))
    elif domain == "domain_1_text_to_invoice":
        return check_draft(ref, out)
    else:
        checks.append(("plain_text", first_json(out) is None and 10 <= len(out.strip()) <= 400))
    return checks


def query(model, messages, tools, url, num_ctx, default_think=False):
    body = {"model": model, "stream": False, "think": False, "messages": messages,
            "options": {"temperature": 0, "num_predict": 1024, "num_ctx": num_ctx}}
    if default_think:
        body.pop("think")  # what a plain Ollama client sends
    if tools:
        body["tools"] = tools
    res = requests.post(f"{url}/api/chat", json=body, timeout=900)
    if res.status_code == 400 and "think" in res.text:
        body.pop("think", None)
        res = requests.post(f"{url}/api/chat", json=body, timeout=900)
    if res.status_code == 500:  # Ollama could not parse a malformed tool call: the user gets an error, so it counts as wrong
        return {"role": "assistant", "content": "", "error": res.text[:300]}, {}
    res.raise_for_status()
    data = res.json()
    return data["message"], data


def load_cases(split):
    tasks_file = split.with_name(split.stem + ".tasks.jsonl")
    tasks = [json.loads(l)["task"] for l in tasks_file.read_text().splitlines()] if tasks_file.exists() else None
    cases = []
    for n, line in enumerate(split.read_text(encoding="utf-8").splitlines()):
        rec = json.loads(line)
        if "messages" in rec:
            msgs = [m for m in rec["messages"] if m["role"] != "system"]
            ref = msgs[-1]
            ctx = msgs[:-1]
            task = tasks[n] if tasks else identify_domain(ctx[0]["content"], ref.get("content", ""))
            cases.append({"task": task, "messages": ctx, "ref": ref, "tools": rec.get("tools")})
        else:
            q, a = rec["conversations"][0]["value"], rec["conversations"][1]["value"]
            cases.append({"task": identify_domain(q, a), "messages": [{"role": "user", "content": q}],
                          "ref": {"role": "assistant", "content": a}, "tools": None})
    return cases


def score(case, out_msg):
    task, ref = case["task"], case["ref"]
    out = out_msg.get("content") or ""
    if task == "tools":
        return check_tools(ref, out_msg)
    if task in ("web_parse_invoice", "desktop_parse_invoice"):
        return check_draft(ref["content"], out)
    if task.startswith("web_"):
        return check_text(task, ref["content"], out)
    if task.startswith(("legacy_", "domain_")):
        full = task.replace("legacy_", "domain_")
        return check_legacy(full, case["messages"][0]["content"], ref["content"], out)
    return [("non_empty", bool(out.strip()))]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("split", type=Path)
    ap.add_argument("--models", nargs="+", required=True)
    ap.add_argument("--url", default="http://localhost:11434")
    ap.add_argument("--num-ctx", type=int, default=8192)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--default-think", action="store_true",
                    help="leave Ollama's thinking default on, to catch empty replies")
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()

    cases = load_cases(args.split)
    if args.limit:
        cases = cases[:args.limit]

    report = {"split": str(args.split), "models": {}}
    for model in args.models:
        query(model, [{"role": "user", "content": "Hallo"}], None, args.url, args.num_ctx)  # load model
        per = defaultdict(lambda: {"cases": 0, "all_pass": 0, "checks": 0, "checks_pass": 0})
        rows, started = [], time.time()
        prompt_tok = gen_tok = prompt_ns = gen_ns = 0
        for n, case in enumerate(cases, 1):
            msg, raw = query(model, case["messages"], case["tools"], args.url, args.num_ctx, args.default_think)
            prompt_tok += raw.get("prompt_eval_count", 0)
            gen_tok += raw.get("eval_count", 0)
            prompt_ns += raw.get("prompt_eval_duration", 0)
            gen_ns += raw.get("eval_duration", 0)
            res = score(case, msg)
            d = per[case["task"]]
            d["cases"] += 1
            d["checks"] += len(res)
            d["checks_pass"] += sum(ok for _, ok in res)
            d["all_pass"] += all(ok for _, ok in res)
            rows.append({"task": case["task"], "output": msg.get("content"), "tool_calls": msg.get("tool_calls"),
                         "failed": [name for name, ok in res if not ok]})
            print(f"\r{model}: {n}/{len(cases)}", end="", file=sys.stderr, flush=True)
        print(file=sys.stderr)
        total = {k: sum(d[k] for d in per.values()) for k in ("cases", "all_pass", "checks", "checks_pass")}
        speed = {"seconds": round(time.time() - started, 1), "avg_prompt_tokens": round(prompt_tok / len(cases)),
                 "prompt_tok_per_s": round(prompt_tok / (prompt_ns / 1e9), 1) if prompt_ns else None,
                 "gen_tok_per_s": round(gen_tok / (gen_ns / 1e9), 1) if gen_ns else None}
        report["models"][model] = {"speed": speed, "total": total, "tasks": dict(sorted(per.items())), "rows": rows}

    print(f"\n{'task':30}" + "".join(f"{m[:24]:>26}" for m in args.models))
    for task in sorted({c["task"] for c in cases}) + ["TOTAL"]:
        cells = []
        for m in args.models:
            d = report["models"][m]["total"] if task == "TOTAL" else report["models"][m]["tasks"].get(task)
            cells.append(f"{d['all_pass']:>3}/{d['cases']:<3} {100 * d['checks_pass'] / max(d['checks'], 1):5.1f}%" if d else "-")
        print(f"{task:30}" + "".join(f"{c:>26}" for c in cells))
    print("(cases fully correct / checks passed)")
    for m in args.models:
        print(f"{m}: {report['models'][m]['speed']}")
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
