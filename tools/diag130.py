import sys, collections as C
from openpyxl import load_workbook
p = sys.argv[1]
a, b = int(sys.argv[2]), int(sys.argv[3])
wb = load_workbook(p, data_only=True, read_only=True)
ws = wb.worksheets[0]
rows = list(ws.iter_rows(values_only=True))
for r in rows[a:b]:
    print(r)
print('tail')
for r in rows[-5:]:
    print(r)
lens = C.Counter(len(r) for r in rows)
print('row lens', lens)
st = C.Counter(r[7] for r in rows[4:] if len(r) > 7)
print('status', st.most_common(10))
dates = C.Counter(type(r[0]).__name__ for r in rows[4:] if r)
print('date types', dates)
