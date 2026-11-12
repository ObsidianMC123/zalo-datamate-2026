"""v10 (02/11/2026): CONG NO tai het ngay X (rulebook muc 4), doc them phieu thu tu file goc khi cache thieu.

  v-debt-total : tong no con lai het ngay X            (number)
  v-debt-count : so khach con no het ngay X            (number, bo khach le)
  v-debt-top   : N khach no nhieu nhat + so tien       (table khach_hang/so_tien_no)
  v-debt-aging : no chia tuoi 0-7 / 8-15 / tren 15     (list)
  v-debt-older : no cua cac don dat qua/hon N ngay     (number)
No 1 don = tong don - cac khoan tra den het ngay X (>0). Bo don huy, don COD, don san TMDT.
Tat: set DATAMATE_V10=0
"""
from __future__ import annotations
import datetime as dt, functools, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "datamate"))
from solver import norm, number, date as _date  # noqa: E402
import imports as I  # noqa: E402

C_OID = ["ma hoa don", "so hd", "ma don", "ma bill", "ma don hang", "mahoadon", "so hoa don", "ma hd", "ma gd", "ma chung tu"]
C_PDATE = ["thoi gian thu", "ngay thu", "ngay tt", "ngaygiothu", "thoi gian", "ngay thanh toan", "ngay"]
C_PAMT = ["so tien thu", "tien thu", "gia tri", "so tien", "tien", "sotienthu"]


def _is_pay(t):
    return bool(re.search(r"thu|quy|thanh ?toan|payment", norm(t))) and "nhap" not in norm(t).replace(" ", "")


@functools.lru_cache(maxsize=16)
def _raw_payments(src_dir, ids_key):
    ids = set(ids_key.split("\x00"))
    best = None
    for tname, cols, rows in I._tables(src_dir, _is_pay):
        co, cd, ca = I._pick(cols, C_OID), I._pick(cols, C_PDATE), I._pick(cols, C_PAMT)
        if not (co and cd and ca) or not rows:
            continue
        hit = sum(1 for r in rows[:3000] if str(r.get(co)).strip() in ids)
        if hit < 0.5 * min(3000, len(rows)):
            continue
        out = []
        for r in rows:
            d = _date(r.get(cd)) if r.get(cd) not in (None, "") else None
            if d:
                out.append((str(r.get(co)).strip(), d, number(r.get(ca))))
        if best is None or len(out) > len(best):
            best = out
    return best


@functools.lru_cache(maxsize=16)
def _state(db_path, src_dir):
    import sqlite3
    db = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        orders = db.execute("SELECT id, order_date, status, COALESCE(customer,''), COALESCE(channel,''), "
                            "COALESCE(payment,''), total FROM orders").fetchall()
        pays = db.execute("SELECT order_id, payment_date, amount FROM payments").fetchall()
        cust = dict(db.execute("SELECT customer_code, name FROM customers WHERE name IS NOT NULL AND name!=''").fetchall())
    finally:
        db.close()
    if not orders:
        return None
    if not pays:
        ids = "\x00".join(o[0] for o in orders)
        raw = _raw_payments(src_dir, ids) if src_dir else None
        if not raw:
            return None
        pays = [(a, b.isoformat(), c) for a, b, c in raw]
    po = {}
    for oid, d, amt in pays:
        dd = _date(d)
        if dd is None or amt is None:
            continue
        po.setdefault(oid, []).append((dd, float(amt)))
    paid_cov = sum(1 for o in orders if o[0] in po) / len(orders)
    if paid_cov < 0.6:  # phieu thu khong phu don -> khong tin
        return None
    od = []
    for oid, d, stt, c, ch, pm, tot in orders:
        if stt == "cancel" or tot is None:
            continue
        n_pm, n_ch = norm(pm), norm(ch)
        if re.search(r"\bcod\b|thu ho", n_pm) or re.search(r"shopee|lazada|tiki|tiktok|\bsan\b|marketplace|tmdt", n_ch):
            continue
        dd = _date(d)
        if dd is None:
            continue
        od.append((oid, dd, c.strip(), float(tot), sorted(po.get(oid, [])), bool(re.search(r"\bdebt\b|ghi no|cong no|\bno\b|tra sau|credit", n_pm))))
    return {"orders": od, "cust": cust, "maxd": max(o[1] for o in od) if od else None, "src": src_dir}


def _debts(S, X):
    out = []
    for oid, d, c, tot, ps, _dbt in S["orders"]:
        if d > X:
            continue
        p = sum(a for pd, a in ps if pd <= X)
        r = round(tot - p, 2)
        if r > 0.5:
            out.append((oid, d, c, r))
    return out


