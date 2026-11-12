"""v7 (01/11/2026): viec 5 - mo them nhom cau "unhandled" (chua co luat nao khop).
Chi chay lam FALLBACK khi v6 abstain (common.predict_one). Tat ca module: set DATAMATE_EXTRA=0.

Nguyen tac an toan (giu precision):
  * cau phai khop "ngu phap chat": sau khi bo cum thoi gian + tu dem, KHONG duoc con tu la nao
    (ten hang, nhom, khach, so...) -> con thi abstain.
  * khoang thoi gian phai nam tron trong khoang ngay co du lieu.
  * khong dung id, khong dung dap an; dinh nghia lay theo train (tools/s12_eval_extra.py).

Cac kind:
  x-unit-qty      : "<ky> ban ra tong cong may ly (size m) cong tat ca cac mon" -> SUM(quantity) don valid, theo don vi
  x-revenue       : "<ky> cua hang ban duoc tong cong bao nhieu tien"            -> SUM(revenue) don valid
  x-top-spender   : "khach nao chi nhieu tien nhat <ky>"                         -> ten khach (SUM revenue)
  x-top-spenders  : "N khach co tong tien mua cao nhat <ky>"                     -> list ten
  x-cust-min-orders: "<ky> co bao nhieu khach mua tu N don tro len"              -> so khach
  x-prod-min-orders: "<ky> co may mat hang duoc mua o N don khac nhau tro len"   -> so mat hang
  x-top-product   : "<ky> hang nao chay nhat" / "N mat hang chay nhat"            -> ten / list (SUM quantity)
"""
from __future__ import annotations
import datetime as dt, os, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "datamate"))
from datamate_rule_planner import parse_period, norm  # noqa: E402

_VP = ROOT / "config" / "vocab.txt"
VOCAB = set(_VP.read_text(encoding="utf-8").split()) if _VP.exists() else set()
TOKMAP = {"bill": "don", "bills": "don", "ddown": "don", "down": "don", "order": "don", "orders": "don",
          "revenue": "doanh thu", "total": "tong cong", "sp": "san pham", "nhiu": "nhieu", "bnhiu": "bao nhieu",
          "bn": "bao nhieu", "dc": "duoc", "hqua": "hom qua", "hnay": "hom nay", "trc": "truoc", "its": "it", "doanhthu": "doanh thu", "duocj": "duoc"}
ALT = os.environ.get("DATAMATE_EXTRA_ALT", "")  # chi dung khi do tren train (s12)


def fix_typos(s: str) -> str:
    """Sua loi go telex con sot: tieenf->tien, dduwowcj->duoc, cuwar->cua, thangs->thang, maays->may."""
    out = []
    for t in s.split():
        if t in TOKMAP:
            out.append(TOKMAP[t]); continue
        if t in VOCAB or t.isdigit():
            out.append(t); continue
        u = re.sub(r"dd|uw|ow|aw|aa|ee|oo", lambda m: m.group(0)[0], t)
        if u not in VOCAB and len(u) >= 3 and u[-1] in "fsrxj" and u[:-1] in VOCAB:
            u = u[:-1]
        out.append(TOKMAP.get(u, u))
    return re.sub(r"\s+", " ", " ".join(out)).strip()


PERIOD_RX = [r"\bthang \d{1,2} (?:nam )?20\d\d\b", r"\bquy [1-4] (?:nam )?20\d\d\b",
             r"\b(?:thang|tuan) (?:nay|truoc|roi)\b", r"\bhom (?:nay|qua)\b", r"\b\d{1,3} ngay gan nhat\b",
             r"\btu dau nam\b"]
FILL = set(("cho hoi xem giup gium jum check coi toi biet minh mk e oi ad chi anh la do the vay nhi nha nhe ha a z "
            "ta roi cua hang quan tiem shop trong ne nhe dem").split())


def _residual(s, allowed, extra_rx=()):
    for rx in list(PERIOD_RX) + list(extra_rx):
        s = re.sub(rx, " ", s)
    return [t for t in s.split() if t not in FILL and t not in allowed]


def _span(db):
    r = db.execute("SELECT MIN(order_date), MAX(order_date) FROM orders").fetchone()
    if not r or not r[0]:
        return None
    return dt.date.fromisoformat(r[0][:10]), dt.date.fromisoformat(r[1][:10])


