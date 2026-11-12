"""v8 (02/11/2026): viec 3 (qualified-revenue) + viec 4 (time-period) + viec 6 (tu kiem du lieu) + mo rong doc danh muc.
Chi chay lam FALLBACK khi v7 abstain (common.predict_one). Tat ca module: set DATAMATE_V8=0.

Cac kind moi (deu kiem tren train truoc khi mo gate, tools/s26_eval_v8.py):
  y-group-share     : "nhom X chiem bao nhieu (%) doanh thu <ky>"   -> percent, nhom tra theo DANH MUC (doc them file goc)
  y-group-revenue   : "doanh thu nhom X <ky> la bao nhieu"           -> number
  y-orders-min-rev  : "<ky> bao nhieu don co doanh thu tu X tro len" -> number (don valid, revenue >= X)
  y-days-min-rev    : "<ky> may ngay doanh thu dat X tro len"        -> number (ngay co tong doanh thu valid >= X)
  y-tet-*           : "dip Tet YYYY" theo calendar.csv (23 thang Chap -> het mung 10 thang Gieng)
  dialect|          : tieng dia phuong (bua ni, tuan ni, thang ba...) -> chay lai pipeline v7 tren cau da sua
Nguyen tac: cau phai khop ngu phap chat (con tu la -> abstain); du lieu phai qua kiem tra suc khoe (health()).
"""
from __future__ import annotations
import csv, datetime as dt, functools, os, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "datamate"))
from datamate_rule_planner import parse_period, norm  # noqa: E402

V8_OFF = os.environ.get("DATAMATE_V8", "1") == "0"
SRC: dict = {}  # duong dan cache sqlite (normcase) -> (split_dir, biz)


def register(cache_path, split_dir, biz):
    SRC[os.path.normcase(str(pathlib.Path(cache_path).resolve()))] = (pathlib.Path(split_dir), biz)


def _src(db):
    try:
        f = db.execute("PRAGMA database_list").fetchone()[2]
    except Exception:
        return None
    return SRC.get(os.path.normcase(str(pathlib.Path(f).resolve()))) if f else None


# ------------------------------------------------------------------ viec 6: suc khoe du lieu
def health(db):
    """Dem nhanh de biet biz nao doc thieu. Tra dict."""
    x = lambda s: db.execute(s).fetchone()[0]
    h = {}
    try:
        h["orders"] = x("SELECT COUNT(*) FROM orders")
        h["lines"] = x("SELECT COUNT(*) FROM order_lines")
        h["orders_w_lines"] = x("SELECT COUNT(DISTINCT order_id) FROM order_lines")
        h["customers"] = x("SELECT COUNT(*) FROM customers")
        h["orders_w_cust"] = x("SELECT COUNT(*) FROM orders WHERE customer IS NOT NULL AND TRIM(customer)!=''")
        rv = x("SELECT COALESCE(SUM(revenue),0) FROM orders WHERE status='valid'")
        la = x("SELECT COALESCE(SUM(l.amount),0) FROM order_lines l JOIN orders o ON o.id=l.order_id WHERE o.status='valid'")
        h["rev_lines_gap"] = abs(rv - la) / rv if rv else 1.0
    except Exception:
        h["error"] = True
    return h


LINE_KINDS = {"product-quantity", "product-revenue", "top-products", "top-product", "group-share", "group-revenue",
              "x-unit-qty", "size-volume", "base-unit-quantity", "products-min-orders", "item-unit-price",
              "price-change-qty-pct", "x-top-product", "x-top-products", "x-prod-min-orders", "y-group-share",
              "y-group-revenue", "y-tet-top-product"}
CUST_KINDS = {"customer-repeat-rate", "repeat-customer-count", "most-frequent-customer", "customer-group-share",
              "customer-group-revenue", "x-top-spender", "x-top-spenders", "x-cust-min-orders"}


def health_veto(db, kind):
    """Viec 6: kind dung order_lines ma biz khong co dong hang / dong hang lech doanh thu -> abstain.
    Kind dung khach ma khong don nao ghi khach -> abstain. Tra ly do (str) hoac None."""
    if kind not in LINE_KINDS and kind not in CUST_KINDS:
        return None
    h = health(db)
    if h.get("error"):
        return "health-error"
    if kind in LINE_KINDS:
        if not h["lines"]:
            return "no-lines"
        if h["orders"] and h["orders_w_lines"] < 0.95 * h["orders"]:
            return "lines-coverage"
        if h["rev_lines_gap"] > 0.01:
            return "lines-revenue-gap"
    if kind in CUST_KINDS and not h["orders_w_cust"]:
        return "no-customers"
    return None


