"""Shared helpers for the DataMate pipeline (CPU only, offline).

Flow per question:
  raw business files (.xlsx/.csv/.sqlite) --Store--> normalized SQLite (cache/)
  question + as_of_date --rule planner--> read-only SQL --SQLite--> value
  value --serializer--> {"id","type","answer"}   (or abstain when unsure)
"""
from __future__ import annotations
import json, re, sqlite3, sys, time, unicodedata, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "datamate"))
from solver import Store                      # noqa: E402
from datamate_rule_planner import build, norm  # noqa: E402
import os as _os
STRICT_OFF = _os.environ.get("DATAMATE_STRICT", "1") == "0"

PCT_KINDS = {"growth-pct", "cancel-rate", "group-share", "customer-group-share",
             "payment-share", "channel-share", "customer-repeat-rate"}
ZERO_OK = {"cancel-count", "cancel-rate", "orders-count", "orders-min-revenue",
           "days-min-revenue", "repeat-customer-count", "customer-repeat-rate",
           "products-min-orders"}

SCHEMA = """
CREATE TABLE orders(id TEXT PRIMARY KEY, order_date TEXT NOT NULL, status TEXT NOT NULL,
    customer TEXT, channel TEXT, payment TEXT, total REAL, revenue REAL);
CREATE TABLE order_lines(order_id TEXT, product TEXT, sku TEXT, quantity REAL,
    base_quantity REAL, amount REAL, unit_price REAL, unit TEXT);
CREATE TABLE products(sku TEXT PRIMARY KEY, name TEXT, product_group TEXT, base_unit TEXT);
CREATE TABLE customers(customer_code TEXT PRIMARY KEY, name TEXT, customer_group TEXT);
CREATE TABLE payments(order_id TEXT, payment_date TEXT, amount REAL);
CREATE INDEX idx_ord_date ON orders(order_date);
CREATE INDEX idx_ord_status ON orders(status);
CREATE INDEX idx_l_ord ON order_lines(order_id);
CREATE INDEX idx_l_prod ON order_lines(product);
"""


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(s) for s in f if s.strip()]


def write_jsonl(path, rows):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False, allow_nan=False, separators=(",", ":")) + "\n")
    tmp.replace(path)


