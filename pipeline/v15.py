"""v15 (13/11/2026, sau public v13c +0.50100): 3 dang cau don hang dang abstain tren public.
Chi chay khi cau con abstain sau v11/v14. Tat: set DATAMATE_V15=0.
  k15-grp-orders : "thang X so don co mua (it nhat mot mat hang) nhom <nhom hang>" -> number
                   COUNT(DISTINCT don valid trong thang, <= as_of) co >= 1 dong hang thuoc products.product_group
  k15-minrev     : "thang X bao nhieu/may don tien hang (dat) tu N tro len"       -> number
                   COUNT don valid, revenue >= N (giong y-orders-min-rev / orders-min-revenue)
  k15-cgrp-avg   : "khach nhom <nhom khach> thang X trung binh moi don bao nhieu tien" -> number
                   AVG(revenue) don valid cua khach thuoc customers.customer_group, lam tron so nguyen
"""
from __future__ import annotations
import calendar, datetime as dt, os, re, unicodedata

V15_OFF = os.environ.get("DATAMATE_V15", "1") == "0"
MON = re.compile(r"\b(?:thang |th |t )(\d{1,2}) (20\d\d)\b")
OTHER = re.compile(r"\b(?:khach le|nhan vien|nv ?\d+|ca sang|ca chieu|ca toi|kenh|zalo|tai quay|online|tien mat|chuyen khoan"
                   r"|huy|tra hang|tra lai|giao|dot|chuyen|ban chiu|no|tuan|quy|nam nay|cung ky|so voi|tang|giam|ngay)\b")


def _A(s):
    s = unicodedata.normalize("NFD", str(s or "").lower()).replace("\u0111", "d")
    return re.sub(r"\s+", " ", "".join(c for c in s if unicodedata.category(c) != "Mn")).strip()


def _month(s, asof):
    ms = MON.findall(s)
    if len(ms) != 1 or re.search(r"\bthang (?:nay|ni|truoc|roi)\b", s):
        if not ms and re.search(r"\bthang (?:nay|ni)\b", s) and not re.search(r"\b20\d\d\b", s):
            a = dt.date(asof.year, asof.month, 1)
            return a, asof
        return None
    m, y = int(ms[0][0]), int(ms[0][1])
    if not 1 <= m <= 12:
        return None
    a = dt.date(y, m, 1)
    b = dt.date(y, m, calendar.monthrange(y, m)[1])
    if a > asof:
        return None
    return a, min(b, asof)


def _match(phrase_src, names):
    """ten nhom (bo dau) xuat hien ngay sau 'nhom ' trong cau, khop dai nhat, phai la duy nhat."""
    hits = []
    for n in names:
        an = _A(n)
        if an and re.search(r"\bnhom " + re.escape(an) + r"\b", phrase_src):
            hits.append((len(an), n))
    if not hits:
        return None
    hits.sort(reverse=True)
    if len(hits) > 1 and hits[0][0] == hits[1][0]:
        return None
    return hits[0][1]


def _names(db, sql):
    try:
        return [r[0] for r in db.execute(sql).fetchall() if r[0] and str(r[0]).strip()]
    except Exception:
        return []


