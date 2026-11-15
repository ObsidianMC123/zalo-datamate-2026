import sys, pathlib
R = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R / 'pipeline')); sys.path.insert(0, str(R / 'datamate'))
from llm_rewrite import llm_guard, parse_output
cases = [
    ("dthu thang 8/2025 dc bnhiu z", "Doanh thu tháng 8/2025 là bao nhiêu?", True),
    ("Laix gộp 5/2025 bnhiu?", "Lãi gộp tháng 5/2025 là bao nhiêu?", True),
    ("Luong Chi Duc thang 4/26 ban tong cong bnhiu tien?", "Lương Chí Đức tháng 4/2026 bán tổng cộng bao nhiêu tiền?", True),
    ("thang 6/2025 hang nao chay nhat", "Tháng 6/2025 mặt hàng nào bán chạy nhất?", True),
    ("thang 6/2025 hang nao chay nhat", "Tháng 7/2025 mặt hàng nào bán chạy nhất?", False),
    ("hqua co may don", "Hôm nay có bao nhiêu đơn?", False),
    ("ti trong nhom ca phe thang 2/2025", "Doanh thu nhóm cà phê tháng 2/2025?", False),
    ("tuan roi hang nao chay nhat", "Mặt hàng nào bán chạy nhất?", False),
    ("top 3 khach thang 1/2026", "Top 5 khách hàng tháng 1/2026", False),
]
bad = 0
for o, n, exp in cases:
    got = llm_guard(o, n)
    flag = 'OK ' if got[0] == exp else 'BAD'
    bad += got[0] != exp
    print(flag, got, '|', o, '->', n)
print(parse_output('{"question":"Doanh thu tháng 8/2025 là bao nhiêu?"}'), parse_output('<think>\n</think>\n{"question":null}'), parse_output('xx'))
print('FAIL' if bad else 'ALL PASS')
