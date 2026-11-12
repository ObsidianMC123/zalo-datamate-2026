import sys, collections as C
from openpyxl import load_workbook
p = sys.argv[1]; nrows = int(sys.argv[2]) if len(sys.argv) > 2 else 6
wb = load_workbook(p, data_only=True, read_only=True)
for ws in wb:
    rows = list(ws.iter_rows(values_only=True))
    print(f'== sheet {ws.title!r} rows={len(rows)}')
    for r in rows[:nrows]:
        print('  ', [x for x in r][:16])
    # value counters for short text columns
    if len(sys.argv) > 3:
        col = int(sys.argv[3])
        print('   col', col, C.Counter(str(r[col]) for r in rows if len(r) > col).most_common(15))
