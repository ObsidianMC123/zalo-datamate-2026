"""13/11/2026: do v19 (lo/han dung pos.sqlite) tren cau co tu han dung: train (so v14_train + gold), public (so public_v15).
  py -X utf8 tools\\s133_eval_v19.py -> logs\\s133_v19.json
"""
import pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'tools'))
import v19  # noqa
from s118_lib import main  # noqa


def affected(qtext):
    f = v19._A(qtext)
    return bool(v19._EXP.search(f) or re.search(r'\b(?:het hang|chay hang|dut hang)\b', f))


main(affected, 's133_v19.json', open_kinds=('k19-oos', 'k19-lot-nearest', 'k19-lot-value', 'k19-lot-items', 'k19-lot-nitems', 'k19-lot-nlots'))