# ------------------------------------------------------------------ mo rong doc: danh muc hang (nhom hang)
NAME_COLS = ["ten hang hoa", "ten san pham", "ten mat hang", "ten hang", "ten mon", "ten sp", "hang ban", "mat hang",
             "hang hoa", "san pham", "hang", "mon", "tengoi", "ten goi", "item"]
GROUP_COLS = ["nhom hang hoa", "nhom hang", "nhom hang 3 cap", "nhom san pham", "nhom", "danh muc", "danhmuc",
              "loai san pham", "loai hang", "phan loai", "loai"]
CODE_COLS = ["ma hang hoa", "ma hang", "ma sku", "sku", "ma sp", "ma san pham", "ma san pham ban", "ma h hoa", "mahanghoa",
             "ma hh"]
ALIAS_COLS = ["ten goi khac", "ghi tat"]
MAX_CAT_ROWS = 5000


def _pick(cols, wanted):
    nc = {norm(c): c for c in cols if c}
    for w in wanted:
        if w in nc:
            return nc[w]
    return None


def _tables(path):
    """Sinh (ten, [dict rows]) cho file nho (<= MAX_CAT_ROWS dong)."""
    p = str(path)
    if p.lower().endswith(".csv"):
        for enc in ("utf-8-sig", "cp1258", "latin1"):
            try:
                with open(p, encoding=enc, newline="") as f:
                    sample = f.read(4096); f.seek(0)
                    try:
                        delim = csv.Sniffer().sniff(sample, delimiters=",;\t").delimiter
                    except Exception:
                        delim = ","
                    rows = []
                    for i, r in enumerate(csv.DictReader(f, delimiter=delim)):
                        if i >= MAX_CAT_ROWS:
                            return
                        rows.append(r)
                    yield os.path.basename(p), rows
                    return
            except UnicodeError:
                continue
    elif p.lower().endswith(".xlsx"):
        from openpyxl import load_workbook
        wb = load_workbook(p, read_only=True, data_only=True)
        try:
            for ws in wb:
                it = ws.iter_rows(values_only=True)
                hdr = None
                for ix, row in enumerate(it):
                    if ix >= 12:
                        break
                    vals = [str(x).strip() if x is not None else "" for x in row]
                    if sum(bool(v) for v in vals) >= 2 and _pick(vals, NAME_COLS) and _pick(vals, GROUP_COLS + ALIAS_COLS):
                        hdr = vals
                        break
                if not hdr:
                    continue
                rows = []
                too_big = False
                for i, row in enumerate(it):
                    if i >= MAX_CAT_ROWS:
                        too_big = True
                        break
                    rows.append({k: v for k, v in zip(hdr, row) if k})
                if not too_big:
                    yield "%s[%s]" % (os.path.basename(p), ws.title), rows
        finally:
            wb.close()


@functools.lru_cache(maxsize=64)
def catalog(src_dir):
    """Doc moi file nho trong thu muc biz co cot ten hang + cot nhom -> {norm(ten)|code: nhom}, {nhom}.
    Tra (by_name, by_code, groups, alias) ; khong chac thi tra rong."""
    by_name, by_code, alias = {}, {}, {}
    conflict = set()
    d = pathlib.Path(src_dir)
    if not d.is_dir():
        return {}, {}, set(), {}
    for f in sorted(d.iterdir()):
        if f.suffix.lower() not in (".csv", ".xlsx"):
            continue
        try:
            for _, rows in _tables(f):
                if not rows:
                    continue
                cols = list(rows[0].keys())
                cn, cg, cc = _pick(cols, NAME_COLS), _pick(cols, GROUP_COLS), _pick(cols, CODE_COLS)
                ca = _pick(cols, ALIAS_COLS)
                if not cn:
                    continue
                if ca:  # bang ghi tat -> ten day du
                    for r in rows:
                        a, n = r.get(ca), r.get(cn)
                        if a and n:
                            alias[norm(a)] = str(n).strip()
                if not cg:
                    continue
                vals = {str(r.get(cg)).strip() for r in rows if r.get(cg) not in (None, "")}
                if not (2 <= len(vals) <= 80) or len(vals) > 0.8 * len(rows):
                    continue
                for r in rows:
                    n, g = r.get(cn), r.get(cg)
                    if n in (None, "") or g in (None, ""):
                        continue
                    g = str(g).strip()
                    k = norm(n)
                    if k in by_name and by_name[k] != g:
                        conflict.add(k)
                    by_name[k] = g
                    if cc and r.get(cc) not in (None, ""):
                        by_code[str(r.get(cc)).strip()] = g
        except Exception:
            continue
    for k in conflict:
        by_name.pop(k, None)
    return by_name, by_code, set(by_name.values()) | set(by_code.values()), alias


