import collections, sys
from openpyxl import load_workbook
f = sys.argv[1]
ws = load_workbook(f, read_only=True, data_only=True).worksheets[0]
rows = [r for r in ws.iter_rows(values_only=True)]
c = collections.Counter(tuple(r) for r in rows[4:] if r and r[0] is not None)
d = {k: v for k, v in c.items() if v > 1}
print("rows", sum(c.values()), "dup groups", len(d), "extra rows", sum(v - 1 for v in d.values()))
for k in list(d)[:3]:
    print(d[k], k)
