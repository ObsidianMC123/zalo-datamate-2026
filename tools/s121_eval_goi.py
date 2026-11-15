"""13/11/2026 v16: do them don vi 'goi' cho base-unit-quantity (datamate_rule_planner, tat DATAMATE_GOI=0).
  py -X utf8 tools\\s121_eval_goi.py > logs\\s121_eval_goi.txt
"""
import pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from datamate_rule_planner import norm  # noqa
from v16 import rewrites  # noqa
import s118_lib  # noqa


def affected(q):
    s = norm(q)
    return 'so goi' in s or 'bao nhieu goi' in s or any('gói' in a for a, _, _ in rewrites(q))


s118_lib.main(affected, 's121_goi_public.json')
