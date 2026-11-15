@echo off
REM v13 (12/11/2026): chay LAI TOAN BO public voi config\gate.json = gate_v13b.json (giong Docker: predict.py khong --gate)
REM   ban cu: config\gate.json.bak_v13 ; cache MOI cache\public_v13 ; checkpoint cu luu logs\public_test_checkpoint_pre_v13.json
REM   xong khi logs\run_v13_full.out co [DONE-MARKER]; ket qua so sanh: logs\s13_cmp_v13b_vs_full.txt (phai 0 cau doi)
cd /d D:\workspacezalo
set PYTHONIOENCODING=utf-8
if not exist cache\public_v13 mkdir cache\public_v13
copy /y logs\public_test_checkpoint.json logs\public_test_checkpoint_pre_v13.json >nul
echo [START] %date% %time% > logs\run_v13_full.out
py -X utf8 -u pipeline\predict.py --split C:\Users\PC\Downloads\public_test\public_test --cache cache\public_v13 --fresh --out submissions\public_v13_full.jsonl > logs\public_v13_full.log 2>&1
copy /y logs\public_test_checkpoint.json logs\public_test_checkpoint_v13.json >nul
py -X utf8 tools\s13_cmp_public.py public_v13b.jsonl public_v13_full.jsonl > logs\s13_cmp_v13b_vs_full.txt 2>&1
echo [DONE-MARKER] %date% %time% >> logs\run_v13_full.out
