@echo off
cd /d D:\workspacezalo
echo ===== A: 4 biz cu (nhu s15 v7), co calendar =====
py -X utf8 tools\s28_docker_sim_v8.py --picks biz_104,biz_118,biz_124,biz_128 --tag a
echo ===== B: 5 biz nhieu cau v8 (y-*), co calendar =====
py -X utf8 tools\s28_docker_sim_v8.py --picks biz_112,biz_116,biz_109,biz_122,biz_130 --tag b
echo ===== C: nhu B nhung KHONG co calendar.csv =====
py -X utf8 tools\s28_docker_sim_v8.py --picks biz_112,biz_116,biz_109,biz_122,biz_130 --tag c --no-calendar
echo [DONE-MARKER]
