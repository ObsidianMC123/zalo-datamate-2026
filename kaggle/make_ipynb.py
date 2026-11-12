import json, pathlib
d = pathlib.Path(__file__).parent
src = (d / "kaggle_vote.py").read_text(encoding="utf-8")
nb = {
    "cells": [{"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [],
               "source": src.splitlines(keepends=True)}],
    "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                 "language_info": {"name": "python"}},
    "nbformat": 4, "nbformat_minor": 4,
}
out = d / "DataMate_vote_kaggle.ipynb"
out.write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8")
compile(src, "kaggle_vote.py", "exec")
print(out, out.stat().st_size, "OK")
