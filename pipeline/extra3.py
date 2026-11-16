"""v9 (02/11/2026): them nhom cau v8 con abstain, dinh nghia lay tu rulebook.md.

  w-mtd-growth : "tu dau thang nay den het hom nay, doanh thu hon hay kem cung ky thang truoc may %"
                 rulebook: thang nay = ngay 1 -> het hom nay; thang truoc lay CUNG SO NGAY (1 -> ngay trung so,
                 thang truoc khong co ngay do thi het thang truoc). % = (nay - truoc)/truoc*100, 2 so le.
  w-avg-order  : "tuan roi doanh thu trung binh mot don / dthu bq moi don tuan trc"
                 = SUM(revenue)/COUNT(don valid) lam tron ve dong (nua dong len) - giong kind average-order.

Chi chay khi v8 abstain. Tat: set DATAMATE_V9=0
"""
from __future__ import annotations
import calendar, datetime as dt, os, re

V9_OFF = os.environ.get("DATAMATE_V9", "1") == "0"

from extra import _span, _w, _num, FILL  # noqa: E402
from datamate_rule_planner import parse_period  # noqa: E402


def _period(s, asof, db):
    """Nhu extra._period nhung dem ca 'thang nay/thang truoc' la 1 moc thoi gian."""
    a, b, k = parse_period(s, asof)
    if a is None or k in ("unknown",):
        return None
    if len(re.findall(r"\bthang \d{1,2}\b|\bthang (?:nay|truoc)\b|\bquy [1-4]\b|\btuan\b|\bhom (?:nay|qua)\b"
                      r"|\bngay gan nhat\b|\btu dau nam\b", s)) != 1:
        return None
    b = min(b, asof)
    sp = _span(db)
    if not sp or a < sp[0] or a > sp[1] or b < a:
        return None
    return a, b
from datamate_rule_planner import norm as _norm  # noqa: E402

REV = r"\b(?:doanh thu|dthu|tien ban|ban duoc|ban dc)\b"
# tu cho thay cau co dieu kien (khach/nhom/ca/nhan vien/kenh/...) -> khong phai doanh thu ca shop
COND = re.compile(r"\b(?:khach|nhom|ca sang|ca chieu|ca toi|nhan vien|nv\s?\d+|kenh|san|zalo|online|tai quan|mang ve"
                  r"|tro len|tro xuong|it nhat|duoi|tren|thuoc|hoat chat|mat hang|san pham|mon|loai|chuyen khoan"
                  r"|tien mat|the|vi|momo|huy|tra hang|so don|bao nhieu don|may don|nhap|loi nhuan|lai|chi phi)\b")


def _sum_rev(db, a, b):
    return db.execute("SELECT COALESCE(SUM(o.revenue),0), COUNT(*) FROM orders o WHERE " + _w(a, b)).fetchone()


def f_mtd_growth(s, asof, db):
    if not re.search(r"\bcung ky\b", s):
        return None
    if not re.search(r"\b(?:tu dau thang nay|tu mung 1|tu dau thang|thang nay)\b", s):
        return None
    if not re.search(r"\b(?:thang truoc|thang roi|th truoc|thang trc)\b", s):
        return None
    if not re.search(REV, s) or not re.search(r"%|phan tram", s):
        return None
    if COND.search(s) or re.search(r"\bthang \d{1,2}\b|\b20\d\d\b|\bnam (?:nay|truoc|ngoai)\b|\btuan\b|\bquy\b", s):
        return None
    a = asof.replace(day=1)
    pe = a - dt.timedelta(days=1)
    pa = pe.replace(day=1)
    pb = pa.replace(day=min(asof.day, calendar.monthrange(pa.year, pa.month)[1]))
    sp = _span(db)
    if not sp or pa < sp[0] or a > sp[1]:
        # du lieu phai phu tu dau thang truoc va co it nhat 1 ngay cua thang nay
        return None
    cur, n1 = _sum_rev(db, a, asof)
    prev, n2 = _sum_rev(db, pa, pb)
    if not prev or n1 == 0 or n2 == 0:
        return None
    return "percent", _num(100.0 * (cur - prev) / prev), "w-mtd-growth", f"{a}..{asof} vs {pa}..{pb}"


AVG = r"\b(?:trung binh|binh quan|bq|tb)\b"


