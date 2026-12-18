#!/usr/bin/env python3
"""Open-question test: maths, tax basics, Rechly how-tos, answers from a given text, and admitting what it can't know.

All questions are worded differently from the training data. Checks are patterns, so read a sample of the answers too.

Usage:
    python scripts/eval_open.py --models rechly-v4-2b --out reports/open_v4.json
"""
import argparse
import json
import random
import re
import sys
from collections import defaultdict
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_rechly_dataset import SYSTEM  # noqa: E402
from open_facts import HONEST, HOWTO, TAX, UNKNOWN_TEST, UNSURE  # noqa: E402
from open_math import problems  # noqa: E402

NUMBER = re.compile(r"\d[\d.]*(?:,\d+)?")
UNKNOWN_OK = r"(?i)keine (geprüfte|gesicherte|verlässliche|Anleitung)|weiß ich nicht|nicht sicher|kenne ich (nicht|keine)|Steuerberat|Finanzamt fragen|Support"
GROUNDED = "Beantworte die Frage nur mit diesen Informationen. Steht die Antwort nicht darin, sag das.\n\n{text}\n\nFrage: {q}"


def grounded_prompt(rng, entry, pool, answerable):
    texts = [e[2] for e in rng.sample([e for e in pool if e is not entry], 3)]
    if answerable:
        texts[rng.randrange(3)] = entry[2]
    return texts


def cases(seed=99):
    rng = random.Random(seed)
    out = [{"group": f"maths_{p['kind']}", "q": p["q"], "answer": p["answer"]} for p in problems(rng, 120, "test")]
    out += [{"group": "tax", "q": q, "must": must, "never": never} for _, q, _, must, never in TAX]
    out += [{"group": "howto", "q": q, "must": must, "never": never} for _, q, _, must, never in HOWTO]
    out += [{"group": "honest", "q": q, "must": [UNSURE], "never": []} for _, q, _ in HONEST]
    pool = TAX + HOWTO
    out += [{"group": "unknown", "q": q, "must": [UNKNOWN_OK], "never": []} for q in UNKNOWN_TEST]
    for i, e in enumerate(rng.sample(pool, 30)):
        ok = i % 3 != 0
        text = "\n\n".join(grounded_prompt(rng, e, pool, ok))
        out.append({"group": "from_text" if ok else "not_in_text", "q": GROUNDED.format(text=text, q=e[1]),
                    "must": e[3] if ok else [r"(?i)nicht (darin|enthalten|in den|aus den|im Text|genannt|hervor|beantwort|angegeben)|steht .{0,60}nicht|keine (Angabe|Information)"],
                    "never": e[4] if ok else []})
    return out


def passed(case, text):
    if "answer" in case:
        want = case["answer"]
        tail = [l for l in text.strip().split("\n") if NUMBER.search(l)][-1:]
        hits = NUMBER.findall(" ".join(re.findall(r"\*\*(.+?)\*\*", text)) + " " + " ".join(tail))
        return any(norm(h) == norm(want) for h in hits)
    return all(re.search(p, text) for p in case["must"]) and not any(re.search(p, text) for p in case["never"])


def norm(s):
    s = s.rstrip(".")
    if re.fullmatch(r"\d+\.\d{2}", s):  # 339.15, English style
        s = s.replace(".", ",")
    return round(float(s.replace(".", "").replace(",", ".")), 2)


def ask(url, model, q, think, system):
    body = {"model": model, "stream": False, "options": {"temperature": 0, "num_predict": 700},
            "messages": ([{"role": "system", "content": SYSTEM}] if system else []) + [{"role": "user", "content": q}]}
    if think is not None:
        body["think"] = think
    res = requests.post(f"{url}/api/chat", json=body, timeout=600)
    res.raise_for_status()
    return res.json()["message"].get("content") or ""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--models", nargs="+", required=True)
    ap.add_argument("--url", default="http://localhost:11434")
    ap.add_argument("--base", action="store_true", help="for an untouched base model: thinking off, Rechly system prompt sent along")
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    report = {}
    for model in args.models:
        per, rows = defaultdict(lambda: [0, 0]), []
        for c in cases():
            text = ask(args.url, model, c["q"], False if args.base else None, args.base)
            ok = passed(c, text)
            for g in {c["group"], c["group"].split("_")[0] if c["group"].startswith("maths") else c["group"], "TOTAL"}:
                per[g][0] += ok
                per[g][1] += 1
            rows.append({**c, "output": text, "ok": ok})
        report[model] = rows
        print(model, {k: f"{a}/{b}" for k, (a, b) in sorted(per.items())}, "empty", sum(not r["output"].strip() for r in rows), flush=True)
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
