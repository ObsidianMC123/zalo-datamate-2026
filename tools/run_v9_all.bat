@echo off
REM v9 (02/11/2026) = v8 + pipeline\extra3.py (cung ky thang truoc, TB 1 don, ca sang/chieu, thuoc ke don/hoat chat,
REM                  doanh thu nhan vien, cau chu quan -> unanswerable) + pipeline\sidecols.py (doc gio tao don / ma NV / danh muc thuoc)
REM Tat v9: set DATAMATE_V9=0 . Ban cu: pipeline\common.py.bak_v8, config\gate.json.bak_v8
cd /d D:\workspacezalo
set PYTHONIOENCODING=utf-8
copy /y logs\public_test_checkpoint.json logs\public_test_checkpoint_v8.json >nul
py -X utf8 -u pipeline\predict.py --split C:\Users\PC\Downloads\public_test\public_test --cache cache\public_v4b --fresh --out submissions\public_v9.jsonl > logs\public_v9.log 2>&1
py -X utf8 tools\s13_cmp_public.py public_v8.jsonl public_v9.jsonl > logs\s13_cmp_public_v8_v9.txt 2>&1
echo [PUBLIC-DONE] >> logs\public_v9.log
py -X utf8 -u tools\eval_biz.py all --cache cache\train_v4 --out logs\v9_train.jsonl > logs\v9_train.log 2>&1
py -X utf8 tools\s8_cmp_train.py logs/v8_train.jsonl logs/v9_train.jsonl > logs\s8_cmp_v8_v9.txt 2>&1
py -X utf8 tools\s17_gated_train_pa.py logs\v9_train.jsonl > logs\s17_v9_gated.txt 2>&1
py -X utf8 tools\s17_gated_train_pa.py logs\v8_train.jsonl config\gate.json.bak_v8 >> logs\s17_v9_gated.txt 2>&1
echo [DONE-MARKER] >> logs\public_v9.log