def _groups_for(db):
    """Ket hop bang products (adapter) + danh muc doc them. -> (map name->group, map sku->group, set groups)"""
    by_name, by_code = {}, {}
    try:
        for sku, name, g in db.execute("SELECT sku, name, product_group FROM products WHERE product_group IS NOT NULL "
                                       "AND TRIM(product_group)!=''"):
            if name:
                by_name[norm(name)] = g
            if sku:
                by_code[str(sku)] = g
    except Exception:
        pass
    s = _src(db)
    if s:
        cn, cc, _, al = catalog(str(s[0] / "data" / s[1]))
        for k, v in cn.items():
            by_name.setdefault(k, v)
        for ab, full in al.items():  # sheet "Ghi tat": dong hang ghi ten viet tat
            g = cn.get(norm(full))
            if g and ab not in by_name:
                by_name[ab] = g
        for k, v in cc.items():
            by_code.setdefault(k, v)
    return by_name, by_code, set(by_name.values()) | set(by_code.values())


# ------------------------------------------------------------------ thoi gian
DIALECT = [
    (r"\bbua (?:ni|nay)\b", "hom nay"), (r"\bhom ni\b", "hom nay"), (r"\b(tuan|thang|nam) ni\b", r"\1 nay"),
    (r"\bthang muoi mot\b", "thang 11"), (r"\bthang muoi hai\b", "thang 12"), (r"\bthang gieng\b", "thang 1"),
    (r"\bthang hai\b", "thang 2"), (r"\bthang ba\b", "thang 3"), (r"\bthang tu\b(?! (?:dau|ngay|\d))", "thang 4"),
    (r"\bthang sau\b(?! (?:do|nua))", "thang 6"), (r"\bthang bay\b", "thang 7"), (r"\bthang tam\b", "thang 8"),
    (r"\bthang chin\b", "thang 9"), (r"\bthang muoi\b", "thang 10"),
    (r"\b(?:tu )?dau nam (?:toi|den) (?:gio|chu|nay|bay gio)\b", "tu dau nam"),
]
_DIA = [(re.compile(a), b) for a, b in DIALECT]


def dialect(question):
    s = " " + norm(question) + " "
    for rx, rep in _DIA:
        s = rx.sub(rep, s)
    return re.sub(r"\s+", " ", s).strip()


TIME_RX = (r"\bthang \d{1,2}(?: \d{4})?\b|\bquy [1-4](?: \d{4})?\b|\btuan (?:nay|truoc|roi)\b|\bthang (?:nay|truoc|roi)\b|"
           r"\bhom (?:nay|qua)\b|\b\d{1,3} ngay gan nhat\b|\btu dau nam\b|\bngay \d{1,2} \d{1,2} \d{4}\b")


def _span(db):
    r = db.execute("SELECT MIN(order_date), MAX(order_date) FROM orders").fetchone()
    if not r or not r[0]:
        return None
    return dt.date.fromisoformat(r[0][:10]), dt.date.fromisoformat(r[1][:10])


def prep(s):
    """chuan hoa them: '7 25 ...' dau cau -> thang 7 2025; 'thang 5 nam 2026' -> 'thang 5 2026'."""
    s = re.sub(r"^(\d{1,2}) (2[3-9])\b", r"thang \1 20\2", s)
    s = re.sub(r"^(\d{1,2}) (20\d\d)\b", r"thang \1 \2", s)
    s = re.sub(r"\bthang (\d{1,2}) nam (20\d\d)\b", r"thang \1 \2", s)
    s = re.sub(r"\b(?:th|thg|t)(\d{1,2}) (20\d\d)\b", r"thang \1 \2", s)
    return s


def period(s, asof, db):
    if len(re.findall(TIME_RX, s)) != 1:
        return None
    a, b, k = parse_period(s, asof)
    if a is None:
        return None
    b = min(b, asof)
    sp = _span(db)
    if not sp or a < sp[0] or a > sp[1] or b < a:
        return None
    return a, b


def _w(a, b, extra=""):
    return ("o.status='valid' AND o.order_date >= '%s' AND o.order_date < '%s'%s"
            % (a.isoformat(), (b + dt.timedelta(days=1)).isoformat(), extra))


