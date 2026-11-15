@echo off
REM v12 (12/11/2026): v11 + datamate\solver.py EN_HEADER alias (cot tieng Anh) + bo store khong don nao co tien
REM   tat: set DATAMATE_ENHDR=0 ; ban cu datamate\solver.py.bak_v12
REM   cache MOI rong (cache\public_v12, cache\train_v12) de DB build lai bang solver v12
cd /d D:\workspacezalo
set PYTHONIOENCODING=utf-8
if not exist cache\public_v12 mkdir cache\public_v12
if not exist cache\train_v12 mkdir cache\train_v12
copy /y logs\public_test_checkpoint.json logs\public_test_checkpoint_pre_v12.json >nul
echo [START] %date% %time% > logs\run_v12.out
py -X utf8 -u pipeline\predict.py --split C:\Users\PC\Downloads\public_test\public_test --cache cache\public_v12 --fresh --out submissions\public_v12.jsonl > logs\public_v12.log 2>&1
copy /y logs\public_test_checkpoint.json logs\public_test_checkpoint_v12.json >nul
py -X utf8 tools\s13_cmp_public.py public_v11.jsonl public_v12.jsonl > logs\s13_cmp_public_v11_v12.txt 2>&1
echo [PUBLIC-DONE] %date% %time% >> logs\run_v12.out
py -X utf8 -u tools\eval_biz.py all --cache cache\train_v12 --out logs\v12_train.jsonl > logs\v12_train.log 2>&1
py -X utf8 tools\s8_cmp_train.py logs/v11_train.jsonl logs/v12_train.jsonl > logs\s8_cmp_v11_v12.txt 2>&1
py -X utf8 tools\s17_gated_train_pa.py logs\v12_train.jsonl > logs\s17_v12_gated.txt 2>&1
echo [DONE-MARKER] %date% %time% >> logs\run_v12.out
