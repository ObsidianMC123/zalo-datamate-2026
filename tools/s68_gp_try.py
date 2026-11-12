"""02/11/2026 v11: thu cac cach tinh lai gop thang tren train, so voi gold."""
import collections, datetime as dt, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from common import db_for  # noqa
import imports as I  # noqa
from solver import norm, number  # noqa
GOLD = {'biz_109': {'2025-04': 38056035, '2025-07': 39075577, '2025-08': 41262283, '2025-10': 38623432, '2026-02': 60249741},
        'biz_106': {'2025-09': 190133805, '2025-12': 215776976}}
TR = pathlib.Path(r'C:\Users\PC\Downloads\train\train')
for biz, G in GOLD.items():
    db = db_for(TR, biz, ROOT / 'cache' / 'train_v4')
    src = I._src_dir(db)
    ods = {o[0]: (o[1][:7], o[2], o[3]) for o in db.execute('select id, order_date, status, revenue from orders')}
    L = []
    for t, cols, rows in I._tables(src, lambda n: 'chitiet' in norm(n).replace(' ', '') and 'nhap' not in norm(n)):
        co = I._pick(cols, ['ma hoa don']); cq = I._pick(cols, ['so luong']); cqq = I._pick(cols, ['so luong quy doi'])
        cc = I._pick(cols, ['gia von']); ca = I._pick(cols, ['thanh tien'])
        print(biz, t, co, cq, cqq, cc, ca, len(rows))
        seen = set()
        for r in rows:
            key = tuple(str(v) for v in r.values())
            if key in seen:
                continue
            seen.add(key)
            L.append((str(r[co]).strip(), number(r[cq]), number(r[cqq]) if r.get(cqq) not in (None, '') else None, number(r[cc]) if r.get(cc) not in (None, '') else None, number(r[ca])))
    print('lines', len(L), 'missing cost', sum(1 for x in L if x[3] is None), 'oid match', sum(1 for x in L if x[0] in ods))
    for m, g in G.items():
        v = {k for k, (mm, st, rv) in ods.items() if mm == m and st == 'valid'}
        rev = sum(ods[k][2] for k in v)
        sel = [x for x in L if x[0] in v]
        lrev = sum(x[4] for x in sel)
        c1 = sum(x[1] * (x[3] or 0) for x in sel)
        c2 = sum((x[2] if x[2] is not None else x[1]) * (x[3] or 0) for x in sel)
        print(m, 'gold', g, 'rev', rev, 'linerev', lrev, '| A rev-qty*c', round(rev - c1), round(rev - c1) - g, '| B rev-qconv*c', round(rev - c2), round(rev - c2) - g,
              '| C lrev-c1', round(lrev - c1) - g)
    db.close()