def f_avg_order(s, asof, db):
    if not re.search(AVG, s) or not re.search(r"\b(?:mot don|moi don|1 don|tren don|tren mot don|tren 1 don)\b", s):
        return None
    if not re.search(r"\b(?:doanh thu|dthu|gia tri|mang ve)\b", s):
        return None
    t = re.sub(r"\b(?:mot don|moi don|1 don|tren don|tren mot don|tren 1 don)\b", " ", s)
    t = re.sub(r"\bmang ve (?:duoc )?(?:bao nhieu |may )?(?:doanh thu|dthu)\b", " doanh thu ", t)
    if COND.search(t):
        return None
    p = _period(s, asof, db)
    if not p:
        return None
    v, n = _sum_rev(db, *p)
    if n == 0:
        return None
    return "number", int(v * 1.0 / n + 0.5), "w-avg-order", f"{p[0]}..{p[1]} n={n}"


# ------------------------------------------------------------------ ca sang / ca chieu (rulebook: theo gio tao don)
SHIFT = {"sang": (360, 840), "chieu": (840, 1320)}  # 06:00-13:59, 14:00-21:59
SH_COND = re.compile(r"\b(?:khach|nhom|nhan vien|nv\s?\d+|kenh|san|zalo|online|tai quan|mang ve|tro len|tro xuong"
                     r"|it nhat|duoi|tren|thuoc|hoat chat|mat hang|san pham|mon|loai|chuyen khoan|tien mat|the|vi|momo"
                     r"|huy|tra hang|tra lai|nhap|loi nhuan|lai|chi phi|ca toi|trung binh|binh quan|gio|ngay nao"
                     r"|cao nhat|thap nhat|nhieu nhat|it nhat)\b")


def _shift_vals(db, src, a, b):
    from sidecols import side
    sd = side(db, src)["minute"]
    rows = db.execute("SELECT o.id, o.revenue FROM orders o WHERE " + _w(a, b)).fetchall()
    if not rows:
        return None
    miss = sum(1 for r in rows if r[0] not in sd)
    if miss > 0.01 * len(rows):
        return None
    out = {}
    for k, (lo, hi) in SHIFT.items():
        sel = [r for r in rows if r[0] in sd and lo <= sd[r[0]] < hi]
        out[k] = (sum(r[1] or 0 for r in sel), len(sel))
    return out


def f_shift(s, asof, db):
    sh = re.findall(r"\bca (sang|chieu)\b", s)
    if not sh:
        return None
    from extra2 import _src
    src = _src(db)
    if not src:
        return None
    t = re.sub(r"\bca (?:sang|chieu)\b", " ", s)
    if SH_COND.search(t):
        return None
    is_cnt = bool(re.search(r"\bdon\b", t))
    is_rev = bool(re.search(r"\b(?:doanh thu|dthu|tien|revenue)\b", t))
    if is_cnt == is_rev:
        return None
    is_pct = bool(re.search(r"%|phan tram", s))
    p = _period(t, asof, db)
    if not p:
        return None
    v = _shift_vals(db, src, *p)
    if not v:
        return None
    idx = 1 if (is_cnt and not is_rev) else 0
    if is_pct:
        if set(sh) != {"sang", "chieu"} or not re.search(r"\b(?:so voi|so|chenh|hon hay kem|cao hay thap|hon|kem"
                                                         r"|tang hay giam|thay doi)\b", t):
            return None
        base = v["sang"][idx]
        if not base:
            return None
        return ("percent", _num(100.0 * (v["chieu"][idx] - base) / base),
                "w-shift-pct-" + ("ord" if idx else "rev"), f"{p[0]}..{p[1]} {v}")
    if len(set(sh)) != 1 or re.search(r"\b(?:so voi|chenh|hon hay kem|cao hay thap)\b", t):
        return None
    val = v[sh[0]][idx]
    if not val:
        return None
    return "number", _num(val), "w-shift-" + ("ord" if idx else "rev"), f"{sh[0]} {p[0]}..{p[1]}"


