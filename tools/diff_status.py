import sqlite3, sys
db = sqlite3.connect(sys.argv[1]); db.execute(f"ATTACH '{sys.argv[2]}' AS o")
q = """select a.id, a.status, b.status, a.customer,
  (select group_concat(product||' / '||quantity||' / '||unit||' / '||amount, ' ; ') from order_lines where order_id=a.id),
  (select group_concat(product||' / '||quantity||' / '||unit||' / '||amount, ' ; ') from o.order_lines where order_id=a.id)
  from orders a join o.orders b on a.id=b.id where a.status!=b.status limit 5"""
for r in db.execute(q):
    print(r)
