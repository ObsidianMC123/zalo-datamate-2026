"""v14 (12/11/2026, sau public v13c +0.50100): doanh thu NHIEU THANG ma months.py (v6) truot vi cach viet.
Chi chay khi cau con abstain sau v11. Tat: set DATAMATE_V14=0.
  k14-list     : doanh thu tung thang lan luot          -> list so nguyen (theo thu tu cau hoi)
  k14-increase : thang sau luon/deu cao hon thang truoc -> boolean
  k14-chain    : "A cao hon B, C cao hon D, dung khong" -> boolean
  k14-best     : thang nao doanh thu cao/thap nhat      -> date "YYYY-MM"
Doanh thu thang = months._rev (SUM revenue don valid, ngay dat trong thang, <= as_of) -- giong m6-*.
"""
from __future__ import annotations
import datetime as dt, os, re
from months import _rev, _mrange

V14_OFF = os.environ.get("DATAMATE_V14", "1") == "0"

REV = r"\b(?:doanh thu|tien ban|ban duoc|thu ve)\b"
BAD = (r"\b(?:ca sang|ca chieu|nhan vien|nv ?\d+|nhom|khach|so don|bao nhieu don|may don|don hang|don ban|loi nhuan|lai gop"
       r"|tien lai|lai rong|nhap|cong no|no|ty le|ti le|ti trong|chiem|phan tram|mat hang|san pham|ly|goi|chai|dia|hop"
       r"|kenh|san|zalo|tai quay|online|tien mat|chuyen khoan|vi|the|ngay nao|tuan|quy|nam nay|cung ky|trung binh|binh quan)\b")
MON = re.compile(r"\b(?:thang |th |t )?(\d{1,2}) (20\d\d|2[3-7])\b")


def _yy(y):
    y = int(y)
    return y + 2000 if y < 100 else y


def _next(y, m):
    return (y + 1, 1) if m == 12 else (y, m + 1)


def _prev(y, m):
    return (y - 1, 12) if m == 1 else (y, m - 1)


def _mentions(s):
    out = []
    for m in MON.finditer(s):
        mo, y = int(m[1]), _yy(m[2])
        if 1 <= mo <= 12:
            out.append((m.start(), m.end(), (y, mo)))
    return out


def _parse(s, asof):
    """-> danh sach (y, m) theo thu tu cau, hoac None."""
    men = _mentions(s)
    # N thang lien nhau tinh toi/den/ket thuc o X
    m = re.search(r"\b(\d|hai|ba|bon|nam|sau) thang (?:lien nhau |lien tiep |lien tuc |gan nhat |)?(?:tinh toi|tinh den|den|toi|ket thuc o|ket thuc vao) (?:het )?(?:thang )?(\d{1,2}) (20\d\d|2[3-7])\b", s)
    if m:
        n = {"hai": 2, "ba": 3, "bon": 4, "nam": 5, "sau": 6}.get(m[1]) or int(m[1])
        if not 2 <= n <= 6 or len(men) != 1:
            return None
        cur = (_yy(m[3]), int(m[2]))
        out = [cur]
        for _ in range(n - 1):
            out.append(_prev(*out[-1]))
        return out[::-1]
    # khoang tu A den/toi B
    if len(men) == 2:
        a, b = men
        mid = s[a[1]:b[0]]
        if re.fullmatch(r" (?:den|toi|cho toi|cho den)(?: het)? (?:thang |th |t )?", mid + " ") or \
                re.fullmatch(r" (?:den|toi|cho toi|cho den)(?: het)? ", mid):
            out, cur = [], a[2]
            while cur <= b[2] and len(out) <= 7:
                out.append(cur)
                cur = _next(*cur)
            if cur <= b[2] or len(out) < 2 or len(out) > 6:
                return None
            return out
    if len(men) >= 2:
        # cac thang lap lai (chuoi "A cao hon B, B ...") de ham chain xu ly; o day bo trung, giu thu tu
        if re.search(r"\b(?:den|toi)\b", s) and not re.search(r"\b(?:tinh den|tinh toi)\b", s):
            return None
        seen, out = set(), []
        for _, _, ym in men:
            if ym not in seen:
                seen.add(ym); out.append(ym)
        return out if len(out) >= 2 else None
    # khong co nam: "thang 4 thang 5 thang 6"
    if not men and not re.search(r"\b20\d\d\b", s):
        ms = [int(x) for x in re.findall(r"\bthang (\d{1,2})\b", s)]
        if len(ms) < 2 or len(set(ms)) != len(ms) or any(not 1 <= x <= 12 for x in ms):
            return None
        if ms != sorted(ms) or ms != list(range(ms[0], ms[0] + len(ms))):
            return None
        y = asof.year if _mrange(asof.year, ms[-1])[1] <= asof else asof.year - 1
        return [(y, x) for x in ms]
    return None


