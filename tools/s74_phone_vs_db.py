"""v11: so doanh thu thang trong DB adapter (orders) voi phone.load (so tay) cho dev_011/dev_014."""
import collections, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from common import db_for  # noqa
import phone as P  # noqa
S = pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test')
for biz in ('dev_011', 'dev_014'):
    db = db_for(S, biz, ROOT / 'cache' / 'public_v4b')
    a = collections.Counter(); n1 = collections.Counter()
    for d, st, rv in db.execute('select order_date, status, revenue from orders'):
        if st == 'valid':
            a[d[:7]] += rv; n1[d[:7]] += 1
    st_ = collections.Counter(r[0] for r in db.execute('select status from orders'))
    d = P.load(str(S / 'data' / biz))
    b = collections.Counter(); n2 = collections.Counter()
    for o in d['orders'].values():
        if not o['ret']:
            b[o['day'].isoformat()[:7]] += sum(l['am'] for l in o['lines']); n2[o['day'].isoformat()[:7]] += 1
    print(biz, 'db status', dict(st_), 'sotay orders', len(d['orders']), 'ret', sum(o['ret'] for o in d['orders'].values()))
    for m in sorted(set(a) | set(b)):
        print('  ', m, 'db', a[m], n1[m], 'sotay', b[m], n2[m], 'diff', b[m] - a[m])
    db.close()
