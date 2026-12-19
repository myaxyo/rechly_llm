#!/bin/sh
# Round 4 of the 2B: train from round 3, package, then test app tasks, confirmations and Ollama's default prompt.
cd "$(dirname "$0")/.." || exit 1
set -e
N=rechly-v4-2b
venv/bin/python scripts/train_rechly.py -c configs/$N.yaml > logs/$N.log 2>&1
venv/bin/python scripts/package_rechly_v2.py --base Qwen/Qwen3.5-2B --adapter adapters/$N --name $N --official qwen3.5:2b > logs/v4-package.log 2>&1
D=data/generated/rechly_v4
venv/bin/python scripts/compare_models.py $D/test.jsonl --models $N --default-think --out reports/v4_default.json > reports/v4_default.txt 2> logs/compare_v4.err
venv/bin/python scripts/compare_models.py $D/test.jsonl --models $N --out reports/v4_nothink.json > reports/v4_nothink.txt 2>> logs/compare_v4.err
venv/bin/python scripts/compare_models.py $D/confirm.jsonl --models $N --default-think --out reports/v4_confirm_default.json > reports/v4_confirm_default.txt 2>> logs/compare_v4.err
venv/bin/python scripts/compare_models.py $D/confirm.jsonl --models $N --out reports/v4_confirm.json > reports/v4_confirm.txt 2>> logs/compare_v4.err
echo done > logs/v4.done
