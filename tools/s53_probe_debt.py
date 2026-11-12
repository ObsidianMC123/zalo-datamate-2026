"""v10 tham do cong no: so sanh orders/payments trong cache voi bang thu tien goc."""
import collections, pathlib, sqlite3, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
import imports as I  # noqa
from solver import norm  # noqa
split = sys.argv[1]; cache = sys.argv[2]
for biz in sys.argv[3].split(','):
    db = sqlite3.connect(str(ROOT / 'cache' / cache / f'{biz}.sqlite'))
    n = db.execute('select count(*), sum(total), sum(revenue) from orders').fetchone()
    pay = db.execute('select count(*), count(distinct order_id) from payments').fetchone()
    pm = db.execute('select payment, count(*) from orders group by 1 order by 2 desc limit 8').fetchall()
    ch = db.execute('select channel, count(*) from orders group by 1 order by 2 desc limit 6').fetchall()
    st = db.execute('select status, count(*) from orders group by 1').fetchall()
    print(f'## {biz} orders={n} db_payments={pay}\n   pay={pm}\n   ch={ch}\n   st={st}')
    ids = {r[0] for r in db.execute('select id from orders')}
    src = pathlib.Path(split) / 'data' / biz
    want = lambda t: bool(__import__('re').search(r'thu|quy|thanh ?toan|payment|cong ?no|han ?no', norm(t)))
    for tname, cols, rows in I._tables(str(src), want):
        print('   T', tname, len(rows), cols[:10])
        for c in cols:
            vals = {str(r.get(c)).strip() for r in rows[:5000]}
            cov = len(vals & ids)
            if cov:
                print('      join', c, cov, 'of', len(vals))
        print('      sample', {k: rows[0].get(k) for k in cols[:8]} if rows else None)
    db.close()
