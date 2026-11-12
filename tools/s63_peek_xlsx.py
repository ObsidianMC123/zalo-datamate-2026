"""02/11/2026 v11: in sheet/header/vai dong dau cua xlsx (chi doc)."""
import sys, openpyxl
N = int(sys.argv[2]) if len(sys.argv) > 2 else 8
for path in sys.argv[1].split(';'):
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    print('#####', path)
    for ws in wb.worksheets:
        rows = list(ws.iter_rows(values_only=True))
        print('== sheet', ws.title, 'rows', len(rows))
        for r in rows[:N]:
            print('  ', [x for x in r])
        if len(rows) > N:
            print('   ...last', rows[-1])
