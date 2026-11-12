@echo off
REM v6 (01/11/2026 toi): sinh public_v6 = v5 + fallback canon (pipeline\canon.py) + doanh thu nhieu thang (pipeline\months.py)
cd /d D:\workspacezalo
set PYTHONIOENCODING=utf-8
py -X utf8 -u pipeline\predict.py --split C:\Users\PC\Downloads\public_test\public_test --cache cache\public_v4b --fresh --out submissions\public_v6.jsonl > logs\public_v6.log 2>&1
echo [DONE-MARKER] >> logs\public_v6.log