def _period(s, asof, db):
    a, b, k = parse_period(s, asof)
    if a is None or k in ("unknown",):
        return None
    if len(re.findall(r"\bthang \d{1,2}\b|\bquy [1-4]\b|\btuan\b|\bhom (?:nay|qua)\b|\bngay gan nhat\b|\btu dau nam\b", s)) != 1:
        return None  # nhieu moc thoi gian -> khong doan
    b = min(b, asof)
    sp = _span(db)
    if not sp or a < sp[0] or a > sp[1] or b < a:
        return None
    return a, b


def _w(a, b):
    return ("o.status='valid' AND o.order_date >= '%s' AND o.order_date < '%s'"
            % (a.isoformat(), (b + dt.timedelta(days=1)).isoformat()))


CUST_OK = ("o.customer IS NOT NULL AND TRIM(o.customer)!='' AND LOWER(COALESCE(c.name,o.customer)) NOT LIKE '%khách lẻ%' "
           "AND LOWER(COALESCE(c.name,o.customer)) NOT LIKE '%khach le%'")
UNITS = "ly|goi|lon|chai|dia|cai|chiec|hop|bich|noi|cay|binh|m3|kg|vien|tuyp|phan|thung|bao|cuon|tui|lo|vi|suat|to|xe"


def _num(v):
    v = round(float(v), 2)
    return int(v) if v.is_integer() else v


# ------------------------------------------------------------------ families
def f_unit_qty(s, asof, db):
    m = re.search(r"\b(?:may|bao nhieu) (" + UNITS + r")\b", s)
    if not m or not re.search(r"\bban\b", s) or "tien" in s.split():
        return None
    u = m[1]
    size = re.search(r"\bsize (s|m|l|xl)\b", s)
    allowed = set(("ban ra duoc may bao nhieu cong moi tat ca cac mon mat hang san pham tinh theo het gop lai so tong "
                   "size " + u).split())
    if size:
        allowed.add(size[1])
    if _residual(s, allowed):
        return None
    p = _period(s, asof, db)
    if not p:
        return None
    units = [x[0] for x in db.execute("SELECT DISTINCT unit FROM order_lines") if x[0] and norm(x[0]) == u]
    if not units:
        return None
    cond = "l.unit IN (%s)" % ",".join("'" + x.replace("'", "''") + "'" for x in units)
    # mat hang ban theo don vi nay ma cung co dong ban theo don vi KHAC (thung/loc/bao...) -> gold quy doi, ta khong -> abstain
    mixed = db.execute("SELECT COUNT(*) FROM (SELECT l.product FROM order_lines l JOIN orders o ON o.id=l.order_id WHERE %s "
                       "GROUP BY l.product HAVING SUM(CASE WHEN %s THEN 1 ELSE 0 END)>0 AND SUM(CASE WHEN %s THEN 0 ELSE 1 END)>0)"
                       % (_w(*p), cond, cond)).fetchone()[0]
    if mixed:
        return None
    # dong co base_quantity khac quantity (don vi da quy doi) -> khong chac
    if db.execute("SELECT COUNT(*) FROM order_lines l JOIN orders o ON o.id=l.order_id WHERE %s AND %s "
                  "AND ABS(COALESCE(l.base_quantity,l.quantity)-l.quantity)>1e-9" % (_w(*p), cond)).fetchone()[0]:
        return None
    rows = db.execute("SELECT l.product, SUM(l.%s) FROM order_lines l JOIN orders o ON o.id=l.order_id WHERE %s AND %s "
                      "GROUP BY l.product" % ("base_quantity" if ALT == "base" else "quantity", _w(*p), cond)).fetchall()
    if size:
        rx = re.compile(r"(?:\(\s*%s\s*\)|\bsize\s*%s\b)" % (size[1], size[1]), re.I)
        if not any(rx.search(r[0] or "") for r in rows):
            return None
        rows = [r for r in rows if rx.search(r[0] or "")]
    tot = sum(r[1] or 0 for r in rows)
    if not tot:
        return None
    return "number", _num(tot), "x-unit-qty", u + (" size " + size[1] if size else "")


