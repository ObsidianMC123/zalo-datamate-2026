@echo off
REM 13/11/2026: chay lai v14 sau khi run_v14.bat / run_v14_train.bat bi ngat luc ~19:05 12/11 (mat ket noi).
REM   public: TIEP TUC checkpoint (khong --fresh; code khong doi tu 18:57) -> submissions\public_v14.jsonl
REM   train : chia 3 phan chay song song -> logs\v14_train_p1..3.jsonl -> gop logs\v14_train.jsonl
REM   xong khi logs\run_v14r.out co [DONE-MARKER]
cd /d D:\workspacezalo
set PYTHONIOENCODING=utf-8
if not exist cache\train_v14 mkdir cache\train_v14
echo [START] %date% %time% > logs\run_v14r.out
start "" /b cmd /c "py -X utf8 -u tools\eval_biz.py biz_101,biz_102,biz_103,biz_104,biz_105,biz_106,biz_107,biz_108,biz_109,biz_110 --cache cache\train_v14 --out logs\v14_train_p1.jsonl > logs\v14_train_p1.log 2>&1 & echo P1-DONE >> logs\run_v14r.out"
start "" /b cmd /c "py -X utf8 -u tools\eval_biz.py biz_111,biz_112,biz_113,biz_114,biz_115,biz_116,biz_117,biz_118,biz_119,biz_120 --cache cache\train_v14 --out logs\v14_train_p2.jsonl > logs\v14_train_p2.log 2>&1 & echo P2-DONE >> logs\run_v14r.out"
start "" /b cmd /c "py -X utf8 -u tools\eval_biz.py biz_121,biz_122,biz_123,biz_124,biz_125,biz_126,biz_127,biz_128,biz_129,biz_130 --cache cache\train_v14 --out logs\v14_train_p3.jsonl > logs\v14_train_p3.log 2>&1 & echo P3-DONE >> logs\run_v14r.out"
py -X utf8 -u pipeline\predict.py --split C:\Users\PC\Downloads\public_test\public_test --cache cache\public_v14 --out submissions\public_v14.jsonl > logs\public_v14_resume.log 2>&1
copy /y logs\public_test_checkpoint.json logs\public_test_checkpoint_v14.json >nul
py -X utf8 tools\s13_cmp_public.py public_v13c.jsonl public_v14.jsonl > logs\s13_cmp_v13c_v14.txt 2>&1
echo [PUBLIC-DONE] %date% %time% >> logs\run_v14r.out
:wait
ping -n 31 127.0.0.1 >nul
find /c "-DONE" logs\run_v14r.out | find ": 4" >nul || goto wait
copy /b logs\v14_train_p1.jsonl + logs\v14_train_p2.jsonl + logs\v14_train_p3.jsonl logs\v14_train.jsonl >nul
py -X utf8 tools\s8_cmp_train.py logs/v12_train.jsonl logs/v14_train.jsonl > logs\s8_cmp_v12_v14.txt 2>&1
py -X utf8 tools\s17_gated_train_pa.py logs\v14_train.jsonl > logs\s17_v14_gated.txt 2>&1
echo [DONE-MARKER] %date% %time% >> logs\run_v14r.out
