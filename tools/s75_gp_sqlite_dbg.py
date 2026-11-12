"""v11: vi sao gp11 khong ra cau nao voi pos.sqlite (biz_123)."""
import datetime as dt, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from common import db_for  # noqa
import imports as I, gp11 as G  # noqa
TR = pathlib.Path(r'C:\Users\PC\Downloads\train\train')
db = db_for(TR, sys.argv[1], ROOT / 'cache' / 'train_v4')
src = I._src_dir(db)
L = G._lines(str(src))
print('lines', None if L is None else len(L), L[:3] if L else None)
ods = db.execute("SELECT id, order_date, status, revenue FROM orders").fetchall()
print('orders', len(ods), ods[:3])
m = sys.argv[2]
valid = {str(o[0]): o[3] for o in ods if o[2] == 'valid' and o[1][:7] == m}
sel = [x for x in (L or []) if x[0] in valid]
print('valid', len(valid), 'rev', sum(valid.values()), 'sel orders', len({x[0] for x in sel}), 'line rev', sum(x[5] for x in sel))
ids = set(valid) - {x[0] for x in sel}
print('valid w/o lines', list(ids)[:5])
