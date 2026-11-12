import sys, collections
from openpyxl import load_workbook
f, sheet, dcol, scol = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
wb = load_workbook(f, read_only=True, data_only=True)
ws = wb[sheet] if sheet in wb.sheetnames else wb.worksheets[-1]
print(wb.sheetnames)
rows = list(ws.iter_rows(values_only=True))
print(rows[0])
ids = []; pairs = set(); last_d = None
for r in rows[1:]:
    if not r or r[scol] is None: continue
    ids.append(r[scol]); pairs.add((str(r[dcol])[:10], r[scol]))
print("stt rows", len(ids), "distinct stt", len(set(ids)), "distinct (date,stt)", len(pairs), "max", max(i for i in ids if isinstance(i, (int, float))))
notes = collections.Counter(str(r[-1]) for r in rows[1:] if r and len(r) > 0 and r[-1] not in (None, ""))
print(notes.most_common(12))
