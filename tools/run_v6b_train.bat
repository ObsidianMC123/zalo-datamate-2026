@echo off
REM v6 (01/11/2026 toi) = v5 + fallback chuan hoa tieng long (pipeline\canon.py). Cham train.
cd /d D:\workspacezalo
set PYTHONIOENCODING=utf-8
py -X utf8 -u tools\eval_biz.py all --cache cache\train_v4 --out logs\v6b_train.jsonl > logs\v6b_train.log 2>&1
echo [DONE-MARKER] >> logs\v6b_train.log
