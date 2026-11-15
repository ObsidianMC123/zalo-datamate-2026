"""13/11/2026: dong hang dev_001 khong khop ten products.name -> ten nao?"""
import pathlib, sqlite3
ROOT = pathlib.Path(__file__).resolve().parents[1]
for c in ('public_v12', 'public_v14'):
    p = ROOT / 'cache' / c / 'dev_001.sqlite'
    if not p.exists():
        print(c, 'khong co'); continue
    db = sqlite3.connect(p)
    print(c, db.execute("select l.product, count(*) from order_lines l left join products p on p.name=l.product "
                        "where p.name is null group by 1 order by 2 desc").fetchall()[:30])
