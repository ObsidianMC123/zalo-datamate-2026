"""02/11/2026 v10: liet ke file + header cua moi biz (train + public) de thiet ke adapter nhap hang / cong no.
  py -X utf8 tools\\s50_probe_files.py > logs\\s50_probe_files.txt
"""
import csv, pathlib, re, sqlite3, sys
import openpyxl
SPL = [pathlib.Path(r'C:\Users\PC\Downloads\train\train\data'), pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test\data')]
pat = re.compile(sys.argv[1] if len(sys.argv) > 1 else r'.', re.I)
for sp in SPL:
    for biz in sorted(sp.iterdir()):
        print(f'##### {biz.name}')
        for f in sorted(biz.iterdir()):
            if f.suffix.lower() == '.md':
                continue
            try:
                if f.suffix.lower() == '.xlsx':
                    wb = openpyxl.load_workbook(f, read_only=True, data_only=True)
                    for ws in wb.worksheets:
                        hdr = None
                        for i, row in enumerate(ws.iter_rows(max_row=8, values_only=True)):
                            vals = [str(v) for v in row if v not in (None, '')]
                            if len(vals) >= 3:
                                hdr = vals; break
                        s = f'{f.name}[{ws.title}] {hdr}'
                        if pat.search(s):
                            print('  ', s[:400])
                    wb.close()
                elif f.suffix.lower() == '.csv':
                    with open(f, encoding='utf-8-sig', errors='replace') as fh:
                        hdr = next(csv.reader(fh))
                    s = f'{f.name} {hdr}'
                    if pat.search(s):
                        print('  ', s[:400])
                elif f.suffix.lower() in ('.sqlite', '.db'):
                    db = sqlite3.connect(f'file:{f}?mode=ro', uri=True)
                    for (t, sql) in db.execute("select name, sql from sqlite_master where type='table'"):
                        n = db.execute(f'select count(*) from "{t}"').fetchone()[0]
                        s = f'{f.name}:{t} n={n} {re.sub(r"\s+", " ", sql)}'
                        if pat.search(s):
                            print('  ', s[:400])
                    db.close()
                else:
                    print('  ', f.name, '(other)')
            except Exception as ex:
                print('  ERR', f.name, ex)
