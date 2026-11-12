"""v11 kiem chung: 'Khach tra' (dev_003) co phai don tra hang? Doi chieu BaoCaoCa (tien mat hoan khach) voi don 'Khach tra' tien mat."""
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


wb = load_workbook(D / 'BaoCaoCa.xlsx', read_only=True, data_only=True)
for ws in wb.worksheets:
    rows = list(ws.iter_rows(values_only=True))
    print('SHEET', ws.title, len(rows))
    for r in rows[:6]:
        print('  ', r)
    ca_rows = rows
    break
hdr = ca_rows[0]
print('HDR', hdr)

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
        orders[oid] = dict(st=r[ix['Trạng thái giao']], tt=num(r[ix['Tổng thanh toán']]), paid=num(r[ix['Da tra']]),
                           pm=r[ix['Hình thức thanh toán']], t=r[ix['Giờ tạo đơn']])
st = collections.Counter(o['st'] for o in orders.values())
print('order status', st)
ret = [o for o in orders.values() if o['st'] == 'Khách trả']
print('Khach tra orders', len(ret), 'pm', collections.Counter(o['pm'] for o in ret))
print('sum TT cash', sum(o['tt'] for o in ret if o['pm'] == 'Tiền mặt'), 'sum paid cash', sum(o['paid'] for o in ret if o['pm'] == 'Tiền mặt'))
print('sum TT all', sum(o['tt'] for o in ret), 'sum paid all', sum(o['paid'] for o in ret))
# tong cot so trong BaoCaoCa
for j, name in enumerate(hdr):
    vals = [num(r[j]) for r in ca_rows[1:]]
    nz = sum(1 for v in vals if v)
    print('COL', j, name, 'sum', sum(vals), 'nonzero', nz)
# so dong ca co hoan tien vs ngay co don Khach tra
print('[DONE-MARKER]')
