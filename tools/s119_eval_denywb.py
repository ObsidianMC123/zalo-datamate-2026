"""13/11/2026 v16: do tac dong DENY_ALL khop nguyen tu (common.intent_guard; "so lon" chua "so lo", ...).
Chon cau ma luat cu (chuoi con) chan ma luat moi KHONG chan -> chay predict_one + gate -> so gold (train) / v15 (public).
  py -X utf8 tools\\s119_eval_denywb.py > logs\\s119_eval_denywb.txt
"""
import pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from datamate_rule_planner import norm  # noqa
from common import DENY_ALL, _DENY_RE  # noqa
import s118_lib  # noqa


def affected(q):
    s = norm(q)
    return any(x in s for x in DENY_ALL) and not _DENY_RE.search(s)


s118_lib.main(affected, 's119_denywb_public.json')
