"""v8: soi nhom hang / join sku cua 1 biz.  py -X utf8 tools\\s23_peek_groups.py <cache_dir> <biz>"""
import sqlite3, sys
db = sqlite3.connect(r'D:\workspacezalo\%s\%s.sqlite' % (sys.argv[1], sys.argv[2]))
x = lambda s: db.execute(s).fetchall()
print('orders', x('select count(*) from orders'), 'lines', x('select count(*) from order_lines'), 'products', x('select count(*) from products'),
      'customers', x('select count(*) from customers'))
print('lines sku null', x("select count(*) from order_lines where sku is null or sku=''"))
print('lines sku join products', x('select count(*) from order_lines l join products p on p.sku=l.sku'))
print('lines name join products', x('select count(*) from order_lines l join products p on p.name=l.product'))
print('groups', x('select product_group, count(*) from products group by 1'))
print('cust groups', x('select customer_group, count(*) from customers group by 1'))
print('sample lines', x('select * from order_lines limit 3'))
print('sample products', x('select * from products limit 3'))
print('status', x('select status, count(*) from orders group by 1'))
print('orders with lines', x('select count(distinct order_id) from order_lines'))
print('rev vs sum(lines)', x("select sum(o.revenue), (select sum(amount) from order_lines l join orders o2 on o2.id=l.order_id where o2.status='valid') from orders o where status='valid'"))
