#!/usr/bin/env python3
"""Round 5 data: maths with steps, checked tax and how-to answers, honest "I don't know" answers,
answers from a given text, and a replay of the Rechly tasks so they are not forgotten.

The question variants are written by hand in data/sources/open_questions.txt. (Variants from a small teacher
model changed the meaning too often.) The build stops if one is too close to its test question.

Usage:
    python scripts/build_open_set.py    # writes data/generated/rechly_v5
"""
import argparse
import difflib
import json
import random
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_general_set import FACTS as OLD_FACTS  # noqa: E402
from build_rechly_dataset import SYSTEM  # noqa: E402
from eval_open import GROUNDED, cases, grounded_prompt  # noqa: E402
from mix_rechly_v4 import NO, YES, kept, read, status_records, write  # noqa: E402
from open_facts import (HONEST, HOWTO, TAX, UNKNOWN_RECHLY, UNKNOWN_RECHLY_ANSWERS, UNKNOWN_TAX,  # noqa: E402
                        UNKNOWN_TAX_ANSWERS)
from open_math import problems  # noqa: E402

QUESTIONS = Path("data/sources/open_questions.txt")
NOT_IN_TEXT = ["Das steht nicht in den Informationen, die ich hier habe.",
               "Dazu steht in den Informationen nichts. Deshalb kann ich die Frage damit nicht beantworten.",
               "Die Antwort ist in den Informationen nicht enthalten. Ich möchte nichts erfinden."]


def close(a, b):
    return difflib.SequenceMatcher(None, a.lower(), b.lower()).ratio() > 0.72


def more_questions(path):
    """Hand-written variants: "# first training question" followed by one question per line."""
    found, key = {}, None
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("# "):
            key = line[2:]
            found[key] = []
        elif line.strip():
            found[key].append(line.strip())
    return found


def prompt_key(record):
    """Everything the model sees except the system prompt."""
    return json.dumps([m for m in record["messages"][:-1] if m["role"] != "system"], ensure_ascii=False, sort_keys=True)


def chat(rng, q, a):
    system = [{"role": "system", "content": SYSTEM}] if rng.random() < 0.9 else []
    return {"messages": system + [{"role": "user", "content": q}, {"role": "assistant", "content": a}]}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=Path("data/generated/rechly_v5"))
    ap.add_argument("--round", type=int, choices=[5, 6], default=5, help="6: more app tasks, topics without an answer, fewer facts")
    args = ap.parse_args()
    if args.round == 6 and args.out.name == "rechly_v5":
        args.out = args.out.with_name("rechly_v6")
    n_facts, n_maths, n_text, n_general, n_tasks = (3, 900, 220, 200, 650) if args.round == 5 else (1, 420, 100, 300, 1150)
    entries = [(e[0], e[1], e[2]) for e in TAX + HOWTO + HONEST]

    rng = random.Random(args.round)
    more = more_questions(QUESTIONS)
    if set(more) != {train[0] for train, _, _ in entries}:
        raise SystemExit(f"Headings without a match: {set(more) ^ {train[0] for train, _, _ in entries}}")
    questions = {a: train + more[train[0]] for train, _, a in entries}
    for _, test, a in entries:
        for q in questions[a]:
            if close(q, test):
                raise SystemExit(f"Too close to its test question: {q!r} / {test!r}")
    parts = Counter()
    rows = []

    def add(name, items):
        parts[name] += len(items)
        rows.extend(items)

    for _ in range(n_facts):  # several passes: these few answers have to be remembered
        add("facts", [chat(rng, q, a) for a, qs in questions.items() for q in qs])
    if args.round == 6:
        tax = [chat(rng, q, rng.choice(UNKNOWN_TAX_ANSWERS).format(Topic=t[0].upper() + t[1:])) for q, t in UNKNOWN_TAX * 2]
        add("unknown", tax + [chat(rng, q, rng.choice(UNKNOWN_RECHLY_ANSWERS)) for q in UNKNOWN_RECHLY * 2])
    add("maths", [chat(rng, p["q"], p["a"]) for p in problems(rng, n_maths, "train")])

    pool = TAX + HOWTO
    grounded = []
    for i in range(n_text):
        e = rng.choice(pool)
        ok = i % 3 != 0
        text = "\n\n".join(grounded_prompt(rng, e, pool, ok))
        grounded.append(chat(rng, GROUNDED.format(text=text, q=rng.choice(questions[e[2]])), e[2] if ok else rng.choice(NOT_IN_TEXT)))
    add("from_text", grounded)

    old = {a for _, a in OLD_FACTS}
    general = [r for r in read(Path("data/generated/general/train.jsonl")) if r["messages"][-1]["content"] not in old]
    add("general", rng.sample(general, min(n_general, len(general))))
    add("tasks", [r for r, t in rng.sample([x for x in kept(Path("data/generated/rechly_v2/train.jsonl")) if x[1] != "help"], n_tasks)])
    add("confirm", status_records(args.round * 10 + 1, {"yes": 75, "done": 20, "failed": 15, "no": 25}, YES, NO))

    asked = {r["messages"][-2]["content"] for r in rows}
    leaked = asked & {c["q"] for c in cases()}
    if leaked:
        raise SystemExit(f"Test questions in training: {leaked}")
    tested = {prompt_key(r) for name in ("test", "confirm") for r in read(Path(f"data/generated/rechly_v4/{name}.jsonl"))}
    before = len(rows)
    rows = [r for r in rows if prompt_key(r) not in tested]
    parts["dropped_also_in_test"] = before - len(rows)
    rng.shuffle(rows)
    args.out.mkdir(parents=True, exist_ok=True)
    write(args.out / "train.jsonl", rows)
    valid = read(Path("data/generated/rechly_v4/valid.jsonl"))[:60] + [chat(rng, p["q"], p["a"]) for p in problems(random.Random(77), 40, "train")]
    write(args.out / "valid.jsonl", valid)
    print(json.dumps({"total": len(rows), **parts}))


if __name__ == "__main__":
    main()