# ------------------------------------------------------------------ thuoc ke don / hoat chat (rulebook: theo danh muc thuoc)
DR_COND = re.compile(r"\b(?:khach|nhom|ca sang|ca chieu|nhan vien|nv\s?\d+|kenh|san|zalo|online|tro len|tro xuong|it nhat"
                     r"|duoi|tren|chuyen khoan|tien mat|huy|tra hang|tra lai|nhap|loi nhuan|lai|chi phi|so luong|vien|hop"
                     r"|vi|chai|tuyp|goi|so don|bao nhieu don|may don|trung binh|binh quan|ton|het han|han dung|lo"
                     r"|cao nhat|nhieu nhat|thap nhat|so voi|tang|giam|chenh)\b")


def _drug_lines(db, src, a, b):
    from sidecols import drugs, name_key
    dd = drugs(db, src)
    if not dd["sku"]:
        return None
    rows = db.execute("SELECT l.sku, l.product, l.amount FROM order_lines l JOIN orders o ON o.id=l.order_id WHERE "
                      + _w(a, b)).fetchall()
    out, miss, tot = [], 0.0, 0.0
    for sku, name, amt in rows:
        amt = amt or 0
        tot += abs(amt)
        k = (sku or "").rsplit("|", 1)[-1].strip()
        v = dd["sku"].get(k) or dd["name"].get(name_key(name))
        if v is None:
            miss += abs(amt)
            continue
        out.append((v[0] or "", v[1], amt))
    if not rows or tot == 0 or miss > 0:  # train 02/11: thieu 0.5% dong cung lam lech dap so -> doi khop 100%
        return None
    return out


def f_drug(s, asof, db):
    rx = None
    if re.search(r"\b(?:khong ke don|hok ke don|hong ke don|ko ke don|k ke don|khong can don(?: bac si)?|khong theo don"
                 r"|tru thuoc ke don ra)\b", s):
        rx = False
    elif re.search(r"\bthuoc ke don\b|\bke don\b", s):
        rx = True
    act = None
    m = re.search(r"\bhoat chat ([a-z0-9 +\-]+?)(?= thang| th\b| quy| tuan| hom| nam 20| ngay| tu dau| ban| doanh| dthu"
                  r"| tien| chiem| la\b| co\b|$)", s)
    if m:
        act = m.group(1).strip()
    if rx is None and not act:
        return None
    if rx is not None and act:
        return None
    from extra2 import _src
    src = _src(db)
    if not src:
        return None
    t = re.sub(r"\bhoat chat [a-z0-9 +\-]+?(?= thang| th\b| quy| tuan| hom| nam 20| ngay| tu dau| ban| doanh| dthu| tien"
               r"| chiem| la\b| co\b|$)", " ", s)
    t = re.sub(r"\b(?:thuoc|hang|mat hang|san pham)? ?(?:khong ke don|hok ke don|hong ke don|ko ke don|k ke don"
               r"|khong can don(?: bac si)?|khong theo don|ke don)\b", " ", t)
    t = re.sub(r"\b(?:tru thuoc ra|tru ra|con lai|cac mat hang|cac thuoc|thuoc|nha thuoc|cac|co|ban hang|tong cong)\b", " ", t)
    if DR_COND.search(t):
        return None
    is_pct = bool(re.search(r"%|phan tram|ti le|ty le|ti trong|ty trong", s))
    if not is_pct and not re.search(r"\b(?:doanh thu|dthu|tien|ban duoc|ban dc|thu duoc|thu dc)\b", s):
        return None
    p = _period(t, asof, db)
    if not p:
        return None
    lines = _drug_lines(db, src, *p)
    if lines is None:
        return None
    na = lambda x: re.sub(r"\s+", " ", _norm(x)).strip()
    if act:
        acts = {na(a) for a, _, _ in lines}
        if na(act) not in acts:
            return None
        sel = [amt for a, _, amt in lines if na(a) == na(act)]
        kind = "w-drug-active"
    else:
        if any(r is None for _, r, _ in lines):
            return None
        sel = [amt for _, r, amt in lines if r is rx]
        kind = "w-drug-rx" if rx else "w-drug-otc"
    val = sum(sel)
    if is_pct:
        tot, n = _sum_rev(db, *p)
        if not tot:
            return None
        return "percent", _num(100.0 * val / tot), kind + "-pct", f"{p[0]}..{p[1]} {act or rx}"
    if not val:
        return None
    return "number", _num(val), kind, f"{p[0]}..{p[1]} {act or rx}"


