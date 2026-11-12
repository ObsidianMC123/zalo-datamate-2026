"""In cac dong quanh dong khop chuoi (de xem ngu canh dong 'Cong', dong tong...)."""
import sys, glob
from openpyxl import load_workbook
d, needle, k = sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 3
shown = 0
for p in glob.glob(d + r'\*.xlsx'):
    wb = load_workbook(p, data_only=True, read_only=True)
    for ws in wb:
        rows = list(ws.iter_rows(values_only=True))
        for i, r in enumerate(rows):
            if any(isinstance(x, str) and x.strip() == needle for x in r):
                print('==', p.split('\\')[-1], ws.title, i)
                for j in range(max(0, i - k), min(len(rows), i + k + 1)):
                    print('  ', j, rows[j])
                shown += 1
                if shown >= 2:
                    sys.exit()
