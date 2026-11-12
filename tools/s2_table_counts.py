"""So so dong moi bang trong cache sqlite train vs public (buoc 2/6 lo trinh).
  py -X utf8 tools\\s2_table_counts.py
"""
import pathlib, sqlite3
ROOT = pathlib.Path(r'D:\workspacezalo\cache')
for name in ('train_v4', 'public_v4b'):
    d = ROOT / name
    files = sorted(d.glob('*.sqlite'))
    print(f'== {name}: {len(files)} biz')
    for p in files:
        db = sqlite3.connect(f'file:{p}?mode=ro', uri=True)
        tabs = [r[0] for r in db.execute("select name from sqlite_master where type='table' order by name")]
        cnt = []
        for t in tabs:
            try:
                cnt.append(f'{t}={db.execute(f"select count(*) from [{t}]").fetchone()[0]}')
            except Exception as e:
                cnt.append(f'{t}=ERR')
        print(p.stem, ' '.join(cnt))
        db.close()
