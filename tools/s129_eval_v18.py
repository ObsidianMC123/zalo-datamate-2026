"""13/11/2026: do v18 (mat hang e) tren cau bi anh huong: train (so v14_train + gold) va public (so public_v15).
  py -X utf8 tools\\s129_eval_v18.py  -> logs\\s129_v18.json (du doan public cua cau bi anh huong)
Cau bi anh huong = v18 tra ve ket qua tren DB (kiem bang ham build_v18 voi db that).
"""
import pathlib, sys, re
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'tools'))
import v18  # noqa
from s118_lib import main  # noqa


def affected(qtext):
    f = v18._A(qtext)
    return bool(v18._DEAD.search(f) and v18._ITEM.search(f) and v18._CNT.search(f) and not v18._BAD.search(f))


main(affected, 's129_v18.json', open_kinds=('k18-dead-items',))
