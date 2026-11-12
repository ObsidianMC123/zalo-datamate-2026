@echo off
REM v11 (02/11/2026): v10 + pipeline\v11.py (gp11 lai gop, repair so sua xe, phone cua hang dien thoai)
REM   + datamate\solver.py status(): 'Khach tra' (dev_003), 'khach mang tra' (dev_011, dev_014) = don tra hang
REM   cache moi cache\public_v11 (dung lai public_v4b, dung lai DB 3 biz tren). Tat v11: set DATAMATE_V11=0
REM   ban cu: pipeline\common.py.bak_v10, config\gate.json.bak_v10, datamate\solver.py.bak_v10
cd /d D:\workspacezalo
set PYTHONIOENCODING=utf-8
if not exist cache\public_v11 (
  mkdir cache\public_v11
  copy /y cache\public_v4b\* cache\public_v11\ >nul
  del /q cache\public_v11\dev_003.* cache\public_v11\dev_011.* cache\public_v11\dev_014.*
)
copy /y logs\public_test_checkpoint.json logs\public_test_checkpoint_v10.json >nul
py -X utf8 -u pipeline\predict.py --split C:\Users\PC\Downloads\public_test\public_test --cache cache\public_v11 --fresh --out submissions\public_v11.jsonl > logs\public_v11.log 2>&1
copy /y logs\public_test_checkpoint.json logs\public_test_checkpoint_v11.json >nul
py -X utf8 tools\s13_cmp_public.py public_v10.jsonl public_v11.jsonl > logs\s13_cmp_public_v10_v11.txt 2>&1
py -X utf8 -u pipeline\predict.py --split C:\Users\PC\Downloads\public_test\public_test --cache cache\public_v11 --gate config\gate_v11b.json --out submissions\public_v11b.jsonl > logs\public_v11b.log 2>&1
py -X utf8 tools\s13_cmp_public.py public_v11.jsonl public_v11b.jsonl > logs\s13_cmp_public_v11_v11b.txt 2>&1
echo [PUBLIC-DONE] >> logs\public_v11.log
py -X utf8 -u tools\eval_biz.py all --cache cache\train_v4 --out logs\v11_train.jsonl > logs\v11_train.log 2>&1
py -X utf8 tools\s8_cmp_train.py logs/v9_train.jsonl logs/v11_train.jsonl > logs\s8_cmp_v9_v11.txt 2>&1
py -X utf8 tools\s17_gated_train_pa.py logs\v11_train.jsonl > logs\s17_v11_gated.txt 2>&1
echo [DONE-MARKER] >> logs\public_v11.log
