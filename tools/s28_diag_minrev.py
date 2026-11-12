"""v8: soi cau 'don co dthu tu 55 000 tro len' biz_112 thang 7/2026 (gold 2345, v8 ra 2325)."""
import sqlite3
db = sqlite3.connect(r'D:\workspacezalo\cache\train_v4\biz_112.sqlite')
w = "o.order_date >= '2026-07-01' AND o.order_date < '2026-08-01'"
for lab, sql in [
    ('valid rev>=', f"SELECT COUNT(*) FROM orders o WHERE o.status='valid' AND {w} AND o.revenue>=55000"),
    ('valid total>=', f"SELECT COUNT(*) FROM orders o WHERE o.status='valid' AND {w} AND o.total>=55000"),
    ('all rev>=', f"SELECT COUNT(*) FROM orders o WHERE {w} AND o.revenue>=55000"),
    ('valid+return rev>=', f"SELECT COUNT(*) FROM orders o WHERE o.status!='cancel' AND {w} AND o.revenue>=55000"),
    ('valid lines>=', f"SELECT COUNT(*) FROM (SELECT o.id, SUM(l.amount) a FROM orders o JOIN order_lines l ON l.order_id=o.id WHERE o.status='valid' AND {w} GROUP BY o.id HAVING a>=55000)"),
    ('valid lines qty*price>=', f"SELECT COUNT(*) FROM (SELECT o.id, SUM(l.quantity*l.unit_price) a FROM orders o JOIN order_lines l ON l.order_id=o.id WHERE o.status='valid' AND {w} GROUP BY o.id HAVING a>=55000)"),
    ('max date', "SELECT MAX(order_date) FROM orders"),
    ('rev vs total diff', f"SELECT COUNT(*) FROM orders o WHERE o.status='valid' AND {w} AND ABS(o.total-o.revenue)>0.5"),
    ('valid rev>=54999.5', f"SELECT COUNT(*) FROM orders o WHERE o.status='valid' AND {w} AND o.revenue>=54999.5"),
    ('valid rev between 55000 and 60000', f"SELECT COUNT(*) FROM orders o WHERE o.status='valid' AND {w} AND o.revenue>=55000 AND o.revenue<60000"),
]:
    print(lab, db.execute(sql).fetchall())
