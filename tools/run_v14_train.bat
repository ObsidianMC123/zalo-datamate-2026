@echo off
REM v14 (12/11/2026) - PHAN TRAIN (xem tools\run_v14.bat). Xong khi logs\run_v14_train.out co [DONE-MARKER]
cd /d D:\workspacezalo
set PYTHONIOENCODING=utf-8
if not exist cache\train_v14 mkdir cache\train_v14
echo [START] %date% %time% > logs\run_v14_train.out
py -X utf8 -u tools\eval_biz.py all --cache cache\train_v14 --out logs\v14_train.jsonl > logs\v14_train.log 2>&1
py -X utf8 tools\s8_cmp_train.py logs/v12_train.jsonl logs/v14_train.jsonl > logs\s8_cmp_v12_v14.txt 2>&1
py -X utf8 tools\s17_gated_train_pa.py logs\v14_train.jsonl > logs\s17_v14_gated.txt 2>&1
echo [DONE-MARKER] %date% %time% >> logs\run_v14_train.out
