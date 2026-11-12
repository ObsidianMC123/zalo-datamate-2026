import sys, datetime as dt
sys.path.insert(0, r'D:\workspacezalo\datamate')
from solver import number, partial_date
cases = {'2 thùng': 2, '1 xe 4m3': 1, '1 cuộn 10m': 1, '-1 kg': -1, '1tr440': 1440000, '720.000đ': 720000,
         '-15.300đ': -15300, '2tr': 2000000, '6tr090': 6090000, 3: 3, '1.5 kg': 1.5, '1.000 kg': 1000,
         '1 000 000': 1000000, '55.000đ': 55000, '15 triệu': 15000000, '500k': 500000, '12,5': 12.5, '3': 3}
bad = 0
for k, v in cases.items():
    got = number(k)
    ok = abs(got - v) < 1e-9
    bad += not ok
    print('OK ' if ok else 'BAD', repr(k), got, v)
row = {'Giờ': dt.datetime(2025, 4, 1, 15, 7), '_source_sheet': 'Tháng 04-2025'}
for raw, exp in (('1/4', dt.date(2025, 4, 1)), ('1 thg 4', dt.date(2025, 4, 1)), ('31/4', None)):
    got = partial_date(raw, row); bad += got != exp; print('date', raw, got, exp)
print('BAD', bad)
