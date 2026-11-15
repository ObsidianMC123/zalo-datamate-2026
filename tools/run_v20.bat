@echo off
REM 13/11/2026 v20 = v18 + pipeline\v20.py (top mat hang trong nhom, DATAMATE_V20) + v16 R6 (products-min-orders long). Truoc do: v18 = v17 + pipeline\v18.py (mat hang e, DATAMATE_V18) + pipeline\v19.py (lo/han dung + het hang pos.sqlite, DATAMATE_V19)
REM   + v16 R5 (thang viet tat -> best-revenue-day / group-revenue, DATAMATE_R5). gate.json = gate_v18.json (bak gate.json.bak_v18)
REM   Xong khi logs\run_v20.out co [DONE-MARKER]
cd /d D:\workspacezalo
set PYTHONIOENCODING=utf-8
echo [START] %date% %time% > logs\run_v20.out
py -X utf8 -u pipeline\predict.py --split C:\Users\PC\Downloads\public_test\public_test --cache cache\public_v14 --out submissions\public_v20.jsonl --fresh > logs\public_v20.log 2>&1
copy /y logs\public_test_checkpoint.json logs\public_test_checkpoint_v20.json >nul
py -X utf8 tools\s13_cmp_public.py public_v17.jsonl public_v20.jsonl > logs\s13_cmp_v17_v20.txt 2>&1
echo [DONE-MARKER] %date% %time% >> logs\run_v20.out