def build_v15(question, as_of, db, canon):
    if V15_OFF:
        return None
    s = canon(question)
    asof = dt.date.fromisoformat(as_of[:10])
    cnt_q = re.search(r"\b(?:so|may|bao nhieu|bn) (?:don|dong)\b", s)

    # --- so don co tien hang tu N tro len
    m = re.search(r"\btien hang (?:dat |tu |dat tu |tu muc )?(\d{1,3}(?: \d{3})+|\d+)( ?k| ?d| dong| nghin| ngan)?(?: dong| d)? tro len\b", s)
    if cnt_q and m and not OTHER.search(s) and not re.search(r"\b(?:khach|nhom|mat hang|san pham)\b", s):
        per = _month(s, asof)
        if not per or re.search(r"\bthang (?:nay|ni)\b", s):
            return None
        v = int(m[1].replace(" ", ""))
        u = (m[2] or "").strip()
        if u in ("k", "nghin", "ngan"):
            v *= 1000
        if v < 1000:
            return None
        a, b = per
        n = db.execute("SELECT COUNT(*) FROM orders WHERE status='valid' AND revenue>=? AND order_date>=? AND order_date<=?",
                       (v, a.isoformat(), b.isoformat() + "T99")).fetchone()[0]
        tot = db.execute("SELECT COUNT(*) FROM orders WHERE status='valid' AND order_date>=? AND order_date<=?",
                         (a.isoformat(), b.isoformat() + "T99")).fetchone()[0]
        if not tot:
            return None
        return "number", int(n), "k15-minrev", f"{a}..{b} >= {v}"

    # --- so don co mua hang nhom X (nhom hang hoa)
    if cnt_q and re.search(r"\bnhom\b", s) and re.search(r"\b(?:mua|co it nhat|co mat hang|co hang)\b", s) \
            and not re.search(r"\bkhach\b", s) and not OTHER.search(s) and not re.search(r"\b(?:doanh thu|tien|phan tram|ti le|ty le)\b", s):
        per = _month(s, asof)
        if not per or re.search(r"\bthang (?:nay|ni)\b", s):
            return None
        from extra2 import catalog, _src
        src_info = _src(db)
        by_name, by_code, cat_grps, _ = catalog(src_info[0] / "data" / src_info[1]) if src_info else ({}, {}, set(), {})
        all_grps = list(dict.fromkeys(_names(db, "SELECT DISTINCT product_group FROM products") + sorted(cat_grps)))
        g = _match(s, all_grps)
        if not g:
            return None
        a, b = per
        prod = {}
        for sku, name, pg in db.execute("SELECT sku, name, product_group FROM products"):
            if name:
                prod.setdefault(_A(name), set()).add(pg)
        for nm, pg in by_name.items():
            if pg:
                prod.setdefault(_A(nm), set()).add(pg)
        skus = list({r[0] for r in db.execute("SELECT sku FROM products WHERE product_group=? AND sku IS NOT NULL AND sku!=''", (g,))}
                    | {cd for cd, pg in by_code.items() if pg == g})
        names = []
        for (pn,) in db.execute("SELECT DISTINCT product FROM order_lines WHERE product IS NOT NULL"):
            gs = prod.get(_A(pn))
            if gs is not None:
                if len(gs) > 1 and g in gs:
                    return None  # cung ten, khac nhom -> khong chac
                if g in gs:
                    names.append(pn)
        if not names and not skus:
            return None
        ph_n = ",".join("?" * len(names)) or "NULL"
        ph_s = ",".join("?" * len(skus)) or "NULL"
        n = db.execute(f"SELECT COUNT(DISTINCT o.id) FROM orders o JOIN order_lines l ON l.order_id=o.id "
                       f"WHERE (l.product IN ({ph_n}) OR l.sku IN ({ph_s})) AND o.status='valid' "
                       f"AND o.order_date>=? AND o.order_date<=?",
                       (*names, *skus, a.isoformat(), b.isoformat() + "T99")).fetchone()[0]
        if not n:
            return None
        return "number", int(n), "k15-grp-orders", f"{a}..{b} grp={g} names={len(names)} skus={len(skus)}"

    # --- khach nhom X trung binh moi don bao nhieu tien
    if re.search(r"\bkhach nhom\b", s) and re.search(r"\b(?:trung binh|binh quan)\b", s) and re.search(r"\bdon\b", s) \
            and re.search(r"\btien\b|gia tri|da tri", s) and not OTHER.search(s) and not re.search(r"\b(?:phan tram|ti le|ty le|mat hang|san pham)\b", s):
        per = _month(s, asof)
        if not per:
            return None
        g = _match(s, _names(db, "SELECT DISTINCT customer_group FROM customers"))
        if not g:
            return None
        a, b = per
        r = db.execute("SELECT AVG(o.revenue), COUNT(*) FROM orders o JOIN customers c ON c.customer_code=o.customer "
                       "WHERE c.customer_group=? AND o.status='valid' AND o.order_date>=? AND o.order_date<=?",
                       (g, a.isoformat(), b.isoformat() + "T99")).fetchone()
        if not r or not r[1]:
            return None
        return "number", int(round(r[0])), "k15-cgrp-avg", f"{a}..{b} cgrp={g} n={r[1]}"
    return None