def f_revenue(s, asof, db):
    if "tien" not in s.split() and "doanh thu" not in s:
        return None
    if not re.search(r"\bban\b|\bdoanh thu\b|\bthu duoc\b", s):
        return None
    allowed = set("ban duoc ra tong cong bao nhieu may tien doanh thu ve het tat ca".split())
    if _residual(s, allowed):
        return None
    p = _period(s, asof, db)
    if not p:
        return None
    v, n = db.execute("SELECT COALESCE(SUM(o.revenue),0), COUNT(*) FROM orders o WHERE " + _w(*p)).fetchone()
    if not n or not v:
        return None
    return "number", _num(v), "x-revenue", "%s..%s" % p


def _spend(db, p, lim):
    return db.execute("SELECT COALESCE(c.name,o.customer), SUM(o.revenue) FROM orders o LEFT JOIN customers c "
                      "ON c.customer_code=o.customer WHERE " + _w(*p) + " AND " + CUST_OK +
                      " GROUP BY o.customer ORDER BY 2 DESC, 1 ASC LIMIT %d" % lim).fetchall()


def f_top_spender(s, asof, db):
    m = re.search(r"\b(\d{1,2}) khach (?:hang )?(?:co )?tong tien mua (?:hang )?cao nhat\b", s) or \
        re.search(r"\btop (\d{1,2}) khach (?:hang )?(?:mua |chi )?(?:nhieu tien nhat|chi tieu nhieu nhat)\b", s)
    if m:
        n = int(m[1])
        if not 2 <= n <= 10:
            return None
        if _residual(s, set("khach hang co tong tien mua cao nhat top la ai nhung nguoi nao".split()), [r"\b%d\b" % n]):
            return None
        p = _period(s, asof, db)
        if not p:
            return None
        rows = _spend(db, p, n + 1)
        if len(rows) < n or (len(rows) > n and rows[n][1] == rows[n - 1][1]):
            return None
        return "list", [r[0] for r in rows[:n]], "x-top-spenders", "%s..%s" % p
    if not re.search(r"\b(?:khach nao|ai|khach hang nao|nguoi nao|la ai)\b", s):
        return None
    if not re.search(r"\b(?:nhieu tien nhat|chi tieu nhieu nhat|tong tien mua (?:hang )?cao nhat|mua nhieu tien nhat)\b", s):
        return None
    if _residual(s, set("khach hang nao ai nguoi chi tieu nhieu tien nhat cho mua tong cao la".split())):
        return None
    p = _period(s, asof, db)
    if not p:
        return None
    rows = _spend(db, p, 2)
    if not rows or (len(rows) > 1 and rows[0][1] == rows[1][1]):
        return None
    return "string", rows[0][0], "x-top-spender", "%s..%s" % p


def f_cust_min_orders(s, asof, db):
    m = re.search(r"\bkhach (?:hang )?(?:da )?mua (tu |it nhat |toi thieu )?(\d{1,3}) (?:don|lan)(?: hang)?( khac nhau)?( tro len)?\b", s)
    if not m or "khach" not in s:
        return None
    if not re.search(r"\b(?:bao nhieu|may|so|nhieu|dem)\b", s[:m.start()] + " "):
        return None
    if _residual(s, set("co bao nhieu may so nhieu khach hang da mua tu it nhat toi thieu don lan tro len khac nhau dem".split()),
                 [r"\b%s\b" % m[2]]):
        return None
    n = int(m[2])
    ge = ALT != "eq"  # train: "da mua N don" cung la >= N (5 dung / 0 sai), "=N" thi 2/5
    p = _period(s, asof, db)
    if not p or n < 1:
        return None
    v = db.execute("SELECT COUNT(*) FROM (SELECT o.customer FROM orders o LEFT JOIN customers c ON c.customer_code=o.customer "
                   "WHERE " + _w(*p) + " AND " + CUST_OK + " GROUP BY o.customer HAVING COUNT(DISTINCT o.id)%s%d)"
                   % (">=" if ge else "=", n)).fetchone()[0]
    if not v:  # train: 0 khach -> gold unanswerable (2/2) -> abstain cho an toan
        return None
    return "number", v, "x-cust-min-orders", ("ge" if ge else "eq") + str(n)


