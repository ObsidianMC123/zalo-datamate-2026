@echo off
REM Adapter v4 (01/11/2026): cham TOAN BO train voi cache rieng cache\train_v4. Log: logs\v4_train.log, chi tiet logs\v4_train.jsonl
cd /d D:\workspacezalo
set PYTHONIOENCODING=utf-8
if not exist cache\train_v4 mkdir cache\train_v4
del /q cache\train_v4\*.sqlite 2>nul
py -X utf8 -u tools\eval_biz.py all --cache cache\train_v4 --out logs\v4_train.jsonl > logs\v4_train.log 2>&1
echo [DONE-MARKER] >> logs\v4_train.log
