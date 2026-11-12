"""v6 (01/11/2026 toi): cau doanh thu nhieu thang - dung rulebook train:
  m6-list       : doanh thu tung thang lan luot           -> list so nguyen theo thu tu cau hoi
  m6-best-month : thang nao doanh thu cao nhat trong N thang -> date "YYYY-MM"
  m6-increasing : doanh thu co tang lien tuc khong        -> boolean
  m6-growth     : thang X so thang truoc len/xuong, chenh bao nhieu -> percent (train: 32/33 gold la percent)
Doanh thu thang = SUM(orders.revenue) don status='valid', ngay dat trong thang va <= as_of.
Thang nao nam hoan toan ngoai khoang ngay co du lieu -> bo (abstain), khong doan.
Dau vao la cau da canon (bo dau). Tra (type, answer, kind, detail) hoac None.
"""
from __future__ import annotations
import calendar, datetime as dt, re

REV = r"doanh thu|ban duoc|tien ban|ban ra duoc|thu ve"
BAD = r"\b(?:ca sang|ca chieu|nhan vien|nhom|khach|so don|bao nhieu don|may don|don hang|loi nhuan|lai|nhap|no|ty le|ti le|ti trong|chiem|mat hang|san pham|ly|goi|chai|dia)\b"


def _months(s):
    """Lay danh sach (y, m) theo thu tu trong cau."""
    m = re.search(r"\b(?:tu )?thang (\d{1,2}) (20\d\d) (?:den|toi) (?:het )?thang (\d{1,2}) (20\d\d)\b", s)
    if m and re.search(r"\bthang \d", s[m.end():]):
        m = None
    if m:
        a = (int(m[2]), int(m[1])); b = (int(m[4]), int(m[3]))
        out, cur = [], a
        while cur <= b and len(out) <= 12:
            out.append(cur)
            cur = (cur[0] + 1, 1) if cur[1] == 12 else (cur[0], cur[1] + 1)
        return out if cur > b else None
    m = re.search(r"\b(\d|hai|ba|bon) thang lien (?:nhau|tiep|tuc)? ?(?:ket thuc o|tinh toi|tinh den|den) thang (\d{1,2}) (20\d\d)\b", s)
    if m:
        n = {"hai": 2, "ba": 3, "bon": 4}.get(m[1]) or int(m[1])
        y, mo = int(m[3]), int(m[2])
        out = []
        for _ in range(n):
            out.append((y, mo))
            y, mo = (y - 1, 12) if mo == 1 else (y, mo - 1)
        return out[::-1]
    i = s.find("thang ")
    if i < 0:
        return None
    toks = s[i:].split()
    out, pend, prev = [], [], ""
    for t in toks:
        if t.isdigit():
            v = int(t)
            if len(t) == 4 and 2020 <= v <= 2035:
                if not pend:
                    return None
                out += [(v, x) for x in pend]; pend = []
            elif 1 <= v <= 12 and prev in ("thang", "va", "qua", "roi", "den", "toi", "hay", "voi") or (1 <= v <= 12 and prev.isdigit()):
                pend.append(v)
            else:
                return None
        prev = t
    if pend:
        return None
    if re.search(r"\b(?:den|toi)\b", s[i:]):  # co khoang 'den/toi' ma khong khop mau khoang -> khong doan
        return None
    return out if len(out) >= 2 and len(set(out)) == len(out) else None


def _mrange(y, m):
    return dt.date(y, m, 1), dt.date(y, m, calendar.monthrange(y, m)[1])


def _rev(db, y, m, asof, dmin, dmax):
    a, b = _mrange(y, m)
    b = min(b, asof)
    if b < a or b < dmin or a > dmax:
        return None
    v = db.execute("SELECT COALESCE(SUM(revenue),0), COUNT(*) FROM orders WHERE status='valid' AND order_date>=? AND order_date<=?",
                   (a.isoformat(), b.isoformat())).fetchone()
    if not v[1]:
        return None
    return int(round(v[0]))


def build_months(s, as_of, db):
    if not re.search(REV, s) or re.search(BAD, s):
        return None
    asof = dt.date.fromisoformat(as_of[:10])
    dmin, dmax = db.execute("SELECT MIN(order_date), MAX(order_date) FROM orders").fetchone()
    if not dmin:
        return None
    dmin, dmax = dt.date.fromisoformat(dmin[:10]), dt.date.fromisoformat(dmax[:10])

    # --- tang truong 1 thang so thang truoc (khong co % van la percent theo train)
    if re.search(r"so (?:voi |vs |doi )?(?:thang (?:lien )?truoc|thang lien ke)|xo voi thang lien truoc", s) and \
            re.search(r"len hay xuong|cao hay thap hon|hon kem|chenh|tang dam|tang hay giam|thay doi|tang giam", s):
        ms = re.findall(r"\bthang (\d{1,2}) (20\d\d)\b", s)
        if len(ms) != 1 or "cung ky" in s or "thang nay" in s:
            return None
        y, m = int(ms[0][1]), int(ms[0][0])
        py, pm = (y - 1, 12) if m == 1 else (y, m - 1)
        if _mrange(y, m)[1] > asof:
            return None
        cur, prv = _rev(db, y, m, asof, dmin, dmax), _rev(db, py, pm, asof, dmin, dmax)
        if not cur or not prv:
            return None
        # thang truoc phai du du lieu ca thang (tranh thang dau bi cat)
        if _mrange(py, pm)[0] < dmin:
            return None
        return "percent", round(100.0 * (cur - prv) / prv, 2), "m6-growth", f"{y}-{m} vs {py}-{pm}"

    ms = _months(s)
    if not ms or len(ms) > 6:
        return None
    if any(_mrange(y, m)[1] > asof for y, m in ms):
        return None
    vals = [_rev(db, y, m, asof, dmin, dmax) for y, m in ms]
    if any(v is None for v in vals):
        return None
    det = ",".join(f"{y}-{m:02d}" for y, m in ms)
    if re.search(r"tang lien tuc|luon cao hon|deu cao hon", s) and re.search(r"khong|ko|hong|hok|k\b|ha$", s):
        return "boolean", all(vals[i] < vals[i + 1] for i in range(len(vals) - 1)), "m6-increasing", det
    if re.search(r"thang nao", s) and re.search(r"cao nhat|lon nhat|nhieu tien nhat|nhieu nhat", s):
        j = max(range(len(vals)), key=lambda i: (vals[i], -i))
        y, m = ms[j]
        return "date", f"{y}-{m:02d}", "m6-best-month", det
    if re.search(r"lan luot|tung thang|moi thang|theo thu tu|thu tu thoi gian|ghi \d so", s) and \
            not re.search(r"cao hon|thap hon|tang|giam|nao", s):
        return "list", vals, "m6-list", det
    return None