def _num(v):
    v = round(float(v), 2)
    return int(v) if v.is_integer() else v


# ------------------------------------------------------------------ tien: "3tr7", "11 cu", "40 000 dong", "410k"
def money(s):
    """Tim dung 1 so tien trong cau. Tra (gia tri, chuoi khop) hoac None."""
    pats = [
        (r"\b(\d{1,3}) ?(?:tr|trieu|cu)(\d{1,3})?\b", lambda m: int(m[1]) * 1_000_000 + (int(m[2]) * 10 ** (6 - len(m[2])) if m[2] else 0)),
        (r"\b(\d{1,3}(?: \d{3}){1,3})(?: dong| d| vnd)?\b", lambda m: int(m[1].replace(" ", ""))),
        (r"\b(\d{1,4}) ?(?:k|nghin|ngan)\b", lambda m: int(m[1]) * 1000),
    ]
    found = []
    for rx, f in pats:
        for m in re.finditer(rx, s):
            found.append((m.start(), m.end(), f(m), m[0]))
    found.sort()
    out = []
    for f in found:  # bo khop chong nhau
        if out and f[0] < out[-1][1]:
            continue
        out.append(f)
    if len(out) != 1:
        return None
    return out[0][2], out[0][3]


# ------------------------------------------------------------------ residual
FILL = set(("cho hoi xem giup gium jum check coi toi biet minh mk e oi ad chi anh la do the vay nhi nha nhe ha a z "
            "ta roi cua hang quan tiem shop trong ne nhe dem duoc ca cua").split())


def _residual(s, allowed, remove=()):
    for rx in (TIME_RX,) + tuple(remove):
        s = re.sub(rx, " ", s)
    return [t for t in s.split() if t not in FILL and t not in allowed]


# ------------------------------------------------------------------ families
SHARE_RX = r"\b(?:chiem|ti trong|ty trong|dong gop|phan tram)\b"
REV_RX = r"\b(?:doanh thu|tien ban|tien hang|revenue)\b"


def _group_amount(db, p, g, by_name, by_code):
    rows = db.execute("SELECT l.product, l.sku, SUM(l.amount) FROM order_lines l JOIN orders o ON o.id=l.order_id WHERE "
                      + _w(*p) + " GROUP BY l.product, l.sku").fetchall()
    tot = mapped = grp = 0.0
    for name, sku, amt in rows:
        amt = amt or 0
        tot += amt
        gg = by_code.get(str(sku)) if sku else None
        if gg is None:
            gg = by_name.get(norm(name))
        if gg is None and re.search(r"\bphi phuc vu\b|\bphi dich vu\b", norm(name or "")):
            mapped += amt
            continue
        if gg is not None:
            mapped += amt
            if gg == g:
                grp += amt
    return grp, tot, mapped


def f_group(s, asof, db):
    if not re.search(r"\bnhom\b", s) or re.search(r"\bkhach\b", s):
        return None
    share = re.search(SHARE_RX, s)
    rev = re.search(REV_RX, s) or re.search(r"\bban duoc bao nhieu tien\b", s)
    if not (share or rev):
        return None
    by_name, by_code, groups = _groups_for(db)
    if not groups:
        return None
    hits = []
    for g in groups:
        ng = norm(g)
        if ng and re.search(r"\bnhom (?:hang )?" + re.escape(ng) + r"\b", s):
            hits.append((len(ng), g, ng))
    if not hits:
        return None
    hits.sort(reverse=True)
    g, ng = hits[0][1], hits[0][2]
    if any(h[2] not in ng for h in hits[1:]):
        return None
    allowed = set(("nhom hang mat chiem bao nhieu may phan tram ti ty trong doanh thu tong ca cua hang dong gop tren la so "
                   "duoc ban tien revenue cua trong nhieu bnhiu bn").split())
    if _residual(s, allowed, (r"\bnhom (?:hang )?" + re.escape(ng) + r"\b",)):
        return None
    p = period(s, asof, db)
    if not p:
        return None
    grp, tot, mapped = _group_amount(db, p, g, by_name, by_code)
    if not tot or mapped < 0.98 * tot or not grp:
        return None  # viec 6: dong hang khong map duoc nhom -> khong tin
    rv = db.execute("SELECT COALESCE(SUM(o.revenue),0) FROM orders o WHERE " + _w(*p)).fetchone()[0]
    if not rv or abs(rv - tot) > 0.005 * rv:
        return None
    if share:
        return "percent", round(100.0 * grp / rv, 2), "y-group-share", g
    if re.search(r"\b(?:bao nhieu|may|bn)\b", s):
        return "number", _num(grp), "y-group-revenue", g
    return None


