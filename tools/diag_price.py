import sqlite3, sys, datetime as dt
biz, prod, d, n, gold = sys.argv[1], sys.argv[2], dt.date.fromisoformat(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5])
db = sqlite3.connect(fr'file:D:\workspacezalo\cache\train_v4\{biz}.sqlite?mode=ro', uri=True)
print('names', db.execute("select product,unit,count(*) from order_lines where lower(product) like ? group by 1,2", ('%' + prod.lower() + '%',)).fetchall())
for lab, a, b in (('before', d - dt.timedelta(days=n), d), ('after', d, d + dt.timedelta(days=n))):
    print(lab, a, b)
    for r in db.execute("select o.status,l.unit,count(*),sum(l.quantity),sum(l.base_quantity),min(l.unit_price),max(l.unit_price) from order_lines l join orders o on o.id=l.order_id "
                        "where lower(l.product) like ? and o.order_date>=? and o.order_date<? group by 1,2", ('%' + prod.lower() + '%', a.isoformat(), b.isoformat())):
        print('   ', r)
print('gold', gold)
