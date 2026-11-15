"""12/11/2026 v12: sheet nao trong train/public bi alias tieng Anh tac dong (doi dong header hoac them khoa)?
Neu co -> phai kiem sidecols (dung chung from_excel). Chi DOC du lieu."""
import pathlib, sys
from openpyxl import load_workbook
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'datamate'))
import solver  # noqa
from solver import norm, EN_WORDS, en_aliases  # noqa

OLD = ('so luong', 'trang thai', 'ma hoa don', 'ma don', 'ngay', 'ten hang', 'tien', 'he so', 'dv goc')
hit = 0
for sp in [pathlib.Path(r'C:\Users\PC\Downloads\train\train\data'), pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test\data')]:
    for p in sorted(sp.glob('*/*.xlsx')):
        wb = load_workbook(p, data_only=True, read_only=True)
        for ws in wb:
            old = new = None
            for ix, row in enumerate(ws.iter_rows(values_only=True, max_row=12)):
                values = [str(x or '').strip() for x in row]
                m = sum(bool(x) for x in values)
                names = norm(' '.join(values))
                o = m >= 4 and any(x in names for x in OLD)
                n = o or (m >= 4 and len(EN_WORDS & set(names.split())) >= 2)
                if old is None and o:
                    old = (ix, values)
                if new is None and n:
                    new = (ix, values)
                if old and new:
                    break
            al = en_aliases(new[1]) if new else []
            if old != new or al:
                hit += 1
                print(p.parent.name, p.name, ws.title, '| header old', old and old[0], 'new', new and new[0],
                      '| alias', [(new[1][i], vi) for i, vi in al])
        wb.close()
print('TONG sheet bi tac dong:', hit)
