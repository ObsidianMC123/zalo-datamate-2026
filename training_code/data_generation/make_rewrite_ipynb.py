"""15/11/2026: dong goi kaggle_rewrite.py + llm_todo.jsonl + prompt -> kaggle\\DataMate_rewrite_kaggle.ipynb (1 o).
  py -X utf8 kaggle\\make_rewrite_ipynb.py   (Kaggle: File > Import Notebook, GPU T4, Internet ON, Save & Run All)
"""
import base64, gzip, json, pathlib, sys
K = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(K.parent / "pipeline"))
from llm_prompts import SYS_P1, SYS_P2
assert SYS_P1 and SYS_P2
src = (K / "kaggle_rewrite.py").read_text(encoding="utf-8")
b64 = base64.b64encode(gzip.compress((K / "llm_todo.jsonl").read_bytes(), 9)).decode()
src = src.replace('"__TODO_B64__"', json.dumps(b64)).replace("__SYS_P1__", repr(SYS_P1)).replace("__SYS_P2__", repr(SYS_P2))
compile(src, "cell", "exec")
nb = {"cells": [{"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [],
                 "source": src.splitlines(keepends=True)}],
      "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                   "language_info": {"name": "python"}},
      "nbformat": 4, "nbformat_minor": 4}
out = K / "DataMate_rewrite_kaggle.ipynb"
out.write_text(json.dumps(nb, ensure_ascii=False), encoding="utf-8")
print(out, out.stat().st_size, "bytes, todo b64", len(b64))
