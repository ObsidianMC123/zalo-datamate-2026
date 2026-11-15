"""12/11/2026 v12: biz nao trong cache train/public co don nhung tong doanh thu valid = 0 (hoac rat it don)?
Dung de chon nguong cho 'data-integrity veto'. Chi DOC cache."""
import pathlib, sqlite3, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
for c in sys.argv[1:] or ['cache/train_v4', 'cache/public_v11']:
    for f in sorted((ROOT / c).glob('*.sqlite')):
        try:
            db = sqlite3.connect(f'file:{f}?mode=ro', uri=True)
            x = lambda s: db.execute(s).fetchone()[0]
            o = x('SELECT COUNT(*) FROM orders')
            v = x("SELECT COUNT(*) FROM orders WHERE status='valid'")
            rv = x("SELECT COALESCE(SUM(revenue),0) FROM orders WHERE status='valid'")
            z = x("SELECT COUNT(*) FROM orders WHERE status='valid' AND COALESCE(revenue,0)=0")
            print(f'{c:18s} {f.stem:10s} orders={o:7d} valid={v:7d} rev={rv:16,.0f} zero_rev_valid={z:7d} ({(z / v if v else 0):.1%})')
        except Exception as e:
            print(c, f.stem, 'ERR', e)
