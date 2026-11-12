"""Viec 4/6 (02/11/2026): liet ke file/sheet/header cua tung biz (khong doc het du lieu).
  py -X utf8 tools\\s25_headers.py <split_dir> [biz ...]
"""
import sys, os, glob, csv
from openpyxl import load_workbook
split = sys.argv[1]
bizs = sys.argv[2:] or sorted(os.listdir(os.path.join(split, 'data')))
for b in bizs:
    print('==', b)
    for f in sorted(glob.glob(os.path.join(split, 'data', b, '*'))):
        n = os.path.basename(f)
        if f.endswith('.xlsx'):
            wb = load_workbook(f, read_only=True, data_only=True)
            for ws in wb:
                hdr = None
                for ix, row in enumerate(ws.iter_rows(values_only=True, max_row=12)):
                    vals = [str(x).strip() for x in row if x not in (None, '')]
                    if len(vals) >= 3:
                        hdr = vals; break
                print('  %s [%s] rows~%s | %s' % (n, ws.title, ws.max_row, ' ; '.join(hdr or [])[:400]))
            wb.close()
        elif f.endswith('.csv'):
            with open(f, encoding='utf-8-sig', errors='replace') as fh:
                first = fh.readline().strip(); nrows = sum(1 for _ in fh)
            print('  %s rows=%d | %s' % (n, nrows, first[:400]))
        elif f.endswith('.sqlite'):
            import sqlite3
            db = sqlite3.connect(f)
            for t, sql in db.execute("select name, sql from sqlite_master where type='table'"):
                print('  %s TABLE %s n=%s | %s' % (n, t, db.execute('select count(*) from [%s]' % t).fetchone()[0], (sql or '')[:300].replace('\n', ' ')))
