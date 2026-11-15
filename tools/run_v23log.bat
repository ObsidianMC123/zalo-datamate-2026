@echo off
REM 15/11/2026: kiem predict.py ban log BTC (elapsed_ms/thinking/code/output, ghi bai sau moi doanh nghiep).
REM Giong het run_v22.bat (cau viet lai AI doc tu kaggle\rewrite_out.jsonl, KHONG chay model tren laptop),
REM chi them --log. Ky vong: submissions\public_v23log.jsonl GIONG HET public_v22.jsonl.
cd /d D:\workspacezalo
set PYTHONIOENCODING=utf-8
set DATAMATE_LLM_CACHE=D:\workspacezalo\kaggle\rewrite_out.jsonl
set DATAMATE_LLM_PROMPT=p1
echo [START] %date% %time% > logs\run_v23log.out
py -X utf8 -u pipeline\predict.py --split C:\Users\PC\Downloads\public_test\public_test --cache cache\public_v14 --out submissions\public_v23log.jsonl --log logs\v23log\questions.jsonl --fresh > logs\public_v23log.log 2>&1
echo exit %errorlevel% >> logs\run_v23log.out
fc /b submissions\public_v22.jsonl submissions\public_v23log.jsonl > nul && echo SAME_AS_V22 >> logs\run_v23log.out || echo DIFF_FROM_V22 >> logs\run_v23log.out
echo [DONE-MARKER] %date% %time% >> logs\run_v23log.out
