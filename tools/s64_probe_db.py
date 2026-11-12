"""02/11/2026 v11: xem DB chuan hoa (cache) cua vai biz: bang, so dong, cot, 3 dong dau."""
import pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from common import db_for  # noqa
split = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test')
cache = ROOT / 'cache' / ('public_v4b' if 'public' in str(split) else 'train_v4')
for biz in sys.argv[1].split(','):
    db = db_for(split, biz, cache)
    print('#####', biz)
    for (t,) in db.execute("select name from sqlite_master where type in ('table','view') order by name"):
        n = db.execute(f'select count(*) from "{t}"').fetchone()[0]
        cols = [d[1] for d in db.execute(f'pragma table_info("{t}")')]
        print('==', t, n, cols)
        for r in db.execute(f'select * from "{t}" limit 3'):
            print('   ', r)
    db.close()
