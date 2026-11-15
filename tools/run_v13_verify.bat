@echo off
REM v13 (12/11/2026): kiem public_v13/v13b lap tu checkpoint == chay predict.py that voi gate moi (cache public_v12 co san)
cd /d D:\workspacezalo
set PYTHONIOENCODING=utf-8
echo [START] %date% %time% > logs\run_v13.out
py -X utf8 -u pipeline\predict.py --split C:\Users\PC\Downloads\public_test\public_test --cache cache\public_v12 --gate config\gate_v13b.json --out submissions\public_v13b_run.jsonl > logs\public_v13b_run.log 2>&1
py -X utf8 tools\s13_cmp_public.py public_v13b.jsonl public_v13b_run.jsonl > logs\s13_cmp_v13b_build_vs_run.txt 2>&1
echo [DONE-MARKER] %date% %time% >> logs\run_v13.out
