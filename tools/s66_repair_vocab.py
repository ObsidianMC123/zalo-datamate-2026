"""02/11/2026 v11: tu vung so sua xe dev_012 (ghi chu, viec, dong xe, bien so)."""
import collections, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'datamate'))
from openpyxl import load_workbook
from solver import number, date as pdate  # noqa
f = pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test\data\dev_012\SoSuaXe.xlsx')
wb = load_workbook(f, read_only=True, data_only=True)
notes, jobs, models, bad, zero, plates = collections.Counter(), collections.Counter(), collections.Counter(), [], [], collections.Counter()
PL = re.compile(r'(\d{2}[A-Z]{1,2}\d?-\d{3}\.\d{2}|\d{2}[A-Z]{1,2}\d?-\d{4,5})\s*$')
n = 0
for ws in wb:
    rows = list(ws.iter_rows(values_only=True))
    for r in rows[2:]:
        r = tuple(r) + (None,) * 6
        if r[1] is None:
            if any(r):
                bad.append((ws.title, r[:6]))
            continue
        n += 1
        d = pdate(r[0])
        if d is None:
            bad.append((ws.title, 'date', r[:6]))
        xe = str(r[1]).strip()
        m = PL.search(xe)
        if not m:
            bad.append((ws.title, 'plate', xe))
            continue
        plates[m.group(1)] += 1
        models[xe[:m.start()].strip()] += 1
        for j in re.split(r'\s*[,+]\s*', str(r[2] or '')):
            jobs[j.strip().lower()] += 1
        notes[str(r[5])] += 1
        mo = number(r[4]) if r[4] is not None else None
        if not mo:
            zero.append((ws.title, r[:6]))
print('rows', n, 'distinct plates', len(plates), 'plates>1', sum(1 for v in plates.values() if v > 1))
print('NOTES', notes.most_common())
print('MODELS', models.most_common())
print('JOBS', jobs.most_common())
print('BAD', len(bad), bad[:30])
print('ZERO', len(zero), zero[:15])
