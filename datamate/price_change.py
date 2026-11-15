"""Luat 'doi gia -> so luong ban N ngay sau so voi N ngay truoc' (02/11/2026).

Mau cau (train 90 cau, public ~15 cau), vi du:
  "X len gia 79.500d ngay 18/10/2025; luong ban trong 30 ngay ke tu 18/10/2025 thay doi bao nhieu % so voi 30 ngay lien truoc?"
Dinh nghia (do tren train): tong SO LUONG THEO DON VI GOC (base unit) cua cac don status='valid',
cua sau = [D, D+N), cua truoc = [D-N, D); ket qua = round(100*(sau-truoc)/truoc, 2).
- Gop cac ten san pham chi khac hoa/thuong/khoang trang ("Red Bull 250 ml" = "RED BULL 250ML").
- Khi file du lieu khong co bang quy doi (base_quantity == quantity cho don vi lon), suy he so quy doi
  tu TI LE DON GIA (thung 126.000 / chai 10.500 = 12) — chi nhan khi ti le gan so nguyen (sai so <= 3%).
Khong chac -> tra None (abstain). Khong dung id cau hoi / id doanh nghiep.
"""
from __future__ import annotations
import datetime as dt, os, re, statistics

TRIGGER = re.compile(r'\b(len gia|tang gia|doi gia|giam gia|ha gia|xuong gia)\b')
# v13 (12/11/2026): "X len 26k tu 13/11/2025", "len 35 000 dong/ly" (khong co chu "gia") -> cung mau doi gia.
# Khong nhan "tro len <so>". Tat: DATAMATE_PC2=0 ; ban cu datamate\price_change.py.bak_v13
if os.environ.get('DATAMATE_PC2', '1') != '0':
    TRIGGER = re.compile(r'\b(len gia|tang gia|doi gia|giam gia|ha gia|xuong gia)\b|(?<!\btro )\blen \d')


def _key(s, norm):
    return norm(s).replace(' ', '')


def _parse(s):
    n = re.search(r'\b(\d{1,3}) ngay (?:ke tu|dau|tu|sau)', s) or re.search(r'\b(\d{1,3}) ngay\b', s)
    d = re.search(r'\b(\d{1,2}) (\d{1,2}) (20\d\d)\b', s)
    date = None
    if d:
        try:
            date = dt.date(int(d[3]), int(d[2]), int(d[1]))
        except ValueError:
            date = None
    return (int(n[1]) if n else None), date


def _new_price(s):
    m = re.search(r'len (?:gia )?(?:tu \S+ (?:d |dong )?len )?(\d{1,3}(?: \d{3})+|\d+)\s*(k|d|dong|vnd)?\b', s)
    if not m:
        return None
    v = int(m[1].replace(' ', ''))
    return v * 1000 if m[2] == 'k' else v


def _products(db, s, norm):
    names = [r[0] for r in db.execute('SELECT DISTINCT product FROM order_lines WHERE product IS NOT NULL') if r[0]]
    sk = s.replace(' ', '')
    best = None
    for nm in names:
        k = _key(nm, norm)
        if len(k) >= 4 and k in sk and (best is None or len(k) > len(best)):
            best = k
    if best is None and PC3:
        # v14 (12/11/2026): ten mon theo tu dia phuong khac voi du lieu (lac/dau phong, pho mat/pho mai,
        # lon/heo, ran/chien, trat/to...) -> thu thay tu dong nghia, chi nhan khi DUY NHAT 1 ten khop.
        for a, b in SYN:
            if not re.search(r'\b' + a + r'\b', s):
                continue
            sk2 = re.sub(r'\b' + a + r'\b', b, s).replace(' ', '')
            hits = {_key(nm, norm) for nm in names if len(_key(nm, norm)) >= 6 and _key(nm, norm) in sk2}
            hits = {h for h in hits if not any(h != o and h in o for o in hits)}
            if len(hits) == 1:
                best = hits.pop()
                break
    if best is None:
        return None, []
    return best, [nm for nm in names if _key(nm, norm) == best]


PC3 = os.environ.get('DATAMATE_PC3', '1') != '0'
SYN = [('lac', 'dau phong'), ('dau phong', 'lac'), ('pho mat', 'pho mai'), ('pho mai', 'pho mat'),
       ('lon', 'heo'), ('heo', 'lon'), ('ran', 'chien'), ('chien', 'ran'), ('trat', 'to'), ('to', 'trat'),
       ('ngo', 'bap'), ('bap', 'ngo'), ('dua', 'thom'), ('thom', 'dua'), ('vung', 'me'), ('me', 'vung'),
       ('mi chinh', 'bot ngot'), ('bot ngot', 'mi chinh'), ('roi', 'man'), ('man', 'roi'),
       ('qua', 'trai'), ('trai', 'qua'), ('bat', 'chen'), ('chen', 'bat'), ('banh mi', 'banh my')]


