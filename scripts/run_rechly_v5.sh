#!/bin/sh
# Round 5 of the 2B: train from round 4 on maths, facts and how-tos, package, then repeat every test.
cd "$(dirname "$0")/.." || exit 1
set -e
N=rechly-v5-2b
venv/bin/python scripts/train_rechly.py -c configs/$N.yaml > logs/$N.log 2>&1
venv/bin/python scripts/package_rechly_v2.py --base Qwen/Qwen3.5-2B --adapter adapters/$N --name $N --official qwen3.5:2b > logs/v5-package.log 2>&1
D=data/generated/rechly_v4
venv/bin/python scripts/eval_open.py --models $N --out reports/open_v5.json > reports/open_v5.txt 2> logs/compare_v5.err
venv/bin/python scripts/compare_models.py $D/test.jsonl --models $N --default-think --out reports/v5_default.json > reports/v5_default.txt 2>> logs/compare_v5.err
venv/bin/python scripts/compare_models.py $D/confirm.jsonl --models $N --default-think --out reports/v5_confirm_default.json > reports/v5_confirm_default.txt 2>> logs/compare_v5.err
venv/bin/python scripts/compare_models.py $D/test.jsonl --models $N --out reports/v5_nothink.json > reports/v5_nothink.txt 2>> logs/compare_v5.err
venv/bin/python scripts/compare_models.py $D/confirm.jsonl --models $N --out reports/v5_confirm.json > reports/v5_confirm.txt 2>> logs/compare_v5.err
echo done > logs/v5.done
