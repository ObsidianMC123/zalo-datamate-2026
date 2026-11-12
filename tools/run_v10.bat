@echo off
REM v10 (02/11/2026): do imports.py + debt.py tren train + public, mo gate, ghep public_v10.jsonl
cd /d D:\workspacezalo
set PYTHONIOENCODING=utf-8
py -X utf8 -u tools\s51_eval_v10.py > logs\s51_v10_train.txt 2>&1
py -X utf8 -u tools\s51_eval_v10.py --public > logs\s51_v10_public.txt 2>&1
py -X utf8 -u tools\s55_make_v10.py > logs\s55_make_v10.txt 2>&1
echo [DONE-MARKER] >> logs\s55_make_v10.txt
