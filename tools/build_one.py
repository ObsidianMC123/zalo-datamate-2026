"""Dung lai DB 1 doanh nghiep vao cache tam va in thong ke. py tools\\build_one.py <split_dir> <biz> <cache_dir>"""
import pathlib, sys
sys.path.insert(0, r'D:\workspacezalo\pipeline')
from common import db_for
split, biz, cache = pathlib.Path(sys.argv[1]), sys.argv[2], pathlib.Path(sys.argv[3])
p = cache / f'{biz}.sqlite'
if p.exists():
    p.unlink()
db = db_for(split, biz, cache)
Q = ("SELECT (SELECT COUNT(*) FROM orders), (SELECT COUNT(*) FROM order_lines), "
     "(SELECT ROUND(SUM(revenue)) FROM orders WHERE status='valid'), (SELECT MIN(order_date)||'..'||MAX(order_date) FROM orders), "
     "(SELECT GROUP_CONCAT(status||':'||n) FROM (SELECT status, COUNT(*) n FROM orders GROUP BY status)), "
     "(SELECT COUNT(DISTINCT customer) FROM orders WHERE customer!=''), (SELECT COUNT(*) FROM products)")
print(biz, db.execute(Q).fetchone())
for r in db.execute("select o.id,o.order_date,o.status,o.customer,o.revenue,l.product,l.quantity,l.base_quantity,l.amount from orders o join order_lines l on l.order_id=o.id limit 4"):
    print('  ', r)
