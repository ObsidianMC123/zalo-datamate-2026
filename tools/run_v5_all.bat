@echo off
REM v5 (02/11/2026) = v4 + luat doi gia (datamate\price_change.py). Cham train (cache train_v4 da co) roi sinh public_v5.
cd /d D:\workspacezalo
set PYTHONIOENCODING=utf-8
py -X utf8 -u tools\eval_biz.py all --cache cache\train_v4 --out logs\v5_train.jsonl > logs\v5_train.log 2>&1
py -X utf8 -u pipeline\predict.py --split C:\Users\PC\Downloads\public_test\public_test --cache cache\public_v4b --fresh --out submissions\public_v5.jsonl > logs\public_v5.log 2>&1
echo [DONE-MARKER] >> logs\public_v5.log
