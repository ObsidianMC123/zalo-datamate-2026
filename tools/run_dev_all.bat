@echo off
REM Cham lai TOAN BO train voi cache rieng cache\train_dev (dung ban adapter dang sua). Log: logs\dev_eval_all.log
cd /d D:\workspacezalo
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
if not exist cache\train_dev mkdir cache\train_dev
del /q cache\train_dev\*.sqlite 2>nul
py -X utf8 -u tools\eval_biz.py all --out logs\dev_eval_all.jsonl > logs\dev_eval_all.log 2>&1
echo [DONE-MARKER] >> logs\dev_eval_all.log
