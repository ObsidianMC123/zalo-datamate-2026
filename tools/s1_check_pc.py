"""Buoc 1: soi nhanh san pham khop key cua 2 cau pc dang ngo (dev_003 tra vai L, dev_014 cap Type-C).
  py -X utf8 tools\\s1_check_pc.py
"""
import sqlite3
C = r'D:\workspacezalo\cache\public_v4b'
for biz, pat in (('dev_003', '%vải%'), ('dev_003', '%vai%'), ('dev_014', '%lightning%'), ('dev_014', '%Lightning%')):
    db = sqlite3.connect(f'file:{C}\\{biz}.sqlite?mode=ro', uri=True)
    cols = [r[1] for r in db.execute('pragma table_info(order_lines)')]
    print(biz, pat, 'order_lines cols:', cols)
    name = 'product'
    if name:
        for r in db.execute(f'select [{name}], unit, count(*), sum(quantity), min(unit_price), max(unit_price) from order_lines where [{name}] like ? group by [{name}], unit', (pat,)):
            print('   ', r)
    oc = [r[1] for r in db.execute('pragma table_info(orders)')]
    print('   orders cols:', oc)
    dc = next((c for c in oc if 'date' in c.lower()), None)
    if dc:
        print('   orders date range:', db.execute(f'select min([{dc}]), max([{dc}]), count(*) from orders').fetchone())
    db.close()
