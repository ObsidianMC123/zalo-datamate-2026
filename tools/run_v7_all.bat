@echo off
REM v7 (01/11/2026) = v6 + pipeline\extra.py (sua loi go telex + x-revenue/x-top-spender(s)/x-cust-min-orders/x-unit-qty).
REM Tat v7: set DATAMATE_EXTRA=0. Ban cu: pipeline\common.py.bak_v6, config\gate.json.bak_v6
cd /d D:\workspacezalo
set PYTHONIOENCODING=utf-8
py -X utf8 -u tools\eval_biz.py all --cache cache\train_v4 --out logs\v7_train.jsonl > logs\v7_train.log 2>&1
py -X utf8 -u pipeline\predict.py --split C:\Users\PC\Downloads\public_test\public_test --cache cache\public_v4b --fresh --out submissions\public_v7.jsonl > logs\public_v7.log 2>&1
py -X utf8 tools\s8_cmp_train.py logs/v6_train.jsonl logs/v7_train.jsonl > logs\s8_cmp_v6_v7.txt 2>&1
echo [DONE-MARKER] >> logs\public_v7.log