def f_min_rev(s, asof, db):
    if not re.search(r"\b(?:tro len|tro di|it nhat)\b", s):
        return None
    mo = money(s)
    if not mo:
        return None
    x, mtxt = mo
    days = re.search(r"\b(?:ngay|bua)\b", re.sub(r"\bngay \d{1,2} \d{1,2} \d{4}\b", " ", s))
    orders = re.search(r"\b(?:don|don hang|bill|hoa don)\b", s)
    if bool(days) == bool(orders):
        return None
    if not re.search(r"\b(?:doanh thu|tien hang|tien ban|ban duoc|gia tri)\b", s):
        return None
    if not re.search(r"\b(?:bao nhieu|may|so|dem|nhieu)\b", s):
        return None
    allowed = set(("co bao nhieu may so dem nhieu don hang bill hoa ngay bua doanh thu tien ban duoc gia tri dat tu tro len di "
                   "it nhat ca moi la trong dong d vnd").split())
    if _residual(s, allowed, (re.escape(mtxt),)):
        return None
    p = period(s, asof, db)
    if not p:
        return None
    if orders:
        v = db.execute("SELECT COUNT(*) FROM orders o WHERE " + _w(*p) + " AND o.revenue >= ?", (x,)).fetchone()[0]
        kind = "y-orders-min-rev"
    else:
        v = db.execute("SELECT COUNT(*) FROM (SELECT substr(o.order_date,1,10) d, SUM(o.revenue) r FROM orders o WHERE "
                       + _w(*p) + " GROUP BY d HAVING r >= ?)", (x,)).fetchone()[0]
        kind = "y-days-min-rev"
    if not v:
        return None
    return "number", v, kind, "%s>=%d" % ("%s..%s" % p, x)


