"""13/11/2026: soi quy doi don vi (base_quantity) cua 1 biz train, de hieu vi sao top-products sai.
  py -X utf8 tools\\s122_peek_units.py biz_117 2025-09-01 2025-10-01
"""
import sqlite3, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
b, d1, d2 = sys.argv[1], sys.argv[2], sys.argv[3]
db = sqlite3.connect(ROOT / 'cache' / 'train_v14' / f'{b}.sqlite')
print([r[0] for r in db.execute("select name from sqlite_master where type='table'")])
print('products cols', [r[1] for r in db.execute('pragma table_info(products)')])
print('lines cols', [r[1] for r in db.execute('pragma table_info(order_lines)')])
for r in db.execute("""SELECT l.product, l.unit, COUNT(*), SUM(l.quantity), SUM(l.base_quantity), MAX(pr.base_unit)
  FROM order_lines l JOIN orders o ON o.id=l.order_id LEFT JOIN products pr ON pr.sku=l.sku
  WHERE o.status='valid' AND o.order_date>=? AND o.order_date<? GROUP BY l.product, l.unit
  ORDER BY SUM(l.base_quantity) DESC LIMIT 25""", (d1, d2)):
    print(r)
