"""12/11/2026: kiem gia thuyet product-revenue train sai vi ten bien the (hoa/thuong/khoang trang/dau) khong gop.
In cac bien the ten + tong amount (don valid) trong thang cho vai cau sai."""
import pathlib, sys, re, unicodedata
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'pipeline'), str(ROOT / 'datamate')]
from common import db_for, norm  # noqa
TR = pathlib.Path(r'C:\Users\PC\Downloads\train\train')
CASES = [('biz_104', 'sinh to xoai (l)', '2026-03', 1822000), ('biz_108', 'dau an simply 2l', '2026-02', 26531000),
         ('biz_116', 'kem buoc 1mm', '2026-06', 2298000), ('biz_119', 'berocca performance', '2025-02', 1192000),
         ('biz_109', 'mi hao hao tom chua cay', '2026-05', 2896400)]
for biz, name, ym, gold in CASES:
    db = db_for(TR, biz, ROOT / 'cache' / 'train_v12')
    key = re.sub(r'[^a-z0-9]', '', norm(name))
    rows = db.execute("SELECT l.product, o.status, SUM(l.amount), SUM(l.quantity) FROM order_lines l JOIN orders o ON o.id=l.order_id "
                      "WHERE substr(o.order_date,1,7)=? GROUP BY l.product, o.status", (ym,)).fetchall()
    tot = {}
    print(biz, name, ym, 'gold', gold)
    for p, st, a, q in rows:
        k = re.sub(r'[^a-z0-9]', '', norm(p or ''))
        if key in k:
            print('   ', repr(p), st, a, q)
            tot[st] = tot.get(st, 0) + (a or 0)
    print('   tong theo status', tot)
    db.close()
