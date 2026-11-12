"""02/11/2026 v11: dev_012 - bien so nao ghi nhieu ten dong xe -> nhom ten dong xe."""
import collections, pathlib, re, sys
from openpyxl import load_workbook
f = pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test\data\dev_012\SoSuaXe.xlsx')
PL = re.compile(r'(\d{2}[A-Z]{1,2}\d?-\d{3}\.\d{2}|\d{2}[A-Z]{1,2}\d?-\d{4,5})\s*$')
by = collections.defaultdict(set)
for ws in load_workbook(f, read_only=True, data_only=True):
    for r in list(ws.iter_rows(values_only=True))[2:]:
        if not r or len(r) < 2 or r[1] is None:
            continue
        m = PL.search(str(r[1]).strip())
        if m:
            by[m.group(1)].add(str(r[1])[:m.start()].strip().lower())
pairs = collections.Counter()
for p, s in by.items():
    s = sorted(s)
    for i in range(len(s)):
        for j in range(i + 1, len(s)):
            pairs[(s[i], s[j])] += 1
for k, v in pairs.most_common():
    print(v, k)
