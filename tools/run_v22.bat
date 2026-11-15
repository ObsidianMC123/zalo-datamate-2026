@echo off
REM 15/11/2026 v22 = v20 luat + pipeline\v22.py (unanswerable: gioi tinh/dia chi khach, thang ngoai du lieu; DATAMATE_V22)
REM   + buoc AI tu dong: cau viet lai Qwen3-4B (Kaggle, prompt p1, greedy) doc tu kaggle\rewrite_out.jsonl
REM     (DATAMATE_LLM_CACHE) -> llm_guard -> luat -> gate -> cross_guard (loc tu dong thay loc tay v21).
REM   Ban cu: pipeline\common.py.bak_v21, pipeline\predict.py.bak_v21, config\gate.json.bak_v21
REM   Xong khi logs\run_v22.out co [DONE-MARKER]
cd /d D:\workspacezalo
set PYTHONIOENCODING=utf-8
set DATAMATE_LLM_CACHE=D:\workspacezalo\kaggle\rewrite_out.jsonl
set DATAMATE_LLM_PROMPT=p1
echo [START] %date% %time% > logs\run_v22.out
py -X utf8 -u pipeline\predict.py --split C:\Users\PC\Downloads\public_test\public_test --cache cache\public_v14 --out submissions\public_v22.jsonl --fresh > logs\public_v22.log 2>&1
copy /y logs\public_test_checkpoint.json logs\public_test_checkpoint_v22.json >nul
py -X utf8 tools\s13_cmp_public.py public_v21.jsonl public_v22.jsonl > logs\s13_cmp_v21_v22.txt 2>&1
echo [DONE-MARKER] %date% %time% >> logs\run_v22.out
