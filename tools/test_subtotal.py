import sys
sys.path.insert(0, r'D:\workspacezalo\datamate')
from solver import SUBTOTAL_RE, norm
skip = ['TỔNG NGÀY 29/04', 'Tổng tháng 4/2026', 'Tổng cộng', 'Cộng', 'TOTAL', 'Tổng']
keep = ['Công tắc 1 chiều Panasonic Wide kèm mặt', 'Thước thủy nhôm Total 60cm', 'Cồng chiêng', 'Tổng hợp rau', 'Đã hoàn thành', 'Khách lẻ']
bad = 0
for s in skip:
    ok = bool(SUBTOTAL_RE.match(norm(s))); bad += not ok; print('skip', ok, s)
for s in keep:
    ok = not SUBTOTAL_RE.match(norm(s)); bad += not ok; print('keep', ok, s)
print('BAD', bad)
