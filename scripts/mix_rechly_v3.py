#!/usr/bin/env python3
"""Mix the Rechly task set with the general set into data/generated/rechly_v3.

Keeps a share of the task records (the first round showed they are learned quickly) and
adds every general record, so the fine-tune keeps the base model's general answers.
The test split stays the v2 task test split.
"""
import argparse
import json
import random
import shutil
from pathlib import Path


def read(path):
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tasks", type=Path, default=Path("data/generated/rechly_v2"))
    ap.add_argument("--general", type=Path, default=Path("data/generated/general"))
    ap.add_argument("--out", type=Path, default=Path("data/generated/rechly_v3"))
    ap.add_argument("--task-share", type=float, default=0.6)
    ap.add_argument("--seed", type=int, default=3)
    args = ap.parse_args()
    rng = random.Random(args.seed)
    args.out.mkdir(parents=True, exist_ok=True)
    clean = lambda r: {k: v for k, v in r.items() if k in ("messages", "tools")}
    for split, share in (("train", args.task_share), ("valid", 0.5)):
        tasks = read(args.tasks / f"{split}.jsonl")
        tasks = rng.sample(tasks, int(len(tasks) * share))
        general = read(args.general / f"{split}.jsonl")
        rows = [clean(r) for r in tasks + general]
        rng.shuffle(rows)
        with open(args.out / f"{split}.jsonl", "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(split, "tasks", len(tasks), "general", len(general))
    for name in ("test.jsonl", "test.tasks.jsonl"):
        shutil.copy(args.tasks / name, args.out / name)


if __name__ == "__main__":
    main()
