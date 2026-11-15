#!/usr/bin/env bash
# No model training is performed (see README.md). This script reproduces the VERIFICATION evidence:
# it runs the packaged inference pipeline on the train split and scores it with the train answers.
#   bash /code/training_code/train.sh            # rules + Qwen3-4B (same settings as predict.sh)
#   DATAMATE_LLM=0 bash /code/training_code/train.sh   # rules only
set -euo pipefail
OUT=${OUT:-/tmp/train_check}
mkdir -p "$OUT" /tmp/dm_cache_train
cd /code
python3 pipeline/predict.py --split /code/training_code/data/train --cache /tmp/dm_cache_train \
  --out "$OUT/submission.jsonl" --log "$OUT/questions.jsonl" --fresh 2>&1 | tee "$OUT/run.log"
python3 /code/training_code/src/score_train.py "$OUT/submission.jsonl" | tee "$OUT/score.txt"
