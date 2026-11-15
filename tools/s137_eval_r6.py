"""13/11/2026: do v16-R6 (chuan hoa thang viet tat -> best-revenue-day / customer-group-revenue / group-revenue).
  py -X utf8 tools\\s134_eval_r5.py -> logs\\s137_r6.json
"""
import pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'tools'))
import v16  # noqa
from s118_lib import main  # noqa


def affected(qtext):
    return any(tag == 'r6' for _, _, tag in v16.rewrites(qtext))


main(affected, 's137_r6.json')

