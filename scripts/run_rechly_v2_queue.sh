#!/bin/sh
# Train the Rechly v2 candidates one after another (logs in logs/).
cd "$(dirname "$0")/.." || exit 1
for name in 0.8b 2b q25-1.5b; do
  rm -rf "adapters/rechly-v2-$name"
  venv/bin/python scripts/train_rechly.py -c "configs/rechly-v2-$name.yaml" > "logs/rechly-v2-$name.log" 2>&1
  echo "$name exit $?" >> logs/queue.log
done
