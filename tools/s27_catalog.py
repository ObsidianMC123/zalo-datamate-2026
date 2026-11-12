"""v8: xem danh muc (ten -> nhom) ma extra2.catalog doc them duoc cho tung biz + ti le dong hang map duoc.
  py -X utf8 tools\\s27_catalog.py <split_dir> <cache_dir> [biz ...]
"""
import collections, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline'))
from common import db_for  # noqa
from extra2 import catalog, _groups_for, norm  # noqa
split = pathlib.Path(sys.argv[1]); cache = ROOT / sys.argv[2]
bizs = sys.argv[3:] or sorted(p.name for p in (split / 'data').iterdir() if p.is_dir())
for b in bizs:
    cn, cc, gs, al = catalog(str(split / 'data' / b))
    db = db_for(split, b, cache)
    bn, bc, groups = _groups_for(db)
    tot = mp = 0.0
    for name, sku, amt in db.execute("SELECT l.product, l.sku, SUM(l.amount) FROM order_lines l GROUP BY 1,2"):
        tot += amt or 0
        if (sku and bc.get(str(sku))) or bn.get(norm(name)):
            mp += amt or 0
    cnt = collections.Counter(bn.values())
    print(f"{b}: file_cat names={len(cn)} codes={len(cc)} alias={len(al)} | all groups={len(groups)} mapped_amount={mp / tot if tot else 0:.3f}")
    print('    groups:', dict(cnt.most_common(30)))
    db.close()
