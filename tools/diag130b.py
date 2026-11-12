import sys
from openpyxl import load_workbook
p = sys.argv[1]
wb = load_workbook(p, data_only=True, read_only=True)
rows = list(wb.worksheets[0].iter_rows(values_only=True))
prev = None; n = 0
for r in rows[4:]:
    if not r or len(r) < 9:
        continue
    if r[0] != prev:
        print(r[1], r[0]); prev = r[0]; n += 1
        if n > int(sys.argv[2]):
            break
