@echo off
REM v14 (12/11/2026, sau public v13c +0.50100) - PHAN PUBLIC (phan train: tools\run_v14_train.bat, chay song song)
REM   pipeline\v14.py (doanh thu nhieu thang viet la: k14-list/best/increase/chain; tat DATAMATE_V14=0)
REM   + datamate\price_change.py tu dong nghia ten mon (lac/dau phong, lon/heo, ran/chien, trat/to...; tat DATAMATE_PC3=0)
REM   + common.py gop ten mat hang chi khac hoa/thuong/dau (tat DATAMATE_PNAME=0) -> cache MOI public_v14, train_v14
REM   gate: config\gate.json = gate_v14.json (ban cu config\gate.json.bak_v13c); code cu *.bak_v13c
REM   xong khi logs\run_v14.out co [DONE-MARKER]
cd /d D:\workspacezalo
set PYTHONIOENCODING=utf-8
if not exist cache\public_v14 mkdir cache\public_v14
copy /y logs\public_test_checkpoint_pre_v14.json logs\public_test_checkpoint_pre_v14_keep.json >nul
echo [START] %date% %time% > logs\run_v14.out
py -X utf8 -u pipeline\predict.py --split C:\Users\PC\Downloads\public_test\public_test --cache cache\public_v14 --fresh --out submissions\public_v14.jsonl > logs\public_v14.log 2>&1
copy /y logs\public_test_checkpoint.json logs\public_test_checkpoint_v14.json >nul
py -X utf8 tools\s13_cmp_public.py public_v13c.jsonl public_v14.jsonl > logs\s13_cmp_v13c_v14.txt 2>&1
echo [DONE-MARKER] %date% %time% >> logs\run_v14.out
