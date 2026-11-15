"""13/11/2026: soi bang lo_hang / chi_tiet_don_lo / the_kho / san_pham trong pos.sqlite (train + dev_006)."""
import sqlite3, sys, pathlib
paths = sys.argv[1:] or [r'C:\Users\PC\Downloads\train\train\data\biz_123\pos.sqlite',
                         r'C:\Users\PC\Downloads\public_test\public_test\data\dev_006\pos.sqlite']
for p in paths:
    if not pathlib.Path(p).exists():
        print('NO', p); continue
    db = sqlite3.connect(f'file:{p}?mode=ro', uri=True)
    print('=====', p)
    for t in ('lo_hang', 'chi_tiet_don_lo', 'the_kho', 'san_pham', 'don_vi_sp', 'chi_tiet_nhap', 'tra_hang', 'don_hang', 'chi_tiet_don'):
        try:
            cols = [r[1] for r in db.execute(f'pragma table_info({t})')]
            n = db.execute(f'select count(*) from {t}').fetchone()[0]
            print(t, n, cols)
            for r in db.execute(f'select * from {t} limit 2'):
                print('   ', r)
        except Exception as e:
            print(t, 'ERR', e)
