"""13/11/2026: in dong goc trong file Excel ban hang co chua chuoi (vd 'Cát xây tô') de xem so luong goc.
  py -X utf8 tools\\s123_raw_rows.py <split_dir> <biz> <file.xlsx> <chuoi> [max]
"""
import sys, pathlib, openpyxl
sp, b, fn, needle = sys.argv[1:5]
mx = int(sys.argv[5]) if len(sys.argv) > 5 else 15
wb = openpyxl.load_workbook(pathlib.Path(sp) / 'data' / b / fn, read_only=True, data_only=True)
for ws in wb.worksheets:
    n = 0; hdr = None
    for i, row in enumerate(ws.iter_rows(values_only=True)):
        if i < 6 and hdr is None and row and sum(1 for c in row if isinstance(c, str)) >= 3:
            hdr = row; print(ws.title, 'HDR', row)
        if any(isinstance(c, str) and needle.lower() in c.lower() for c in row):
            print(ws.title, i, row); n += 1
            if n >= mx:
                break
