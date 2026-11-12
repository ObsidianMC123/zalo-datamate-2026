#!/usr/bin/env bash
# Entry point theo yêu cầu BTC: đọc /data (read-only), ghi /result/submission.jsonl + /result/logs/
set -euo pipefail
mkdir -p /result/logs /tmp/dm_cache
cd /app
python3 pipeline/predict.py --split /data --cache /tmp/dm_cache --out /result/submission.jsonl 2>&1 | tee /result/logs/run.log
# log từng câu (id, answer, kind, sql) nằm trong checkpoint
cp logs/*_checkpoint.json /result/logs/ 2>/dev/null || true
