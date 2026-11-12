"""v8 viec 4: soi SoSuaXe/DanhSachTho dev_012 + README."""
import collections, pathlib
from openpyxl import load_workbook
D = pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test\data\dev_012')
print((D / 'README.md').read_text(encoding='utf-8')[:3000])
wb = load_workbook(D / 'SoSuaXe.xlsx', read_only=True, data_only=True)
n = 0; tho = collections.Counter(); note = collections.Counter(); lam = collections.Counter(); xe = collections.Counter()
for ws in wb:
    for i, r in enumerate(ws.iter_rows(values_only=True)):
        if ws.title == 'T7-2025' and i < 8:
            print(ws.title, r)
        if i < 2 or not r or r[0] is None:
            continue
        n += 1
        r = tuple(r) + (None,) * 6
        tho[str(r[3])] += 1; note[str(r[5])[:30]] += 1; lam[str(r[2])[:30]] += 1; xe[str(r[1])[:30]] += 1
print('rows', n)
print('tho', tho.most_common(12))
print('ghi chu', note.most_common(15))
print('lam gi', lam.most_common(25))
print('xe', xe.most_common(15))
wb2 = load_workbook(D / 'DanhSachTho.xlsx', read_only=True, data_only=True)
for ws in wb2:
    for r in ws.iter_rows(values_only=True):
        print('THO', r)
