@echo off
REM v6 (01/11/2026 toi) = v5 + canon fallback + months. Cham train roi sinh public_v6.
cd /d D:\workspacezalo
set PYTHONIOENCODING=utf-8
py -X utf8 -u tools\eval_biz.py all --cache cache\train_v4 --out logs\v6_train.jsonl > logs\v6_train.log 2>&1
py -X utf8 -u pipeline\predict.py --split C:\Users\PC\Downloads\public_test\public_test --cache cache\public_v4b --fresh --out submissions\public_v6.jsonl > logs\public_v6.log 2>&1
py -X utf8 tools\s8_cmp_train.py logs/v5_train.jsonl logs/v6_train.jsonl > logs\s8_cmp_v5_v6.txt 2>&1
py -X utf8 tools\s9_cmp_public.py > logs\s9_cmp_public_v5_v6.txt 2>&1
echo [DONE-MARKER] >> logs\public_v6.log
