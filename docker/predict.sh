#!/usr/bin/env bash
# Entry point theo yêu cầu BTC: đọc /data (read-only), ghi /result/submission.jsonl + /result/logs/
# 15/11/2026: log từng câu (id, answer, elapsed_ms, thinking, code, inputs, output) -> /result/logs/questions.jsonl
set -euo pipefail
mkdir -p /result/logs /tmp/dm_cache
cd /code
export DATAMATE_LLM_LOG=${DATAMATE_LLM_LOG:-/result/logs/llama_server.log}
python3 pipeline/predict.py --split /data --cache /tmp/dm_cache --out /result/submission.jsonl \
  --log /result/logs/questions.jsonl 2>&1 | tee /result/logs/run.log
# trạng thái thô từng câu (pred, kind, info/sql, câu viết lại của model)
cp logs/*_checkpoint.json /result/logs/ 2>/dev/null || true
