"""02/11/2026 v11: tu vung so ban dev_014 (ghi chu, loai hang, ten hang co IMEI)."""
import collections, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'datamate'))
from openpyxl import load_workbook
from solver import number, date as pdate  # noqa
D = pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test\data') / sys.argv[1]
wb = load_workbook(D / 'SoBanHang.xlsx', read_only=True, data_only=True)
notes, loai, imei_names, noimei_names, bad = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter(), []
short = {}
for ws in wb:
    rows = list(ws.iter_rows(values_only=True))
    if ws.title.lower().startswith('ghi'):
        print('GHI TAT header', rows[0])
        for r in rows[1:]:
            short[str(r[0]).strip().lower()] = (r[1], r[2]); loai[r[2]] += 1
        continue
    hdr = None
    for i, r in enumerate(rows[:5]):
        if r and 'STT' in [str(x) for x in r]:
            hdr = i; H = [str(x) for x in r]
    if hdr is None:
        print('NOHDR', ws.title, rows[:3]); continue
    for r in rows[hdr + 1:]:
        r = dict(zip(H, r))
        if r.get('STT') is None:
            if any(v is not None for v in r.values()):
                bad.append((ws.title, list(r.values())[:3]))
            continue
        notes[str(r.get('Ghi chú'))] += 1
        nm = str(r.get('Hàng')).strip()
        (imei_names if r.get('IMEI') else noimei_names)[nm] += 1
print('HEAD', H)
print('LOAI', loai)
print('NOTES', notes.most_common(60))
print('IMEI names', len(imei_names), imei_names.most_common(80))
print('NOIMEI names', len(noimei_names), noimei_names.most_common(80))
print('names w/o shortmap & not IMEI', [n for n in noimei_names if n.lower() not in short][:60])
print('BAD', bad[:20])
