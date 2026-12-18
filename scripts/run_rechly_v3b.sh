#!/bin/sh
# Short corrective round for the 2B: teach it to close an open think tag, then re-test both prompt forms.
cd "$(dirname "$0")/.." || exit 1
set -e
venv/bin/python scripts/train_rechly.py -c configs/rechly-v3b-2b.yaml > logs/rechly-v3b-2b.log 2>&1
venv/bin/python scripts/package_rechly_v2.py --base Qwen/Qwen3.5-2B --adapter adapters/rechly-v3b-2b --name rechly-v3b-2b --official qwen3.5:2b > logs/v3b-package.log 2>&1
T=data/generated/rechly_v2/test.jsonl
venv/bin/python scripts/compare_models.py $T --models rechly-v3b-2b --default-think --out reports/compare_v3b_default.json > reports/compare_v3b_default.txt 2> logs/compare_v3b.err
venv/bin/python scripts/compare_models.py $T --models rechly-v3b-2b --out reports/compare_v3b_nothink.json > reports/compare_v3b_nothink.txt 2>> logs/compare_v3b.err
echo done > logs/v3b.done
