"""v11: dev_003 - gia tri cot trang thai, va DB adapter coi la gi."""
import collections, pathlib, sys
from openpyxl import load_workbook
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from common import db_for  # noqa
D = pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test')
print(open(D / 'data' / 'dev_003' / 'README.md', encoding='utf-8').read())
for fn in ('BanHang_TongHop_2025.xlsx',):
    wb = load_workbook(D / 'data' / 'dev_003' / fn, read_only=True, data_only=True)
    ws = wb['BanHang']
    rows = ws.iter_rows(values_only=True)
    h = next(rows)
    print(h)
    c = collections.Counter(); ex = {}
    ist = h.index('Trạng thái giao')
    for r in rows:
        c[r[ist]] += 1
        ex.setdefault(r[ist], r)
    print(c)
    for k, v in ex.items():
        print(k, v)
db = db_for(D, 'dev_003', ROOT / 'cache' / 'public_v4b')
print(db.execute('select status, count(*) from orders group by status').fetchall())
