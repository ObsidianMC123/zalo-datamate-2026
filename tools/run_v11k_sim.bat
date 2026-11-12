@echo off
REM 02/11/2026 toi: (1) ban phu v11k = v11 nhung 'Khach tra'/'khach mang tra' tinh nhu v10 (DATAMATE_KHACHTRA=0)
REM   (2) docker sim cho code v11 (tools\s80_docker_sim_v11.py), log logs\s82_docker_sim_v11.log
cd /d D:\workspacezalo
set PYTHONIOENCODING=utf-8
if not exist cache\public_v11k (
  mkdir cache\public_v11k
  copy /y cache\public_v11\* cache\public_v11k\ >nul
  del /q cache\public_v11k\dev_003.* cache\public_v11k\dev_011.* cache\public_v11k\dev_014.*
)
copy /y logs\public_test_checkpoint.json logs\public_test_checkpoint_pre_v11k.json >nul
set DATAMATE_KHACHTRA=0
py -X utf8 -u pipeline\predict.py --split C:\Users\PC\Downloads\public_test\public_test --cache cache\public_v11k --fresh --out submissions\public_v11k.jsonl > logs\public_v11k.log 2>&1
set DATAMATE_KHACHTRA=
copy /y logs\public_test_checkpoint.json logs\public_test_checkpoint_v11k.json >nul
py -X utf8 tools\s13_cmp_public.py public_v10.jsonl public_v11k.jsonl > logs\s13_cmp_public_v10_v11k.txt 2>&1
py -X utf8 tools\s13_cmp_public.py public_v11k.jsonl public_v11.jsonl > logs\s13_cmp_public_v11k_v11.txt 2>&1
echo [V11K-DONE] >> logs\public_v11k.log
echo ===== B: 5 biz nhu v8 (so thoi gian voi 294,7s), co calendar ===== > logs\s82_docker_sim_v11.log
py -X utf8 tools\s80_docker_sim_v11.py --picks biz_112,biz_116,biz_109,biz_122,biz_130 --tag b >> logs\s82_docker_sim_v11.log 2>&1
echo ===== C: nhu B, KHONG calendar.csv ===== >> logs\s82_docker_sim_v11.log
py -X utf8 tools\s80_docker_sim_v11.py --picks biz_112,biz_116,biz_109,biz_122,biz_130 --tag c --no-calendar >> logs\s82_docker_sim_v11.log 2>&1
echo ===== A: 4 biz cu, co calendar ===== >> logs\s82_docker_sim_v11.log
py -X utf8 tools\s80_docker_sim_v11.py --picks biz_104,biz_118,biz_124,biz_128 --tag a >> logs\s82_docker_sim_v11.log 2>&1
echo ===== D: 5 biz nhieu cau v11 khac v8 nhat (import/debt/shift/drug/mtd), co calendar ===== >> logs\s82_docker_sim_v11.log
py -X utf8 tools\s80_docker_sim_v11.py --picks biz_123,biz_119,biz_106,biz_120,biz_105 --tag d >> logs\s82_docker_sim_v11.log 2>&1
echo [DONE-MARKER] >> logs\s82_docker_sim_v11.log
