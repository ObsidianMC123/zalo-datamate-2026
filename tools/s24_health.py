"""Viec 6 (02/11/2026): suc khoe du lieu tung biz sau khi doc file.
  py -X utf8 tools\\s24_health.py cache\\public_v4b
"""
import sqlite3, sys, glob, os
for f in sorted(glob.glob(os.path.join(r'D:\workspacezalo', sys.argv[1], '*.sqlite'))):
    db = sqlite3.connect(f)
    x = lambda s: db.execute(s).fetchone()[0]
    try:
        o = x('select count(*) from orders'); l = x('select count(*) from order_lines'); p = x('select count(*) from products')
        c = x('select count(*) from customers'); pay = x('select count(*) from payments')
        ol = x('select count(distinct order_id) from order_lines')
        sku = x("select count(*) from order_lines l join products p on p.sku=l.sku")
        nm = x("select count(*) from order_lines l join products p on p.name=l.product")
        grp = x("select count(distinct product_group) from products")
        cg = x("select count(distinct customer_group) from customers")
        ocust = x("select count(*) from orders where customer is not null and trim(customer)!=''")
        rv = x("select sum(revenue) from orders where status='valid'")
        la = x("select sum(l.amount) from order_lines l join orders o on o.id=l.order_id where o.status='valid'")
        rng = db.execute('select min(order_date), max(order_date) from orders').fetchone()
        st = dict(db.execute('select status,count(*) from orders group by 1').fetchall())
        ch = dict(db.execute('select channel,count(*) from orders group by 1').fetchall())
        pm = dict(db.execute('select payment,count(*) from orders group by 1').fetchall())
    except Exception as e:
        print(os.path.basename(f), 'ERR', e); continue
    print(f"{os.path.basename(f)[:-7]} orders={o} lines={l} orders_w_lines={ol} products={p} groups={grp} sku_join={sku} name_join={nm} "
          f"customers={c} cgroups={cg} orders_w_cust={ocust} payments={pay} rev={rv} lines_amt={la} range={rng[0]}..{rng[1]} status={st} "
          f"channel={ch} payment={pm}")
