"""v9: dung cache side.json cho moi biz train+public, in do phu gio/nhan vien.
py -X utf8 tools\\s40_side_cov.py > logs\\s40_side_cov.txt"""
import collections, pathlib, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from common import db_for  # noqa
from sidecols import side  # noqa
for split, cache in ((pathlib.Path(r'C:\Users\PC\Downloads\train\train'), ROOT / 'cache' / 'train_v4'),
                     (pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test'), ROOT / 'cache' / 'public_v4b')):
    for b in sorted(p.name for p in (split / 'data').iterdir()):
        t = time.monotonic()
        db = db_for(split, b, cache)
        n = db.execute("select count(*) from orders").fetchone()[0]
        s = side(db, (split, b))
        mins = s['minute'].values()
        sh = collections.Counter('S' if 360 <= m < 840 else 'C' if 840 <= m < 1320 else 'X' for m in mins)
        print(f"{b} orders={n} minute={len(s['minute'])} ({len(s['minute'])/max(n,1):.3f}) shifts={dict(sh)} emp={len(s['emp'])} "
              f"empvals={collections.Counter(s['emp'].values()).most_common(4)} {time.monotonic()-t:.1f}s", flush=True)
        db.close()
print('[DONE-MARKER]')