def _walkin(c):
    n = norm(c)
    return not n or n in ("khach le", "kl", "khach vang lai", "le", "walk in", "guest", "none")


def _cname(S, c):
    n = S["cust"].get(c)
    if not n and re.fullmatch(r"[A-Za-z]{1,5}[-_]?\d{2,}", c or ""):
        n = _raw_cust(S.get("src")).get(c)
        if not n:
            return None
    n = n or c
    n = re.sub(r"\s*[\(\[\-\u2013,:|/]?\s*(?:sdt|dt|tel)?[:.]?\s*\+?(?:84|0)[\d .]{7,13}\d\s*[\)\]]?\s*$", "", str(n), flags=re.I).strip()
    n = re.sub(r"\s*[\-\u2013,:|/]\s*$", "", n).strip()
    return n or None


@functools.lru_cache(maxsize=16)
def _raw_cust(src_dir):
    out = {}
    if not src_dir:
        return out
    want = lambda t: bool(re.search(r"khach", norm(t)))
    for tname, cols, rows in I._tables(src_dir, want):
        cc = I._pick(cols, ["ma khach hang", "ma kh", "ma khach", "customer code", "makhachhang"])
        cn = I._pick(cols, ["ten khach hang", "ten khach", "ho ten", "ho ten khach", "ho va ten", "ten kh", "tenkhachhang"])
        if not (cc and cn) or len(rows) > 50000:
            continue
        for r in rows:
            a, b = r.get(cc), r.get(cn)
            if a not in (None, "") and b not in (None, ""):
                out.setdefault(str(a).strip(), str(b).strip())
    return out


def _date_x(s, asof):
    m = re.search(r"\b(\d{1,2}) (\d{1,2}) (20\d\d)\b", s)
    if m and re.search(r"\b(?:het ngay|den ngay|toi ngay|tinh den|tinh toi|den het|toi het|tai ngay|cuoi ngay|ngay)\b", s):
        try:
            return dt.date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
        except ValueError:
            return None
    if re.search(r"\b(?:hom nay|hien tai|bay gio|hien gio)\b", s) and not re.search(r"\b\d{1,2} \d{1,2} 20\d\d\b", s):
        return asof
    return None


DEBT = r"\b(?:con no|dang no|cong no|no con lai|tien no|khach no|no chua|chua tra het|chua tra xong|thieu tien|tuoi no|no nhieu)\b"
BADD = re.compile(r"\b(?:no them|tra no|thu no|tra duoc|thu duoc|doi duoc|trong thang|thang \d|tuan|quy|ncc|cung cap|nhap"
                  r"|gop|tra gop|ky|hop dong|trung binh|binh quan|%|phan tram|ti le|ty le)\b")


FLOW_ADD = r"\b(?:no them|ghi no them|mua chiu them|chiu them)\b"
FLOW_PAY = r"\b(?:tra no|tra bot no|thu no|tra duoc|tra dc|thu hoi|doi duoc|doi dc|tra lai|tra bot)\b"


def _flow(s, asof, db):
    two = re.search(FLOW_ADD, s) and re.search(FLOW_PAY, s)
    one = (not re.search(FLOW_ADD, s)) and re.search(r"\b(?:tra no|tra bot no|thu no|thu hoi .*cong no|doi duoc .*no|doi dc .*no"
                                                     r"|tra no cho|cong no tu khach)\b", s)
    if not (two or one):
        return None
    if re.search(r"\b(?:con no|chua tra het|het ngay|ncc|cung cap|nhap|gop|ky|%|phan tram|trung binh|binh quan|nao|ai)\b", s):
        return None
    f = db.execute("PRAGMA database_list").fetchone()[2]
    S = _state(f, I._src_dir(db))
    if not S or not S["orders"]:
        return None
    p = I._period(s, asof, None, [o[1] for o in S["orders"]])
    if not p or p[1] > S["maxd"] + dt.timedelta(days=1):
        return None
    a, b = p
    dorders = [o for o in S["orders"] if o[5]]
    if len(dorders) < 5:
        return None
    sel = dorders
    who = None
    if two or re.search(r"\bkhach [a-z]+ [a-z]+", s):
        names = {}
        for o in dorders:
            nm = _cname(S, o[2])
            if nm and not _walkin(o[2]):
                names.setdefault(norm(nm), set()).add(o[2])
        hits = [k for k in names if len(k.split()) >= 2 and re.search(r"(?:^|\s)" + re.escape(k) + r"(?:\s|$)", s)]
        if two and len(hits) != 1:
            return None
        if hits:
            if len(hits) != 1:
                return None
            who = hits[0]
            sel = [o for o in dorders if o[2] in names[who]]
        elif not two and re.search(r"\bkhach (?!hang\b|tra\b|mua\b|no\b)[a-z]+ [a-z]+", s):
            return None
    add = sum(max(0.0, o[3] - sum(x for pd, x in o[4] if pd == o[1])) for o in sel if a <= o[1] <= b)
    pay = sum(x for o in sel for pd, x in o[4] if a <= pd <= b and pd > o[1])
    if two:
        return "list", [_n(add), _n(pay)], "v-debt-flow2", f"{who} {a}..{b}"
    return "number", _n(pay), "v-debt-repay" if not who else "v-debt-repay-cust", f"{who} {a}..{b}"