# ------------------------------------------------------------------ Tet
@functools.lru_cache(maxsize=8)
def _calendar(split_dir):
    f = pathlib.Path(split_dir) / "calendar.csv"
    out = {}
    if not f.exists():
        return out
    with open(f, encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            if str(r.get("lunar_leap", "")).lower() == "true":
                continue
            try:
                out[(int(r["lunar_year"]), int(r["lunar_month"]), int(r["lunar_day"]))] = dt.date.fromisoformat(r["date"])
            except Exception:
                pass
    return out


def tet_range(split_dir, y):
    c = _calendar(str(split_dir))
    a, b = c.get((y - 1, 12, 23)), c.get((y, 1, 10))
    return (a, b) if a and b else None


def f_tet(s, asof, db):
    if not re.search(r"\btet\b", s) or re.search(r"\btet duong lich\b", s):
        return None
    src = _src(db)
    if not src:
        return None
    s2 = re.sub(r"\btet (?:am lich|nguyen dan|ta)\b", "tet", s)
    s2 = re.sub(r"\bdip tet\b|\bmua tet\b", "tet", s2)
    yrs = re.findall(r"\btet (?:nam )?(20\d\d)\b", s2)
    if re.search(r"\btet nam nay\b", s2):
        yrs.append(str(asof.year))
    if re.search(r"\btet nam (?:truoc|ngoai|roi)\b", s2):
        yrs.append(str(asof.year - 1))
    sp = _span(db)
    if not sp:
        return None

    def rng(y):
        r = tet_range(src[0], int(y))
        if not r or r[0] < sp[0] or r[1] > min(sp[1], asof):
            return None
        return r

    def rev(a, b):
        return db.execute("SELECT COALESCE(SUM(o.revenue),0) FROM orders o WHERE " + _w(a, b)).fetchone()[0]

    pct = re.search(r"\b(?:phan tram|ti le)\b", s2)
    rest = re.sub(r"\btet (?:nam )?(?:20\d\d|nay|truoc|ngoai|roi)\b", " ", s2)
    if len(re.findall(TIME_RX, rest)):
        return None
    # tet nam nay so voi tet nam truoc
    if len(yrs) == 2 and re.search(r"\b(?:so|so voi|so vs)\b", s2):
        if not pct or not re.search(r"\b(?:doanh thu|tien ban)\b", s2):
            return None
        r1, r0 = rng(yrs[0]), rng(yrs[1])
        if not r1 or not r0:
            return None
        v1, v0 = rev(*r1), rev(*r0)
        if not v0 or not v1:
            return None
        return "percent", round(100.0 * (v1 - v0) / v0, 2), "y-tet-yoy-pct", "%s vs %s" % (yrs[0], yrs[1])
    if len(yrs) != 1:
        return None
    r = rng(yrs[0])
    if not r:
        return None
    m = re.search(r"\b(\d{1,3}) ngay (?:ngay |lien )?truoc tet\b", s2)
    if m or re.search(r"\btruoc tet\b", s2):
        if not re.search(r"\b(?:doanh thu|tien ban)\b", s2):
            return None
        n = int(m[1]) if m else (r[1] - r[0]).days + 1
        b0 = r[0] - dt.timedelta(days=1)
        a0 = r[0] - dt.timedelta(days=n)
        if a0 < sp[0]:
            return None
        v1, v0 = rev(*r), rev(a0, b0)
        if not v0 or not v1:
            return None
        if pct:
            return "percent", round(100.0 * (v1 - v0) / v0, 2), "y-tet-vs-before-pct", "n=%d" % n
        if re.search(r"\b(?:bao nhieu|may|bn)\b", s2):
            return "number", _num(v1 - v0), "y-tet-vs-before-diff", "n=%d" % n
        return None
    if re.search(r"\b(?:ban chay nhat|chay nhat|ban nhieu nhat|hot nhat)\b", s2) and \
            re.search(r"\b(?:hang|mat hang|san pham|sp|mon)\b", s2):
        allowed = set("tet hang mat san pham sp mon nao ban chay nhat nhieu hot la gi chi duoc cua".split())
        if _residual(rest, allowed):
            return None
        rows = db.execute("SELECT l.product, SUM(COALESCE(l.base_quantity,l.quantity)) q FROM order_lines l JOIN orders o "
                          "ON o.id=l.order_id WHERE " + _w(*r) + " GROUP BY l.product ORDER BY q DESC LIMIT 3").fetchall()
        rows = [x for x in rows if not re.search(r"\bphi (?:phuc|dich) vu\b", norm(x[0] or ""))]
        if len(rows) < 2 or rows[0][1] == rows[1][1]:
            return None
        name = rows[0][0]
        cn, _, _, al = catalog(str(src[0] / "data" / src[1]))
        if al:  # shop ghi ten viet tat (sheet "Ghi tat") -> doi ra ten day du, khong doi duoc thi abstain
            full = al.get(norm(name))
            if not full and norm(name) not in cn:
                return None
            name = full or name
        return "string", name, "y-tet-top-product", "%s..%s" % r
    if re.search(r"\b(?:doanh thu|tien ban|ban duoc bao nhieu tien)\b", s2) and re.search(r"\b(?:bao nhieu|may|bn)\b", s2):
        allowed = set("tet doanh thu tien ban duoc bao nhieu may bn co tong cong la".split())
        if _residual(rest, allowed):
            return None
        v = rev(*r)
        if not v:
            return None
        return "number", _num(v), "y-tet-revenue", "%s..%s" % r
    if re.search(r"\b(?:don|don hang)\b", s2) and re.search(r"\b(?:bao nhieu|may|bn)\b", s2):
        allowed = set("tet don hang bao nhieu may bn co tong cong la duoc".split())
        if _residual(rest, allowed):
            return None
        v = db.execute("SELECT COUNT(*) FROM orders o WHERE " + _w(*r)).fetchone()[0]
        if not v:
            return None
        return "number", v, "y-tet-orders", "%s..%s" % r
    return None


def f_service(s, asof, db):
    """viec 4: so dich vu co cot Tho (tiem sua xe) - xem pipeline/service.py"""
    src = _src(db)
    if not src or not re.search(r"\b(?:tho|phieu)\b", s):
        return None
    from service import build_service
    return build_service(s, asof, db, str(src[0] / "data" / src[1]), period, TIME_RX)


FAMILIES = [f_tet, f_group, f_min_rev, f_service]


def build_v8(question, as_of, db, canon=None, fix=None):
    """Tra (type, answer, kind, detail) hoac None."""
    if V8_OFF:
        return None
    asof = dt.date.fromisoformat(as_of[:10])
    s = norm(question)
    if canon:
        s = canon(question)
    s = dialect(s)
    if fix:
        s = fix(s)
    s = prep(s)
    for f in FAMILIES:
        try:
            r = f(s, asof, db)
        except Exception:
            r = None
        if r:
            if health_veto(db, r[2]):
                return None
            return r
    return None
