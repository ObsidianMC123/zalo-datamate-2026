import sqlite3, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
for c in ('train_v4', 'public_v4b'):
    for p in sorted((ROOT / 'cache' / c).glob('*.sqlite')):
        db = sqlite3.connect(p)
        r = db.execute("select order_date from orders order by rowid limit 2").fetchall()
        n = db.execute("select count(*), sum(length(order_date)>10), sum(substr(order_date,12,8)<>'00:00:00' and length(order_date)>10) from orders").fetchone()
        print(c, p.stem, n, [x[0] for x in r])
