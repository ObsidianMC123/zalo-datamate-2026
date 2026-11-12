@echo off
REM ===== DataMate: chạy toàn bộ phần CPU trên laptop =====
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
cd /d %~dp0
set TRAIN=C:\Users\PC\Downloads\train\train
set PUBLIC=C:\Users\PC\Downloads\public_test\public_test
py -m pip install -q openpyxl
echo [1/4] Cham pipeline tren TRAIN + sinh config\gate.json ...
py -u pipeline\evaluate_train.py --train %TRAIN% > logs\train_eval.log 2>&1 || goto :err
type logs\train_eval.log | findstr /c:"RAW" /c:"GATED"
echo [2/4] Du doan PUBLIC (chi luat + gate) ...
py -u pipeline\predict.py --split %PUBLIC% --out submissions\public_rule_gated.jsonl || goto :err
echo [3/4] Dong goi cho Colab ...
py pipeline\make_colab_bundle.py --train %TRAIN% --public %PUBLIC% || goto :err
echo [4/4] Sinh notebook Colab ...
py colab\build_notebook.py || goto :err
echo XONG. File nop ngay duoc: submissions\public_rule_gated.jsonl
echo Muon them Qwen: upload colab\zalo_colab_bundle.zip len Drive MyDrive\zalo\ roi mo colab\DataMate_Qwen3_T4.ipynb
exit /b 0
:err
echo LOI - xem logs\
exit /b 1
