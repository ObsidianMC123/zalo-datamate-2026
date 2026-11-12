"""v11 kiem chung 2: ngay/ca hoan tien (BaoCaoCa) vs don 'Khach tra' tien mat; xem PhieuThu."""
import collections, datetime, pathlib
from openpyxl import load_workbook
D = pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test\data\dev_003')


def num(v):
    if v is None or v == '':
        return 0.0
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).replace(',', '').replace('.', '').strip()
    try:
        return float(s)
    except ValueError:
        return 0.0


ref = {}
ws = load_workbook(D / 'BaoCaoCa.xlsx', read_only=True, data_only=True).worksheets[0]
for r in list(ws.iter_rows(values_only=True))[1:]:
    if num(r[4]):
        ref[(r[0].date(), r[1])] = num(r[4])

orders = {}
for fn in ('BanHang_TongHop_2025.xlsx', 'BanHang_TongHop_2026.xlsx'):
    ws = load_workbook(D / fn, read_only=True, data_only=True)['BanHang']
    it = ws.iter_rows(values_only=True)
    h = next(it)
    ix = {k: i for i, k in enumerate(h)}
    for r in it:
        oid = r[ix['Đơn số']]
        if oid in orders:
            continue
        orders[oid] = dict(st=r[ix['Trạng thái giao']], tt=num(r[ix['Tổng thanh toán']]), pm=r[ix['Hình thức thanh toán']], t=r[ix['Giờ tạo đơn']])
kt = collections.defaultdict(float)
for o in orders.values():
    if o['st'] == 'Khách trả' and o['pm'] == 'Tiền mặt' and isinstance(o['t'], datetime.datetime):
        ca = 'sáng' if o['t'].hour < 14 else 'chiều'
        kt[(o['t'].date(), ca)] += o['tt']
same = sum(1 for k in kt if k in ref)
exact = sum(1 for k in kt if k in ref and abs(ref[k] - kt[k]) < 1)
print('ca co don Khach tra TM', len(kt), '| trung ca hoan tien', same, '| khop dung so tien', exact, '| ca hoan tien', len(ref))
# hoan tien co xay ra sau ngay dat?
lag = collections.Counter()
for k, v in sorted(kt.items())[:15]:
    near = [(d, c, a) for (d, c), a in ref.items() if 0 <= (d - k[0]).days <= 7]
    print(k, v, '->', sorted(near)[:3])
wb = load_workbook(D / 'BanHang_PhieuThu.xlsx', read_only=True, data_only=True)
for ws in wb.worksheets:
    rows = list(ws.iter_rows(values_only=True))
    print('PhieuThu', ws.title, len(rows), rows[0])
    for r in rows[1:4]:
        print('  ', r)
print('[DONE-MARKER]')
