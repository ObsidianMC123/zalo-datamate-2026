"""13/11/2026: do v20 (mat hang dung dau trong nhom) tren cau co 'nhom' + 'mat hang/mon nao' + 'nhat'.
  py -X utf8 tools\\s136_eval_v20.py -> logs\\s136_v20.json
"""
import pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'tools'))
import v15  # noqa
from s118_lib import main  # noqa


def affected(qtext):
    s = v15._A(qtext)
    return bool(re.search(r'\bnhom\b', s) and re.search(r'\b(?:mat hang|mon|san pham|sp|hang) nao\b', s) and re.search(r'\bnhat\b', s))


main(affected, 's136_v20.json', open_kinds=('k20-grp-top',))
