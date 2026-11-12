"""Sinh colab/DataMate_Qwen3_T4.ipynb (chạy: py colab\\build_notebook.py)."""
import json, pathlib

cells = []
def md(s): cells.append({"cell_type": "markdown", "metadata": {}, "source": s.strip("\n")})
def code(s): cells.append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": s.strip("\n")})

md("""
# DataMate — Qwen3-4B (4-bit) trên Colab Tesla T4
Notebook này **chỉ** làm phần cần GPU: Qwen3-4B chuẩn hoá các câu hỏi mà pipeline luật (chạy trên laptop) đang bỏ qua,
rồi pipeline luật + SQLite tự tính đáp án. LLM **không** tự bịa số.

**Chuẩn bị (trên laptop):** chạy `RUN_ALL.bat` → có `colab\\zalo_colab_bundle.zip` → upload lên Google Drive vào `MyDrive/zalo/`.

**Trên Colab:** Runtime → Change runtime type → **T4 GPU** → Run all.
Kết quả: `MyDrive/zalo/qwen_extra_public.jsonl` → tải về để vào `D:\\workspacezalo\\submissions\\` → chạy `FINAL_MERGE.bat`.
""")
code("""
import torch, subprocess
assert torch.cuda.is_available(), 'Chưa có GPU: Runtime > Change runtime type > T4 GPU'
print(torch.cuda.get_device_name(0), round(torch.cuda.get_device_properties(0).total_memory/1024**3,1), 'GiB')
!pip -q install "transformers>=4.51,<5" "accelerate>=1.3" "bitsandbytes>=0.46" openpyxl
""")
code("""
from google.colab import drive
drive.mount('/content/drive')
BUNDLE='/content/drive/MyDrive/zalo/zalo_colab_bundle.zip'
!rm -rf /content/ws && mkdir -p /content/ws && unzip -q -o "$BUNDLE" -d /content/ws && ls /content/ws
""")
md("""
## Bước 1 — Đo độ an toàn trên TRAIN (có đáp án)
Chạy Qwen trên 150 câu train mà luật đang bỏ qua. Nếu dòng `DONE` có `answered:wrong` nhiều gần bằng `answered:correct`
thì **đừng** dùng Qwen cho public (mỗi câu sai bị trừ 1 điểm).
""")
code("""
%cd /content/ws
!python pipeline/qwen_rewrite.py --questions splits/train/questions.jsonl --answers splits/train/answers.jsonl \\
   --cache cache/train --ckpt logs/train_checkpoint.json --out /content/qwen_extra_train.jsonl --limit 150 | tail -n 25
""")
md("## Bước 2 — Chạy trên PUBLIC TEST (không có đáp án)")
code("""
%cd /content/ws
!python pipeline/qwen_rewrite.py --questions splits/public_test/questions.jsonl \\
   --cache cache/public_test --ckpt logs/public_test_checkpoint.json --out /content/qwen_extra_public.jsonl | tail -n 25
!cp /content/qwen_extra_public.jsonl /content/drive/MyDrive/zalo/ && echo 'Đã lưu MyDrive/zalo/qwen_extra_public.jsonl'
""")
nb = {"cells": cells, "metadata": {"accelerator": "GPU", "colab": {"gpuType": "T4", "provenance": []},
                                   "kernelspec": {"display_name": "Python 3", "name": "python3"},
                                   "language_info": {"name": "python"}},
      "nbformat": 4, "nbformat_minor": 0}
out = pathlib.Path(__file__).with_name("DataMate_Qwen3_T4.ipynb")
out.write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8")
print("wrote", out)
