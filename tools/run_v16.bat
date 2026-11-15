@echo off
REM 13/11/2026 v16 (sau public v15 +0.54000):
REM   strict_guard: product-inventory khop nguyen tu ("ton" trong "tong"/"Boston"/"Pharmaton")  tat DATAMATE_PINV=0
REM   common.intent_guard: DENY_ALL khop nguyen tu ("so lon" chua "so lo")                    tat DATAMATE_DENYWB=0
REM   pipeline\v16.py: viet lai cau (khach mua nhieu don nhat / tong so goi-chai-lon-ly / ly size M-L) tat DATAMATE_V16=0
REM   datamate_rule_planner: them don vi "goi" cho base-unit-quantity                         tat DATAMATE_GOI=0
REM   ban cu: *.bak_v15 ; cache giu nguyen public_v14 / train_v14 (adapter khong doi)
REM   xong khi logs\run_v16.out co [DONE-MARKER]
cd /d D:\workspacezalo
set PYTHONIOENCODING=utf-8
echo [START] %date% %time% > logs\run_v16.out
copy /y logs\public_test_checkpoint.json logs\public_test_checkpoint_pre_v16.json >nul
start "" /b cmd /c "py -X utf8 -u tools\eval_biz.py biz_101,biz_102,biz_103,biz_104,biz_105,biz_106,biz_107,biz_108,biz_109,biz_110 --cache cache\train_v14 --out logs\v16_train_p1.jsonl > logs\v16_train_p1.log 2>&1 & echo P1-DONE >> logs\run_v16.out"
start "" /b cmd /c "py -X utf8 -u tools\eval_biz.py biz_111,biz_112,biz_113,biz_114,biz_115,biz_116,biz_117,biz_118,biz_119,biz_120 --cache cache\train_v14 --out logs\v16_train_p2.jsonl > logs\v16_train_p2.log 2>&1 & echo P2-DONE >> logs\run_v16.out"
start "" /b cmd /c "py -X utf8 -u tools\eval_biz.py biz_121,biz_122,biz_123,biz_124,biz_125,biz_126,biz_127,biz_128,biz_129,biz_130 --cache cache\train_v14 --out logs\v16_train_p3.jsonl > logs\v16_train_p3.log 2>&1 & echo P3-DONE >> logs\run_v16.out"
py -X utf8 -u pipeline\predict.py --split C:\Users\PC\Downloads\public_test\public_test --cache cache\public_v14 --out submissions\public_v16.jsonl --fresh > logs\public_v16.log 2>&1
copy /y logs\public_test_checkpoint.json logs\public_test_checkpoint_v16.json >nul
py -X utf8 tools\s13_cmp_public.py public_v15.jsonl public_v16.jsonl > logs\s13_cmp_v15_v16.txt 2>&1
echo [PUBLIC-DONE] %date% %time% >> logs\run_v16.out
:wait
ping -n 31 127.0.0.1 >nul
find /c "-DONE" logs\run_v16.out | find ": 4" >nul || goto wait
copy /b logs\v16_train_p1.jsonl + logs\v16_train_p2.jsonl + logs\v16_train_p3.jsonl logs\v16_train.jsonl >nul
py -X utf8 tools\s8_cmp_train.py logs/v14_train.jsonl logs/v16_train.jsonl > logs\s8_cmp_v14_v16.txt 2>&1
py -X utf8 tools\s17_gated_train_pa.py logs\v16_train.jsonl > logs\s17_v16_gated.txt 2>&1
echo [DONE-MARKER] %date% %time% >> logs\run_v16.out
