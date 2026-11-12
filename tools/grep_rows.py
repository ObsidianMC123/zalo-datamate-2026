"""In moi dong (moi file xlsx/csv, moi sheet) co o bang dung gia tri can tim."""
import sys, glob
from openpyxl import load_workbook
d, needle = sys.argv[1], sys.argv[2]
for p in sorted(glob.glob(d + r'\*.xlsx')):
    wb = load_workbook(p, data_only=True, read_only=True)
    for ws in wb:
        hdr = None
        for i, r in enumerate(ws.iter_rows(values_only=True)):
            if i < 8 and hdr is None and r and sum(x is not None for x in r) >= 4:
                hdr = r
            if any(str(x).strip() == needle for x in r if x is not None):
                print(p.split('\\')[-1], ws.title, i, hdr)
                print('    ', r)
