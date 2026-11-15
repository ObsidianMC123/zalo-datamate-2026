"""13/11/2026: vi sao k15-grp-orders khong ra tren dev_001 + customer_group cua dev_003/dev_008."""
import pathlib, sqlite3
ROOT = pathlib.Path(__file__).resolve().parents[1]
C = ROOT / 'cache' / 'public_v12'
db = sqlite3.connect(C / 'dev_001.sqlite')
print(db.execute("select count(*), sum(sku is null or sku=''), count(distinct sku) from order_lines").fetchone())
print(db.execute("select sku, name, product_group from products limit 5").fetchall())
print(db.execute("select order_id, product, sku from order_lines limit 5").fetchall())
print(db.execute("select count(*) from order_lines l join products p on p.sku=l.sku").fetchone())
print(db.execute("select count(*) from order_lines l join products p on p.name=l.product").fetchone())
for b in ('dev_003', 'dev_008', 'dev_006', 'dev_004', 'dev_005'):
    d = sqlite3.connect(C / f'{b}.sqlite')
    print(b, d.execute("select customer_group, count(*) from customers group by 1").fetchall()[:10],
          d.execute("select count(*) from products").fetchone())
