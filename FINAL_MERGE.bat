@echo off
REM Ghep ket qua Qwen tu Colab (submissions\qwen_extra_public.jsonl) vao file nop.
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
cd /d %~dp0
py -u pipeline\predict.py --split C:\Users\PC\Downloads\public_test\public_test --extra submissions\qwen_extra_public.jsonl --out submissions\public_rule_gated_qwen.jsonl
