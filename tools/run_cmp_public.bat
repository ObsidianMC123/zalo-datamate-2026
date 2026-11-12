@echo off
cd /d D:\workspacezalo
set PYTHONIOENCODING=utf-8
if not exist cache\public_v4 mkdir cache\public_v4
del /q cache\public_v4\*.sqlite 2>nul
py -X utf8 -u tools\compare_public_db.py > logs\cmp_public.log 2>&1
echo [DONE-MARKER] >> logs\cmp_public.log