def build_debt(question, as_of, db, canon, fix):
    try:
        s = fix(canon(question))
    except Exception:
        return None
    try:
        r = _flow(s, dt.date.fromisoformat(as_of[:10]), db)
    except Exception:
        r = None
    if r:
        return r
    if not re.search(DEBT, s) and not re.search(r"\bno\b", s):
        return None
    if not re.search(r"\bno\b|cong no|thieu tien|chua tra", s):
        return None
    if BADD.search(s):
        return None
    asof = dt.date.fromisoformat(as_of[:10])
    X = _date_x(s, asof)
    if not X or X > asof:
        return None
    try:
        f = db.execute("PRAGMA database_list").fetchone()[2]
    except Exception:
        return None
    src = I._src_dir(db)
    S = _state(f, src)
    if not S or not S["orders"] or X > S["maxd"] + dt.timedelta(days=1):
        return None
    if X < min(o[1] for o in S["orders"]):
        return None
    D = _debts(S, X)
    n_before = sum(1 for o in S["orders"] if o[1] <= X)
    if not D or len(D) > max(150, 0.01 * n_before):  # qua nhieu don con no -> phieu thu khong day du
        return None
    # aging 0-7 / 8-15 / tren 15
    if re.search(r"\b0 7\b", s) and re.search(r"\b8 15\b", s) and re.search(r"\btren 15\b", s):
        b = [0.0, 0.0, 0.0]
        for oid, d, c, r in D:
            age = (X - d).days
            b[0 if age <= 7 else (1 if age <= 15 else 2)] += r
        return "list", [_n(v) for v in b], "v-debt-aging", f"X={X} n={len(D)}"
    m = re.search(r"\b(?:qua|hon|tren|lau hon|truoc)\s+(\d{1,3})\s+ngay\b", s)
    if m:
        if not re.search(r"\b(?:tong|bao nhieu|bnhiu|bn|nhieu)\b", s) or re.search(r"\b(?:khach nao|may khach|bao nhieu khach|so khach)\b", s):
            return None
        N = int(m.group(1))
        v = sum(r for oid, d, c, r in D if (X - d).days > N)
        return "number", _n(v), "v-debt-older", f"X={X} N={N}"
    mt = re.search(r"\b(\d{1,2}) khach\b", s)
    if mt and re.search(r"\b(?:nhieu nhat|lon nhat|cao nhat|nhieu nhut|nhiu nhat)\b", s):
        k = int(mt.group(1))
        agg = {}
        for oid, d, c, r in D:
            if _walkin(c):
                continue
            agg[c] = agg.get(c, 0) + r
        top = sorted(agg.items(), key=lambda kv: -kv[1])
        if len(top) < k or (len(top) > k and abs(top[k - 1][1] - top[k][1]) < 0.5):
            return None
        rows = [[_cname(S, c), _n(v)] for c, v in top[:k]]
        if any(r[0] is None for r in rows):
            return None
        return "table", {"columns": ["khach_hang", "so_tien_no"], "rows": rows}, "v-debt-top", f"X={X}"
    if re.search(r"\b(?:bao nhieu khach|may khach|so khach|bnhiu khach|bn khach|nhieu khach|nhieu nguoi|may nguoi|bao nhieu nguoi|nhiu khach|nhieu ng)\b", s):
        cs = {c for oid, d, c, r in D if not _walkin(c)}
        return "number", len(cs), "v-debt-count", f"X={X}"
    if re.search(r"\b(?:khach|cua hang|tiem|shop|quan)\b", s) and re.search(r"\b(?:tong|bao nhieu|bnhiu|bn|nhieu|nhiu)\b", s) \
            and not re.search(r"\b(?:khach [a-z]+ [a-z]+ [a-z]+ con no|khach nao|ai)\b", s):
        if re.search(r"\bkhach (?!hang\b|con\b|no\b|dang\b|chua\b|thieu\b)[a-z]+\b", s):
            return None
        return "number", _n(sum(r for _, _, _, r in D)), "v-debt-total", f"X={X} n={len(D)}"
    return None


def _n(v):
    r = round(float(v), 2)
    return int(r) if float(r).is_integer() else r
