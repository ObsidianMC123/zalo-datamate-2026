"""12/11/2026: ten san pham trong DB public cho cac cau doi gia bi pc-no-product."""
import pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from common import db_for  # noqa
from datamate_rule_planner import norm  # noqa
SPLIT = pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test')
W = {'dev_013': ['pho mat', 'con bo'], 'dev_008': ['ma lon', 'muc ran'], 'dev_001': ['lac rang', 'sua dac', 'clear'],
     'dev_004': ['cat xay'], 'dev_003': ['bac xiu']}
for b, ws in W.items():
    db = db_for(SPLIT, b, ROOT / 'cache' / 'public_v12')
    n = db.execute('SELECT COUNT(DISTINCT product) FROM order_lines').fetchone()[0]
    names = [r[0] for r in db.execute('SELECT DISTINCT product FROM order_lines WHERE product IS NOT NULL')]
    print(b, 'so ten', n)
    for w in ws:
        hit = [x for x in names if w in norm(str(x))]
        print('  ', w, '->', hit[:8])
