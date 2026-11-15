@echo off
REM v15 (13/11/2026): chay lai predict.py (code + config\gate.json hien tai = gate_v15) tren public, cache public_v14
REM   -> submissions\public_v15_run.jsonl, so voi submissions\public_v15.jsonl (dung bang s112) phai 0 cau khac.
REM   xong khi logs\run_v15_verify.out co [DONE-MARKER]
cd /d D:\workspacezalo
set PYTHONIOENCODING=utf-8
echo [START] %date% %time% > logs\run_v15_verify.out
copy /y logs\public_test_checkpoint.json logs\public_test_checkpoint_pre_v15.json >nul
py -X utf8 -u pipeline\predict.py --split C:\Users\PC\Downloads\public_test\public_test --cache cache\public_v14 --fresh --out submissions\public_v15_run.jsonl > logs\public_v15_run.log 2>&1
copy /y logs\public_test_checkpoint.json logs\public_test_checkpoint_v15.json >nul
py -X utf8 tools\s13_cmp_public.py public_v15.jsonl public_v15_run.jsonl > logs\s13_cmp_v15_vs_run.txt 2>&1
py -X utf8 tools\s13_cmp_public.py public_v14.jsonl public_v15_run.jsonl > logs\s13_cmp_v14_v15run.txt 2>&1
echo [DONE-MARKER] %date% %time% >> logs\run_v15_verify.out