# ------------------------------------------------------------------ nhan vien (ma NV tren don)
EMP_COND = re.compile(r"\b(?:khach|nhom|ca sang|ca chieu|kenh|san|zalo|online|tro len|tro xuong|it nhat|duoi|tren"
                      r"|chuyen khoan|tien mat|huy|tra hang|tra lai|nhap|loi nhuan|lai|chi phi|so luong|mon|mat hang"
                      r"|san pham|trung binh|binh quan|so don|bao nhieu don|may don|hoa hong|luong|thuong|%|phan tram"
                      r"|so voi|tang|giam|chenh|thap nhat|it nhat)\b")


def _emp_rev(db, src, a, b):
    from sidecols import side
    em = side(db, src)["emp"]
    rows = db.execute("SELECT o.id, o.revenue FROM orders o WHERE " + _w(a, b)).fetchall()
    if not rows or sum(1 for r in rows if r[0] not in em) > 0.01 * len(rows):
        return None
    agg = {}
    for i, v in rows:
        if i in em:
            agg[em[i]] = agg.get(em[i], 0) + (v or 0)
    return agg


def f_emp(s, asof, db):
    if not re.search(r"\b(?:nhan vien|nhan dien|nv)\b", s):
        return None
    from extra2 import _src
    src = _src(db)
    if not src:
        return None
    m = re.search(r"\b(?:nhan vien )?(?:ma )?(nv ?\d{2,4})\b", s)
    t = re.sub(r"\b(?:nhan vien|nhan dien|nv)\b", " ", s)
    t = re.sub(r"\bma\b|\bnv ?\d{2,4}\b", " ", t)
    if EMP_COND.search(t):
        return None
    if not re.search(r"\b(?:doanh thu|dthu|tien ban|tien hang|ban duoc|ban dc|ban gioi|tien)\b", s):
        return None
    p = _period(t, asof, db)
    if not p:
        return None
    agg = _emp_rev(db, src, *p)
    if not agg:
        return None
    if m:
        code = m.group(1).replace(" ", "").upper()
        keys = {k.upper().replace(" ", ""): k for k in agg}
        if code not in keys:
            return None
        return "number", _num(agg[keys[code]]), "w-emp-revenue", f"{code} {p[0]}..{p[1]}"
    if re.search(r"\b(?:nao|ai)\b", s) and re.search(r"\b(?:cao nhat|nhieu nhat|nhieu tien nhat|ban gioi nhat|gioi nhat|lon nhat)\b", s):
        best = sorted(agg.items(), key=lambda kv: -kv[1])
        if len(best) > 1 and best[0][1] == best[1][1]:
            return None
        return "string", best[0][0], "w-emp-top", f"{p[0]}..{p[1]} {best[:2]}"
    return None


# ------------------------------------------------------------------ cau chu quan -> unanswerable (rulebook muc 7)
# (KHONG dua: "ua chuong nhat", "trung thanh nhat", "nha cung cap chinh", "tot nhat" -> co the la cau tinh duoc)
UNANS_RX = re.compile(r"\b(?:chat luong|ngon nhat|kho tinh nhat|trung thuc nhat|lanh nghe|tan tam|uy tin|tay nghe"
                      r"|hay khen|hay doi y|dep nhat|de thuong|than thien|le phep|chu dao|quy men|nhiet tinh)\b")


def f_unans(s, asof, db):
    if UNANS_RX.search(s):
        return "unanswerable", None, "w-unanswerable", "subjective"
    return None


FAMILIES = [f_mtd_growth, f_avg_order, f_shift, f_drug, f_emp, f_unans]


def build_v9(question: str, as_of: str, db, canon, fix):
    asof = dt.date.fromisoformat(as_of[:10])
    try:
        # canon xoa chu "roi" -> "thang roi"/"tuan roi" mat nghia; doi truoc thanh "truoc"
        # (khong dua cau da norm vao canon: norm xoa dau '%')
        q0 = re.sub(r"\b(tháng|thang|tuần|tuan|th) (?:rồi|roi|rùi|rui)\b", r"\1 trước", question, flags=re.I)
        s = fix(canon(q0))
    except Exception:
        return None
    for f in FAMILIES:
        try:
            r = f(s, asof, db)
        except Exception:
            r = None
        if r:
            return r
    return None
