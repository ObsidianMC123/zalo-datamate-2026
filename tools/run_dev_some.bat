@echo off
REM Cham nhanh vai biz voi cache rieng cache\train_dev2. Dung: run_dev_some.bat biz_123,biz_130
cd /d D:\workspacezalo
set PYTHONIOENCODING=utf-8
py -X utf8 -u tools\eval_biz.py %1 --cache cache\train_dev2 --rebuild --out logs\dev_eval2.jsonl > logs\dev_eval2.log 2>&1
echo [DONE-MARKER] >> logs\dev_eval2.log
