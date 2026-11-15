"""12/11/2026: xem order_lines.product cua vai biz public (vi sao price_change khong tim thay san pham)."""
import pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline'))
from common import db_for  # noqa
PU = pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test')
for biz, kw in (('dev_001', '%rang%'), ('dev_013', '%B_ C%'), ('dev_008', '%n__c m_m%'), ('dev_004', '%t x%')):
    db = db_for(PU, biz, ROOT / 'cache' / 'public_v12')
    print(biz, db.execute('SELECT COUNT(*), COUNT(product), COUNT(DISTINCT product), COUNT(DISTINCT sku) FROM order_lines').fetchone())
    print('  cols', [r[1] for r in db.execute('PRAGMA table_info(order_lines)')])
    print('  like', db.execute('SELECT DISTINCT product, unit FROM order_lines WHERE product LIKE ? LIMIT 8', (kw,)).fetchall())
    print('  sample', db.execute('SELECT product, sku, unit, quantity, unit_price FROM order_lines LIMIT 3').fetchall())
    db.close()
