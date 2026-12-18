#!/bin/sh
# Round 5 of the 2B: train from round 4 on maths, facts and how-tos, package, then repeat every test.
cd "$(dirname "$0")/.." || exit 1
set -e
N=rechly-v5-2b
# macOS can stop GPU work when someone uses the Mac ("Impacting Interactivity"). Then go on from the last save.
# Usage: run_rechly_v5.sh [steps done] [adapter to resume]. The learning rate continues where the cosine was.
DONE=${1:-0}; FROM=${2:-}; TRY=0
: > logs/$N.log
until [ "$DONE" -ge 3000 ]; do
  TRY=$((TRY + 1)); [ "$TRY" -le 8 ] || { echo "training failed 8 times" >&2; exit 1; }
  venv/bin/python - "$N" "$DONE" "$FROM" <<'PY'
import math, sys, yaml
name, done, resume = sys.argv[1], int(sys.argv[2]), sys.argv[3]
c = yaml.safe_load(open(f"configs/{name}.yaml"))
if done:
    top, steps, low = c["lr_schedule"]["arguments"]
    now = low + (top - low) * (1 + math.cos(math.pi * done / c["iters"])) / 2
    c["lr_schedule"]["arguments"] = [now, (c["iters"] - done) // c["grad_accumulation_steps"], low]
    c.update(iters=c["iters"] - done, seed=c["seed"] + done, resume_adapter_file=resume)
c["save_every"] = 250
yaml.safe_dump(c, open(f"logs/{name}.run.yaml", "w"))
PY
  rm -f adapters/$N/0*_adapters.safetensors
  if venv/bin/python scripts/train_rechly.py -c logs/$N.run.yaml >> logs/$N.log 2>&1; then break; fi
  LAST=$(ls adapters/$N | sed -n 's/^\(0[0-9]*\)_adapters.safetensors$/\1/p' | sort | tail -1)
  if [ -n "$LAST" ]; then
    DONE=$((DONE + $(echo "$LAST" | sed 's/^0*//'))); FROM=adapters/$N-resume.safetensors
    cp "adapters/$N/${LAST}_adapters.safetensors" "$FROM"
  fi
  echo "restart at $DONE" >> logs/$N.log; sleep 30
done
venv/bin/python scripts/package_rechly_v2.py --base Qwen/Qwen3.5-2B --adapter adapters/$N --name $N --official qwen3.5:2b > logs/v5-package.log 2>&1
D=data/generated/rechly_v4
venv/bin/python scripts/eval_open.py --models $N --out reports/open_v5.json > reports/open_v5.txt 2> logs/compare_v5.err
venv/bin/python scripts/compare_models.py $D/test.jsonl --models $N --default-think --out reports/v5_default.json > reports/v5_default.txt 2>> logs/compare_v5.err
venv/bin/python scripts/compare_models.py $D/confirm.jsonl --models $N --default-think --out reports/v5_confirm_default.json > reports/v5_confirm_default.txt 2>> logs/compare_v5.err
venv/bin/python scripts/compare_models.py $D/test.jsonl --models $N --out reports/v5_nothink.json > reports/v5_nothink.txt 2>> logs/compare_v5.err
venv/bin/python scripts/compare_models.py $D/confirm.jsonl --models $N --out reports/v5_confirm.json > reports/v5_confirm.txt 2>> logs/compare_v5.err
echo done > logs/v5.done
