@echo off
REM v9 (02/11/2026): do pipeline\extra3.py tren train + public (cau v8 abstain)
cd /d D:\workspacezalo
set PYTHONIOENCODING=utf-8
py -X utf8 -u tools\s37_eval_v9.py > logs\s37_v9_train.txt 2>&1
py -X utf8 -u tools\s37_eval_v9.py --public > logs\s37_v9_public.txt 2>&1
echo [DONE-MARKER] >> logs\s37_v9_public.txt
