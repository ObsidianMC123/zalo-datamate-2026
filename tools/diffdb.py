import sqlite3, sys
a, b = sys.argv[1], sys.argv[2]   # a = moi, b = cu
db = sqlite3.connect(a)
db.execute(f"ATTACH '{b}' AS o")
print('chi co o ban CU:', db.execute("select count(*) from o.orders where id not in (select id from main.orders)").fetchone())
for r in db.execute("select substr(id,1,40), order_date, status, revenue, customer from o.orders where id not in (select id from main.orders) limit 6"):
    print('   ', r)
print('chi co o ban MOI:', db.execute("select count(*) from main.orders where id not in (select id from o.orders)").fetchone())
for r in db.execute("select substr(id,1,40), order_date, status, revenue from main.orders where id not in (select id from o.orders) limit 6"):
    print('   ', r)
print('doi status:', db.execute("select a.status, b.status, count(*) from main.orders a join o.orders b on a.id=b.id where a.status!=b.status group by 1,2").fetchall())
print('doi revenue:', db.execute("select count(*), sum(a.revenue-b.revenue) from main.orders a join o.orders b on a.id=b.id where abs(a.revenue-b.revenue)>0.5").fetchone())
for r in db.execute("select a.id, a.revenue, b.revenue from main.orders a join o.orders b on a.id=b.id where abs(a.revenue-b.revenue)>0.5 limit 5"):
    print('   ', r)
print('doi ngay:', db.execute("select count(*) from main.orders a join o.orders b on a.id=b.id where a.order_date!=b.order_date").fetchone())