def _chain(s):
    """'A cao hon B ... C cao hon D' -> danh sach cap (A, B, dau)."""
    men = _mentions(s)
    pairs = []
    for i in range(len(men) - 1):
        mid = s[men[i][1]:men[i + 1][0]]
        if re.fullmatch(r" (?:co |lai |cung |deu |van )?(?:cao|lon|nhieu) hon (?:thang |th |t )?", mid + " ") or \
                re.fullmatch(r" (?:co |lai |cung |deu |van )?(?:cao|lon|nhieu) hon ", mid):
            pairs.append((men[i][2], men[i + 1][2], 1))
        elif re.fullmatch(r" (?:co |lai |cung |deu |van )?(?:thap|nho|it) hon ", mid) or \
                re.fullmatch(r" (?:co |lai |cung |deu |van )?(?:thap|nho|it) hon (?:thang |th |t )?", mid + " "):
            pairs.append((men[i][2], men[i + 1][2], -1))
    return pairs


def build_v14(question, as_of, db, canon):
    if V14_OFF:
        return None
    s = canon(question)
    if not re.search(REV, s) or re.search(BAD, s):
        return None
    asof = dt.date.fromisoformat(as_of[:10])
    dmin, dmax = db.execute("SELECT MIN(order_date), MAX(order_date) FROM orders").fetchone()
    if not dmin:
        return None
    dmin, dmax = dt.date.fromisoformat(dmin[:10]), dt.date.fromisoformat(dmax[:10])

    def rev(y, m):
        if _mrange(y, m)[1] > asof:
            return None
        return _rev(db, y, m, asof, dmin, dmax)

    yesno = re.search(r"\b(?:khong|ko|k|hong|hok|khoong|chu|phai ko|phai khong|dung khong|dung ko|ha|nhi|dung chu)\s*$", s) or \
        re.search(r"\b(?:co|phai) (?:luon|tang|that)\b", s)
    # --- chuoi so sanh tung cap
    pairs = _chain(s)
    if len(pairs) >= 2 and yesno and not re.search(r"\b(?:bao nhieu|may)\b", s):
        res = True
        for a, b, sg in pairs:
            ra, rb = rev(*a), rev(*b)
            if ra is None or rb is None:
                return None
            res = res and ((ra > rb) if sg > 0 else (ra < rb))
        return "boolean", bool(res), "k14-chain", ";".join(f"{a}{'>' if g > 0 else '<'}{b}" for a, b, g in pairs)

    ms = _parse(s, asof)
    if not ms or len(ms) < 2 or len(ms) > 6:
        return None
    vals = [rev(y, m) for y, m in ms]
    if any(v is None for v in vals):
        return None
    det = ",".join(f"{y}-{m:02d}" for y, m in ms)
    if re.search(r"\b(?:bao nhieu|may) (?:phan tram|%)|\bchenh\b|\bhon kem\b", s):
        return None
    if re.search(r"tang lien tuc|tang deu|luon (?:cao |nhieu |lon )?hon|deu (?:cao |nhieu |lon )?hon|thang sau .{0,12}(?:cao|nhieu|lon) hon thang truoc", s):
        if ms != sorted(ms):
            return None
        return "boolean", all(vals[i] < vals[i + 1] for i in range(len(vals) - 1)), "k14-increase", det
    if re.search(r"\bthang nao\b", s):
        if re.search(r"cao nhat|lon nhat|nhieu nhat|nhieu tien nhat|tot nhat", s):
            j = max(range(len(vals)), key=lambda i: (vals[i], -i))
        elif re.search(r"thap nhat|it nhat|nho nhat|kem nhat", s):
            j = min(range(len(vals)), key=lambda i: (vals[i], i))
        else:
            return None
        if sorted(vals).count(vals[j]) > 1:
            return None
        y, m = ms[j]
        return "date", f"{y}-{m:02d}", "k14-best", det
    if re.search(r"\b(?:cao hon|thap hon|tang|giam|nao|so voi|so)\b", s):
        return None
    if re.search(r"lan luot|tung thang|moi thang|thu tu|bao nhieu|duoc nhieu|nhieu|xin|cho xin|liet ke|ke ra", s):
        return "list", vals, "k14-list", det
    return None
