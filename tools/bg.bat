@echo off
REM Chay 1 script python nen: bg.bat <log> <script.py> [args...]  -> log co [DONE-MARKER] khi xong
cd /d D:\workspacezalo
set PYTHONIOENCODING=utf-8
set LOG=%1
shift
py -X utf8 -u %1 %2 %3 %4 %5 %6 %7 %8 %9 > %LOG% 2>&1
echo [DONE-MARKER] >> %LOG%
