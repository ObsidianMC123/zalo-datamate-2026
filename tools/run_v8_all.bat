@echo off
REM v8 (02/11/2026) = v7 + pipeline\extra2.py (nhom hang theo danh muc, don/ngay >= X tien, dip Tet, tieng dia phuong)
REM                 + viec 6 health_veto. Tat v8: set DATAMATE_V8=0 ; chi tat health: set DATAMATE_HEALTH=0
REM Ban cu: pipeline\common.py.bak_v7, config\gate.json.bak_v7
cd /d D:\workspacezalo
set PYTHONIOENCODING=utf-8
py -X utf8 -u tools\s26_eval_v8.py > logs\s26_v8_train.txt 2>&1
py -X utf8 -u tools\s26_eval_v8.py --public > logs\s26_v8_public.txt 2>&1
py -X utf8 -u tools\eval_biz.py all --cache cache\train_v4 --out logs\v8_train.jsonl > logs\v8_train.log 2>&1
py -X utf8 -u pipeline\predict.py --split C:\Users\PC\Downloads\public_test\public_test --cache cache\public_v4b --fresh --out submissions\public_v8.jsonl > logs\public_v8.log 2>&1
py -X utf8 tools\s8_cmp_train.py logs/v7_train.jsonl logs/v8_train.jsonl > logs\s8_cmp_v7_v8.txt 2>&1
echo [DONE-MARKER] >> logs\public_v8.log
