#!/bin/sh
# One training round of the 2B: train, package for Ollama, then repeat every test.
# Usage: scripts/run_rechly_round.sh ROUND [steps done] [adapter to resume]
cd "$(dirname "$0")/.." || exit 1
set -e
R=$1
N=rechly-v$R-2b
# macOS can stop GPU work when someone uses the Mac ("Impacting Interactivity"). Then go on from the last save.
# The learning rate continues where the cosine was.
DONE=${2:-0}; FROM=${3:-}; TRY=0
ITERS=$(sed -n "s/^iters: //p" configs/$N.yaml)
: > logs/$N.log
until [ "$DONE" -ge "$ITERS" ]; do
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
venv/bin/python scripts/package_rechly_v2.py --base Qwen/Qwen3.5-2B --adapter adapters/$N --name $N --official qwen3.5:2b > logs/v$R-package.log 2>&1
D=data/generated/rechly_v4
t() { venv/bin/python "$@" 2>> logs/compare_v$R.err; }
: > logs/compare_v$R.err
t scripts/eval_open.py --models $N --out reports/open_v$R.json > reports/open_v$R.txt
t scripts/compare_models.py $D/test.jsonl --models $N --default-think --out reports/v${R}_default.json > reports/v${R}_default.txt
t scripts/compare_models.py $D/confirm.jsonl --models $N --default-think --out reports/v${R}_confirm_default.json > reports/v${R}_confirm_default.txt
t scripts/compare_models.py $D/test.jsonl --models $N --out reports/v${R}_nothink.json > reports/v${R}_nothink.txt
t scripts/compare_models.py $D/confirm.jsonl --models $N --out reports/v${R}_confirm.json > reports/v${R}_confirm.txt
echo done > logs/v$R.done
