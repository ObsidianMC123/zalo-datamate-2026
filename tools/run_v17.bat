@echo off
REM 13/11/2026 v17 = v16 + datamate\extended_templates.py bo dong "Phi phuc vu" khi dem products-min-orders (tat DATAMATE_NOFEE=0)
REM   + config\gate.json = gate_v17.json (mo products-min-orders; ban cu config\gate.json.bak_v17)
REM   chi chay public (train do bang tools\s124_eval_pmo.py). Xong khi logs\run_v17.out co [DONE-MARKER]
cd /d D:\workspacezalo
set PYTHONIOENCODING=utf-8
echo [START] %date% %time% > logs\run_v17.out
py -X utf8 -u pipeline\predict.py --split C:\Users\PC\Downloads\public_test\public_test --cache cache\public_v14 --out submissions\public_v17.jsonl --fresh > logs\public_v17.log 2>&1
copy /y logs\public_test_checkpoint.json logs\public_test_checkpoint_v17.json >nul
py -X utf8 tools\s13_cmp_public.py public_v16.jsonl public_v17.jsonl > logs\s13_cmp_v16_v17.txt 2>&1
echo [DONE-MARKER] %date% %time% >> logs\run_v17.out