def db_for(split_dir: pathlib.Path, biz: str, cache_dir: pathlib.Path):
    """Normalize one business into a cached SQLite file and open it read-only."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    path = cache_dir / f"{biz}.sqlite"
    if not path.exists() or path.stat().st_size < 1024:
        t = time.monotonic()
        tmp = path.with_suffix(".new")
        if tmp.exists():
            tmp.unlink()
        db = sqlite3.connect(tmp)
        db.executescript(SCHEMA)
        try:
            store = Store(split_dir / "data" / biz)
            db.executemany("INSERT OR IGNORE INTO orders VALUES(?,?,?,?,?,?,?,?)", [
                (o["id"], o["date"].isoformat(), o["status"], o["customer"], o["channel"],
                 o["payment"], o["total"], o["rev"]) for o in store.orders.values()])
            db.executemany("INSERT INTO order_lines VALUES(?,?,?,?,?,?,?,?)", [
                (x["oid"], x["name"], x["sku"], x["qty"], x["base"], x["amount"], x["price"], x["unit"])
                for x in store.lines])
            db.executemany("INSERT OR IGNORE INTO products VALUES(?,?,?,?)", [
                (sku, x["name"], x.get("group", ""), x.get("base_unit", "")) for sku, x in store.products.items()])
            db.executemany("INSERT OR IGNORE INTO customers VALUES(?,?,?)", [
                (cid, x["name"], x.get("group", "")) for cid, x in store.customers.items()])
            db.executemany("INSERT INTO payments VALUES(?,?,?)", [
                (x["oid"], x["date"].isoformat(), x["amount"]) for x in store.payments])
            msg = f"orders={len(store.orders)} lines={len(store.lines)}"
        except Exception as ex:  # unknown schema -> empty DB -> every question abstains
            msg = f"NORMALIZE_FAILED {type(ex).__name__}: {str(ex)[:120]}"
        db.commit()
        db.close()
        tmp.replace(path)
        print(f"DB {biz} {msg} {time.monotonic() - t:.1f}s", flush=True)
    db = sqlite3.connect("file:" + str(path) + "?mode=ro", uri=True)
    db.execute("PRAGMA query_only=ON")
    return db


def _run_sql(db, sql, limit=100, seconds=3):
    st = time.monotonic()
    db.set_progress_handler(lambda: 1 if time.monotonic() - st > seconds else 0, 10000)
    try:
        cur = db.execute(sql)
        rows = cur.fetchmany(limit)
        cols = [d[0] for d in cur.description]
        return rows, cols, None
    except Exception as ex:
        return None, None, str(ex)[:120]
    finally:
        db.set_progress_handler(None, 0)


def _num(v):
    v = float(v)
    r = round(v, 2)
    return int(r) if float(r).is_integer() else r


# ---------------- intent guard: luật khớp nhầm ý định -> abstain ----------------
# Các nghiệp vụ mà schema chuẩn hoá (orders/order_lines/payments) KHÔNG mô tả được.
DENY_ALL = ("nhap hang", "gia nhap", "tien nhap", "phieu nhap", "nha cung cap", "ncc", "nhan vien", "thu ngan",
            "ke don", "gia von", "loi nhuan", "lai gop", "lai rong", "ton kho", "con ton", "het han", "han dung",
            "giao hang", "giao duoc", "tai xe", "bao hanh", "tra gop", "lo hang", "so lo", "ca sang", "ca chieu",
            "ca toi", "khung gio", "gio cao diem", "voucher", "phi ship", "khach trung thanh", "khach sop",
            "trong kho", "kho con", "con lai trong")
DENY_SIMPLE = ("tung ngay", "tung thang", "moi ngay", "moi thang", "3 thang lien", "nhieu thang",
               "toan bo cac thang", "theo thu tu", "so voi ca", "so don ca", "thoi diem", "mua chiu",
               "thu no", "no them", "tu ngay", "thang truoc va", "cao hon")
SIMPLE_KINDS = {"revenue", "orders-count", "cancel-count", "cancel-rate", "average-order", "best-revenue-day",
                "size-volume", "days-min-revenue", "orders-min-revenue", "repeat-customer-count",
                "customer-repeat-rate", "products-min-orders", "growth-pct", "group-share", "group-revenue",
                "customer-group-share", "customer-group-revenue", "payment-share", "payment-revenue",
                "channel-share", "sales-channel-revenue", "product-quantity", "product-revenue"}


def intent_guard(question, kind):
    s = norm(question)
    if any(x in s for x in DENY_ALL):
        return "deny-unsupported-domain"
    if re.search(r"(cuoi ngay|den het ngay|tinh den).*\bcon\b", s):  # hoi so ton/con lai -> khong co trong schema
        return "deny-stock"
    if kind not in SIMPLE_KINDS:
        return None
    if any(x in s for x in DENY_SIMPLE):
        return "deny-complex"
    if kind == "revenue":
        if not any(x in s for x in ("doanh thu", "dthu", "tien ban", "ban duoc bao nhieu tien", "ban dc bao nhieu tien",
                                    "ban duoc nhieu tien", "ban dc nhieu tien", "ban duoc bnhiu tien", "ban dc bnhiu tien",
                                    "ban duoc bao nhiu tien", "ban dc bao nhiu tien", "ban duoc nhieu tien", "thu ve")):
            return "unclear-revenue"
        if any(x in s for x in ("may don", "bao nhieu don", "so don", "bn don", "bnhiu don", "trung binh", "binh quan",
                                "khach", "nhom", "loai hang", "tang", "giam", "so voi", "so sanh", "chenh", "ngay nao",
                                "cao nhat", "top", "chiem", "tro len", "tro xuong", "duoi", "it nhat",
                                "thang nao", "lon nhat", "nho nhat", "thap nhat", "hon hay kem", "cao hay thap", "%",
                                "phan tram")):
            return "qualified-revenue"
    if kind == "orders-count" and any(x in s for x in ("khach", "tro len", "it nhat", "doanh thu", "dthu", "huy", "tra hang")):
        return "order-count-with-condition"
    if kind in ("cancel-count", "cancel-rate") and "huy" not in s:
        return "unclear-cancel"
    if kind == "average-order" and not any(x in s for x in ("trung binh", "binh quan", "tb ")):
        return "unclear-average"
    if kind == "growth-pct" and not any(x in s for x in ("doanh thu", "dthu")):
        return "growth-not-revenue"
    if kind == "growth-pct" and ("tu dau thang" in s or "tu mung 1" in s or ("thang nay" in s and "cung ky" in s)):
        return "partial-month-comparison"
    if kind in ("product-quantity", "product-revenue") and any(x in s for x in ("gia", "binh quan", "trung binh", "khach", "don")):
        return "product-metric-qualified"
    return None


def predict_one(q, db):
    """Lớp ngoài: chạy luật gốc rồi qua strict guard v3 (xem pipeline/strict_guard.py)."""
    pred, kind, info = _predict_raw(q, db)
    if pred.get("type") == "abstain" or STRICT_OFF:
        return pred, kind, info
    try:
        why = strict_check(q, kind, pred, db)
    except Exception as ex:  # guard lỗi -> an toàn: abstain
        why = "strict-error:" + type(ex).__name__
    if why:
        return {"id": q["id"], "type": "abstain"}, kind, "strict:" + why
    return pred, kind, info


def _predict_raw(q, db):
    """Return (prediction_dict, kind, detail). Never raises."""
    ab = {"id": q["id"], "type": "abstain"}
    try:
        if db.execute("SELECT 1 FROM orders LIMIT 1").fetchone() is None:
            return ab, "empty-business-data", ""
        sql, kind = build(q["question"], q["as_of_date"], db)
    except Exception as ex:
        return ab, "planner-error", str(ex)[:120]
    if not sql:
        return ab, kind or "no-rule", ""
    why = intent_guard(q["question"], kind)
    if why:
        return ab, kind, why
    if kind in ("debt-repayment", "top-customer-debt-snapshot", "total-debt-snapshot") and \
            db.execute("SELECT 1 FROM payments LIMIT 1").fetchone() is None:
        return ab, kind, "missing-payment-history"
    if not re.match(r"^\s*(SELECT|WITH)\b", sql, re.I) or ";" in sql.strip().rstrip(";"):
        return ab, kind, "rejected-sql"
    rows, cols, err = _run_sql(db, sql)
    if err:
        return ab, kind, "sql-error:" + err
    if not rows:
        return ab, kind, "zero-rows"
    if len(cols) > 1:
        return {"id": q["id"], "type": "table",
                "answer": {"columns": cols, "rows": [list(r) for r in rows]}}, kind, sql
    if len(rows) > 1:
        return {"id": q["id"], "type": "list", "answer": [r[0] for r in rows]}, kind, sql
    val = rows[0][0]
    if val is None:
        return ab, kind, "null-result"
    qt = norm(q["question"])
    if isinstance(val, (int, float)):
        pct = kind in PCT_KINDS or any(x in qt for x in ("phan tram", "ti le", "ty le", "ti trong")) or "%" in q["question"]
        if float(val) == 0 and kind not in ZERO_OK:
            return ab, kind, "uncorroborated-zero"
        return {"id": q["id"], "type": "percent" if pct else "number", "answer": _num(val)}, kind, sql
    if isinstance(val, str):
        if re.fullmatch(r"20\d\d-\d\d-\d\d", val) and "ngay" in qt:
            return {"id": q["id"], "type": "date", "answer": val}, kind, sql
        return {"id": q["id"], "type": "string", "answer": val}, kind, sql
    return ab, kind, "unsupported-value"


# ---------------- local scorer (approximation of the official rules) ----------------
def _nstr(s):
    s = unicodedata.normalize("NFC", str(s)).lower()
    s = re.sub(r"[^\w\s]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _eq_val(p, r):
    if isinstance(r, bool) or isinstance(p, bool):
        return p is r or p == r
    if isinstance(r, (int, float)) and not isinstance(r, bool):
        try:
            return abs(round(float(p), 2) - round(float(r), 2)) < 1e-6
        except (TypeError, ValueError):
            return False
    return _nstr(p) == _nstr(r)


def score(pred, gold):
    """'correct' | 'wrong' | 'abstain'  (PA = (correct - wrong) / N)."""
    t = pred.get("type")
    if t == "abstain":
        return "abstain"
    if t != gold.get("type"):
        return "wrong"
    if t == "unanswerable":
        return "correct"
    p, r = pred.get("answer"), gold.get("answer")
    alias = gold.get("alias") or []
    if t in ("number", "percent", "date", "boolean"):
        return "correct" if _eq_val(p, r) else "wrong"
    if t == "string":
        flat = [a for a in alias if not isinstance(a, list)] + [x for a in alias if isinstance(a, list) for x in a]
        return "correct" if _eq_val(p, r) or any(_eq_val(p, a) for a in flat) else "wrong"
    if t == "list":
        if not (isinstance(p, list) and isinstance(r, list) and len(p) == len(r)):
            return "wrong"
        for i, (a, b) in enumerate(zip(p, r)):
            alts = alias[i] if i < len(alias) and isinstance(alias[i], list) else []
            if not (_eq_val(a, b) or any(_eq_val(a, x) for x in alts)):
                return "wrong"
        return "correct"
    if t == "table":
        try:
            pr = sorted(tuple(_nstr(c) if not isinstance(c, (int, float)) else round(float(c), 2) for c in row) for row in p["rows"])
            rr = sorted(tuple(_nstr(c) if not isinstance(c, (int, float)) else round(float(c), 2) for c in row) for row in r["rows"])
            return "correct" if pr == rr else "wrong"
        except Exception:
            return "wrong"
    return "wrong"
 
from strict_guard import strict_check  # noqa: E402,F401 
