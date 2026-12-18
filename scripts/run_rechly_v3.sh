#!/bin/sh
# Round 2: general-knowledge mix, gentler training, then package and benchmark (logs in logs/).
cd "$(dirname "$0")/.." || exit 1
set -e
until ollama show qwen3.5:4b >/dev/null 2>&1; do sleep 30; done
venv/bin/python scripts/build_general_set.py --teacher qwen3.5:4b > logs/v3-general.log 2>&1
venv/bin/python scripts/mix_rechly_v3.py >> logs/v3-general.log 2>&1
ollama stop qwen3.5:4b || true
for name in 0.8b 2b; do
  rm -rf "adapters/rechly-v3-$name"
  venv/bin/python scripts/train_rechly.py -c "configs/rechly-v3-$name.yaml" > "logs/rechly-v3-$name.log" 2>&1
done
venv/bin/python scripts/package_rechly_v2.py --base Qwen/Qwen3.5-0.8B --adapter adapters/rechly-v3-0.8b --name rechly-v3-0.8b --official qwen3.5:0.8b > logs/v3-package.log 2>&1
venv/bin/python scripts/package_rechly_v2.py --base Qwen/Qwen3.5-2B --adapter adapters/rechly-v3-2b --name rechly-v3-2b --official qwen3.5:2b >> logs/v3-package.log 2>&1
for m in rechly-v3-0.8b rechly-v3-2b; do
  venv/bin/python scripts/compare_models.py data/generated/rechly_v2/test.jsonl --models $m --out reports/compare_$m.json > reports/compare_$m.txt 2> logs/compare_$m.err
done
echo done > logs/v3.done