def _name_factors(prods):
    """Cac he so quy doi doc duoc tu ten: so nguyen trong ten va tich 2 so lien ke ('25 vi x 4 vien' -> 25, 4, 100)."""
    out = set()
    for nm in prods:
        nums = [int(x) for x in re.findall(r'(?<![\d.,])(\d{1,3})(?![\d.,]*\s*(?:ml|g|mg|kg|l|m|cm|mm|w|v|a)\b)', str(nm).lower())]
        out.update(n for n in nums if n >= 2)
        out.update(a * b for a, b in zip(nums, nums[1:]) if a >= 2 and b >= 2)
    return out


def _unit_factors(db, prods):
    """{unit: factor ve don vi goc}; None neu khong suy duoc chac chan."""
    ph = ','.join('?' * len(prods))
    rows = db.execute(f'SELECT unit, quantity, base_quantity, unit_price FROM order_lines WHERE product IN ({ph}) '
                      'AND quantity>0 AND unit_price>0', prods).fetchall()
    if not rows:
        return None
    by = {}
    for u, q, bq, p in rows:
        by.setdefault(u or '', []).append((q, bq, p))
    ratio = {u: statistics.median(bq / q for q, bq, p in v) for u, v in by.items()}
    price = {u: statistics.median(p for q, bq, p in v) for u, v in by.items()}
    base = min(price, key=price.get)
    fac = {}
    for u in by:
        r = ratio[u]
        if u == base:
            fac[u] = 1.0 if abs(ratio[base] - 1) < 1e-9 else None
            continue
        if r > 1.0001:                      # file da co quy doi
            fac[u] = r
            continue
        pr = price[u] / price[base]         # suy tu don gia
        cands = _name_factors(prods)
        if cands:
            # ten co so (vd "hop 25 vi x 4 vien") -> chon he so trong ten gan nhat voi ti le gia, lech <= 12%
            k = min(cands, key=lambda c: abs(pr - c) / c)
            if abs(pr - k) / k <= 0.12:
                fac[u] = float(k)
                continue
            return None
        k = round(pr)
        if k >= 2 and abs(pr - k) / k <= 0.03:
            fac[u] = float(k)
        else:
            return None
    if fac.get(base) is None:
        return None
    return fac


def build_price_change(question, as_of_date, db, norm):
    """Tra ve (value, detail) hoac (None, ly_do)."""
    s = norm(question)
    if not TRIGGER.search(s) or not ('phan tram' in s or '%' in question):
        return None, 'pc-not-pattern'
    if not re.search(r'\b(truoc|trc|tr|truo\w*|tru\w*c\w*)\b', s):
        return None, 'pc-no-baseline'
    n, d = _parse(s)
    if not n or n > 120:
        return None, 'pc-no-window'
    key, prods = _products(db, s, norm)
    if not prods:
        return None, 'pc-no-product'
    if d is None:
        price = _new_price(s)
        if not price:
            return None, 'pc-no-date'
        ph = ','.join('?' * len(prods))
        r = db.execute(f"SELECT MIN(o.order_date) FROM order_lines l JOIN orders o ON o.id=l.order_id "
                       f"WHERE l.product IN ({ph}) AND ABS(l.unit_price-?)<0.5", (*prods, price)).fetchone()[0]
        if not r:
            return None, 'pc-date-not-found'
        d = dt.date.fromisoformat(r[:10])
    asof = dt.date.fromisoformat(as_of_date)
    if d + dt.timedelta(days=n - 1) > asof:
        return None, 'pc-window-after-asof'
    fac = _unit_factors(db, prods)
    if fac is None:
        return None, 'pc-unit-factor-unknown'
    ph = ','.join('?' * len(prods))

    def tot(a, b):
        t = 0.0
        for u, q in db.execute(f"SELECT l.unit, SUM(l.quantity) FROM order_lines l JOIN orders o ON o.id=l.order_id "
                               f"WHERE l.product IN ({ph}) AND o.status='valid' AND o.order_date>=? AND o.order_date<? "
                               f"GROUP BY l.unit", (*prods, a.isoformat(), b.isoformat())):
            if (u or '') not in fac:
                return None
            t += (q or 0) * fac[u or '']
        return t
    after = tot(d, d + dt.timedelta(days=n))
    before = tot(d - dt.timedelta(days=n), d)
    if after is None or before is None:
        return None, 'pc-unit-missing'
    if before <= 0:
        return None, 'pc-zero-baseline'
    val = round(100.0 * (after - before) / before, 2)
    return val, f'pc key={key} n={n} d={d} before={before:g} after={after:g} units={fac}'
