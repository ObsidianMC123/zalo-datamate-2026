"""Dem gia tri cua 1 cot (theo ten header) tren moi sheet cua 1 file xlsx. py col_values.py <file> <ten cot>"""
import sys, collections as C
from openpyxl import load_workbook
p, col = sys.argv[1], sys.argv[2]
wb = load_workbook(p, data_only=True, read_only=True)
tot = C.Counter()
for ws in wb:
    idx = None; c = C.Counter()
    for r in ws.iter_rows(values_only=True):
        if idx is None:
            if r and col in [str(x).strip() if x is not None else '' for x in r]:
                idx = [str(x).strip() if x is not None else '' for x in r].index(col)
            continue
        if len(r) > idx:
            c[r[idx]] += 1
    tot += c
    print(ws.title, dict(c.most_common(8)))
print('TOTAL', tot.most_common(20))
