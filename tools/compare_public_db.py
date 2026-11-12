"""So sanh DB chuan hoa public: cache cu (public_test) vs adapter moi (public_v4). Chi doc du lieu, khong dap an."""
import pathlib, sqlite3, sys
ROOT = pathlib.Path(r'D:\workspacezalo')
sys.path.insert(0, str(ROOT / 'pipeline'))
from common import db_for  # noqa
split = pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test')
old_c, new_c = ROOT / 'cache' / 'public_test', ROOT / 'cache' / 'public_v4'
Q = ("SELECT (SELECT COUNT(*) FROM orders), (SELECT COUNT(*) FROM order_lines), "
     "(SELECT ROUND(SUM(revenue)) FROM orders WHERE status='valid'), (SELECT MIN(order_date)||'..'||MAX(order_date) FROM orders), "
     "(SELECT GROUP_CONCAT(status||':'||n) FROM (SELECT status, COUNT(*) n FROM orders GROUP BY status)), "
     "(SELECT COUNT(DISTINCT customer) FROM orders WHERE customer!=''), (SELECT COUNT(*) FROM products)")
for d in sorted((split / 'data').iterdir()):
    biz = d.name
    o = sqlite3.connect(old_c / f'{biz}.sqlite').execute(Q).fetchone() if (old_c / f'{biz}.sqlite').exists() else None
    n = db_for(split, biz, new_c).execute(Q).fetchone()
    print(biz)
    print('   old', o)
    print('   new', n)
