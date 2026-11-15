"""13/11/2026 v17: products-min-orders bo dong "Phi phuc vu" + thu MO gate. Cau anh huong = cau co "N don" + mat hang/mon/san pham.
  py -X utf8 tools\\s124_eval_pmo.py > logs\\s124_eval_pmo.txt
"""
import pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from datamate_rule_planner import norm  # noqa
import s118_lib  # noqa


def affected(q):
    s = norm(q)
    return bool(re.search(r'\b(?:mat hang|mat hangf|san pham|mon|sp)\b', s)) and bool(re.search(r'\b\d+\s+(?:don|dh)\b', s))


s118_lib.main(affected, 's124_pmo_public.json', open_kinds=('products-min-orders',))
