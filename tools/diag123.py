import sqlite3, sys, collections as C
sys.path.insert(0, r'D:\workspacezalo\datamate')
from solver import date
p = sys.argv[1] if len(sys.argv) > 1 else r'C:\Users\PC\Downloads\train\train\data\biz_123\pos.sqlite'
db = sqlite3.connect(p)
print(C.Counter(r[0] for r in db.execute('select TinhTrang from don_hang')))
bad = C.Counter(); mism = 0; ex = []
for tg, nl in db.execute('select ThoiGianLap, NgayLap from don_hang'):
    a = date(tg) if tg else None; b = date(nl) if nl else None
    if b is None: bad[str(nl)[:12]] += 1
    elif a and a != b:
        mism += 1
        if len(ex) < 8: ex.append((tg, nl, b))
print('NgayLap unparsed', sum(bad.values()), bad.most_common(8))
print('NgayLap != ThoiGianLap', mism, ex)
print(db.execute("select count(*), sum(TriGia) from chi_tiet_don where TriGia<0 or SL<0").fetchone())