def f_prod_min_orders(s, asof, db):
    m = re.search(r"\b(?:may|bao nhieu|so) (?:mat hang|san pham|mon)\b", s)
    k = re.search(r"\b(?:duoc mua o|xuat hien (?:o|trong)|co mat (?:o|trong)|nam trong|o|trong) (?:it nhat |tu )?(\d{1,4}) (?:don|hoa don)(?: hang)?(?: khac nhau)?(?: tro len)?\b", s)
    if not m or not k:
        return None
    if _residual(s, set(("co bao nhieu may so mat hang san pham mon duoc mua o xuat hien trong co mat nam it nhat tu "
                         "don hoa khac nhau tro len la dem").split()), [r"\b%s\b" % k[1]]):
        return None
    p = _period(s, asof, db)
    if not p:
        return None
    v = db.execute("SELECT COUNT(*) FROM (SELECT l.product FROM order_lines l JOIN orders o ON o.id=l.order_id WHERE "
                   + _w(*p) + " GROUP BY l.product HAVING COUNT(DISTINCT o.id)>=%d)" % int(k[1])).fetchone()[0]
    return "number", v, "x-prod-min-orders", k[1]


def f_top_product(s, asof, db):
    metric = {"rev": "SUM(l.amount)", "ord": "COUNT(DISTINCT o.id)"}.get(ALT, "SUM(l.quantity)")
    hot = r"(?:ban chay nhat|chay nhat|hot nhat|ban duoc nhieu nhat|ban nhieu nhat|best seller)"
    m = re.search(r"\b(?:top )?(\d{1,2}) (?:mat hang|san pham|mon|best seller)\b", s)
    allowed = set("top mat hang san pham mon nao ban chay nhat hot duoc nhieu best seller la gi nhung cua".split())
    if m and (re.search(hot, s) or "best seller" in s):
        n = int(m[1])
        if not 2 <= n <= 10 or _residual(s, allowed, [r"\b%d\b" % n]):
            return None
        p = _period(s, asof, db)
        if not p:
            return None
        rows = db.execute("SELECT l.product, %s FROM order_lines l JOIN orders o ON o.id=l.order_id WHERE %s "
                          "GROUP BY l.product ORDER BY 2 DESC, 1 LIMIT %d" % (metric, _w(*p), n + 1)).fetchall()
        if len(rows) < n or (len(rows) > n and rows[n][1] == rows[n - 1][1]):
            return None
        return "list", [r[0] for r in rows[:n]], "x-top-products", ALT or "qty"
    if not re.search(r"\b(?:hang|mat hang|san pham|mon)( nao)? " + hot + r"\b", s):
        return None
    if _residual(s, allowed):
        return None
    p = _period(s, asof, db)
    if not p:
        return None
    rows = db.execute("SELECT l.product, %s FROM order_lines l JOIN orders o ON o.id=l.order_id WHERE %s "
                      "GROUP BY l.product ORDER BY 2 DESC, 1 LIMIT 2" % (metric, _w(*p))).fetchall()
    if not rows or (len(rows) > 1 and rows[0][1] == rows[1][1]):
        return None
    return "string", rows[0][0], "x-top-product", ALT or "qty"


# f_prod_min_orders (train 6/5) va f_top_product (train toi da 2/3) TAT: chua tim ra dinh nghia khop gold
FAMILIES = [f_top_spender, f_cust_min_orders, f_unit_qty, f_revenue]
if ALT == "all":
    FAMILIES += [f_prod_min_orders, f_top_product]


# chay lai luat cu tren cau da sua loi go: chi nhan cac kind da kiem tren train (s12: 26 dung / 0 sai)
TYPO_RERUN_KINDS = {"orders-count", "average-order", "cancel-rate", "cancel-count", "growth-pct", "revenue",
                    "best-revenue-day", "channel-share", "group-share", "price-change-qty-pct"}


def build_extra(s: str, as_of: str, db):
    """s = cau da canon + fix_typos. Tra (type, answer, kind, detail) hoac None."""
    asof = dt.date.fromisoformat(as_of[:10])
    for f in FAMILIES:
        try:
            r = f(s, asof, db)
        except Exception:
            r = None
        if r:
            return r
    return None
