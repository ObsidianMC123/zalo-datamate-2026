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
PC_OFF = _os.environ.get("DATAMATE_PC", "1") == "0"
from price_change import build_price_change  # noqa: E402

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


PNAME_CANON = _os.environ.get("DATAMATE_PNAME", "1") != "0"


def _canon_pnames(db):
    """v14 (12/11/2026): gop ten mat hang chi khac hoa/thuong/dau/khoang trang/ky tu ('SINH TO XOAI (L)' =
    'Sinh to xoai (L)', 'Mi Hao Hao tom chua cay' = 'Mi Hao Hao Tom Chua Cay'). Train: 5/5 cau product-revenue sai
    khop gold dung khi gop (tools\\s105_prodrev_key.py). Ten giu lai: ten co trong danh muc products, neu khong thi
    ten xuat hien nhieu dong nhat. Tat: set DATAMATE_PNAME=0 (can cache moi)."""
    import collections as _c
    rows = db.execute("SELECT product, COUNT(*) FROM order_lines WHERE product IS NOT NULL AND product<>'' "
                      "GROUP BY product").fetchall()
    cat = {r[0] for r in db.execute("SELECT name FROM products WHERE name IS NOT NULL")}
    groups = _c.defaultdict(list)
    for p, n in rows:
        groups[re.sub(r"[^a-z0-9]", "", norm(str(p)))].append((p, n))
    merged = 0
    for k, v in groups.items():
        if len(v) < 2 or len(k) < 3:
            continue
        inc = [p for p, n in v if p in cat]
        keep = inc[0] if len(inc) == 1 else max(v, key=lambda x: (x[1], str(x[0])))[0]
        for p, n in v:
            if p != keep:
                db.execute("UPDATE order_lines SET product=? WHERE product=?", (keep, p))
                merged += 1
    return merged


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
            if PNAME_CANON:
                msg += f" pname_merged={_canon_pnames(db)}"
        except Exception as ex:  # unknown schema -> empty DB -> every question abstains
            msg = f"NORMALIZE_FAILED {type(ex).__name__}: {str(ex)[:120]}"
        db.commit()
        db.close()
        tmp.replace(path)
        print(f"DB {biz} {msg} {time.monotonic() - t:.1f}s", flush=True)
    db = sqlite3.connect("file:" + str(path) + "?mode=ro", uri=True)
    db.execute("PRAGMA query_only=ON")
    try:  # v8: nho thu muc goc cua biz de extra2 doc them danh muc / calendar.csv
        _register_src(path, split_dir, biz)
    except Exception:
        pass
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
_DENYWB = _os.environ.get("DATAMATE_DENYWB", "1") != "0"
_DENY_RE = re.compile(r"\b(?:" + "|".join(re.escape(x) for x in DENY_ALL) + r")\b")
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
    # v16 (13/11/2026): khop NGUYEN TU ("so lon" chua "so lo", ...). Tat: DATAMATE_DENYWB=0
    if (_DENY_RE.search(s) if _DENYWB else any(x in s for x in DENY_ALL)):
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


CANON_OFF = _os.environ.get("DATAMATE_CANON", "1") == "0"


EXTRA_OFF = _os.environ.get("DATAMATE_EXTRA", "1") == "0"
_GATED_V6 = {"repeat-customer-count", "customer-repeat-rate", "most-frequent-customer", "products-min-orders",
             "m6-growth", "payment-share", "sales-channel-revenue", "base-unit-quantity"}
_EXTRA_GUARD = re.compile(r"\b(?:khach|nhom|ca sang|ca chieu|nhan vien|nv\s?\d+|kenh|san|zalo|tro len|tro xuong|it nhat|duoi|tren"
                          r"|thuoc|hoat chat|nhap|tho|may cu|tra gop|bao hanh)\b")


def predict_one(q, db):
    """v11 (02/11/2026): sau v10, cau con abstain HOAC kind bi config/gate.json chan -> thu pipeline/v11.py
    (gp11 lai gop, repair so sua xe, phone cua hang dien thoai). Tat: set DATAMATE_V11=0."""
    # v22 (15/11/2026): cau khong tra loi duoc tu du lieu (gioi tinh/dia chi khach, thang ngoai du lieu)
    # -> "unanswerable" (pipeline/v22.py, train 14/14). Tat: DATAMATE_V22=0
    try:
        why22 = check_unanswerable(q["question"], db, norm)
    except Exception:
        why22 = None
    if why22:
        return {"id": q["id"], "type": "unanswerable", "reason": "du lieu khong ghi (" + why22 + ")"}, \
            "u22-unanswerable", "u22|" + why22
    pred, kind, info = _predict_v10(q, db)
    if V11_OFF:
        return pred, kind, info
    if pred.get("type") != "abstain" and _GATE_BASE.get(kind, {}).get("allowed"):
        return pred, kind, info
    try:
        r11 = build_v11(q["question"], q["as_of_date"], db, canon, fix_typos)
    except Exception:
        r11 = None
    if r11:
        t, ans, k, det = r11
        return {"id": q["id"], "type": t, "answer": ans}, k, "u|" + str(det)
    # v14 (12/11/2026): doanh thu nhieu thang viet la (pipeline/v14.py). Tat: DATAMATE_V14=0
    try:
        r14 = build_v14(q["question"], q["as_of_date"], db, canon)
    except Exception:
        r14 = None
    if r14:
        t, ans, k, det = r14
        return {"id": q["id"], "type": t, "answer": ans}, k, "k14|" + str(det)
    # v15 (13/11/2026): so don nhom hang / so don tien hang tu N / TB moi don khach nhom (pipeline/v15.py). Tat: DATAMATE_V15=0
    try:
        r15 = build_v15(q["question"], q["as_of_date"], db, canon)
    except Exception:
        r15 = None
    if r15:
        t, ans, k, det = r15
        return {"id": q["id"], "type": t, "answer": ans}, k, "k15|" + str(det)
    # v16 (13/11/2026): viet lai cau le ve cau mau train roi chay lai (pipeline/v16.py). Tat: DATAMATE_V16=0
    try:
        for nq, kinds, tag in v16_rewrites(q["question"]):
            p2, k2, i2 = _predict_v10(dict(q, question=nq), db)
            if k2 in kinds and p2.get("type") not in ("abstain", "unanswerable") \
                    and p2.get("answer") not in (0, 0.0, None, "", []):
                return p2, k2, f"v16{tag}|{nq}|{i2}"
    except Exception:
        pass
    # v18 (13/11/2026): mat hang e trong ky (pipeline/v18.py). Tat: DATAMATE_V18=0
    try:
        r18 = build_v18(q["question"], q["as_of_date"], db)
    except Exception:
        r18 = None
    if r18:
        t, ans, k, det = r18
        return {"id": q["id"], "type": t, "answer": ans}, k, "k18|" + str(det)
    # v19 (13/11/2026): lo / han dung tren pos.sqlite (pipeline/v19.py). Tat: DATAMATE_V19=0
    try:
        r19 = build_v19(q["question"], q["as_of_date"], db)
    except Exception:
        r19 = None
    if r19:
        t, ans, k, det = r19
        return {"id": q["id"], "type": t, "answer": ans}, k, "k19|" + str(det)
    # v20 (13/11/2026): mat hang dung dau trong nhom hang (pipeline/v20.py). Tat: DATAMATE_V20=0
    try:
        r20 = build_v20(q["question"], q["as_of_date"], db, canon)
    except Exception:
        r20 = None
    if r20:
        t, ans, k, det = r20
        return {"id": q["id"], "type": t, "answer": ans}, k, "k20|" + str(det)
    try:
        r28 = build_v28(q["question"], q["as_of_date"], db)
    except Exception:
        r28 = None
    if r28:
        t, ans, k, det = r28
        return {"id": q["id"], "type": t, "answer": ans}, k, "k28|" + str(det)
    return pred, kind, info


def _predict_v10(q, db):
    """v8 (02/11/2026): v7 abstain -> pipeline/extra2.py (nhom hang theo danh muc, don/ngay >= X tien, dip Tet,
    tieng dia phuong). Viec 6: cau tra loi dung order_lines/khach ma du lieu biz thieu/lech -> abstain.
    Tat v8: set DATAMATE_V8=0 ; chi tat kiem suc khoe: set DATAMATE_HEALTH=0."""
    pred, kind, info = _predict_v7(q, db)
    if V8_OFF:
        return pred, kind, info
    if pred.get("type") != "abstain" and kind not in _GATED_V6:
        if not HEALTH_OFF:
            why = health_veto(db, kind)
            if why:
                return {"id": q["id"], "type": "abstain"}, kind, "health:" + why
        return pred, kind, info
    try:
        r = build_v8(q["question"], q["as_of_date"], db, canon=canon, fix=fix_typos)
    except Exception:
        r = None
    if r:
        t, ans, k, det = r
        return {"id": q["id"], "type": t, "answer": ans}, k, "y|" + str(det)
    try:
        d = dialect(q["question"])
        # train 02/11: cau so sanh ("thay doi bao nhieu", "hon hay kem cung ky") gold la %, luat ra so tien -> bo
        _cmp = r"\b(?:so voi|so vs|hon hay kem|thay doi|cung ky|chenh|tang hay giam|cao hay thap)\b"
        if d != norm(q["question"]) and not re.search(_cmp, d) and not re.search(_cmp, canon(q["question"])):
            p2, k2, i2 = _predict_v7(dict(q, question=d), db)
            if p2.get("type") != "abstain" and k2 not in _GATED_V6 and p2.get("answer") not in (0, 0.0) \
                    and not health_veto(db, k2):
                return p2, k2, "dialect|" + str(i2)
    except Exception:
        pass
    if not V9_OFF:  # v9 (02/11/2026): pipeline/extra3.py (cung ky thang truoc, TB 1 don, ca sang/chieu)
        try:
            r9 = build_v9(q["question"], q["as_of_date"], db, canon, fix_typos)
        except Exception:
            r9 = None
        if r9:
            t, ans, k, det = r9
            if t == "unanswerable":
                return {"id": q["id"], "type": t, "reason": "cau hoi chu quan, du lieu khong ghi"}, k, "w|" + str(det)
            return {"id": q["id"], "type": t, "answer": ans}, k, "w|" + str(det)
    if not V10_OFF:  # v10 (02/11/2026): pipeline/imports.py (nhap hang) + pipeline/debt.py (cong no) doc file goc
        try:
            r10 = build_v10(q["question"], q["as_of_date"], db, canon, fix_typos)
        except Exception:
            r10 = None
        if r10:
            t, ans, k, det = r10
            return {"id": q["id"], "type": t, "answer": ans}, k, "v|" + str(det)
    return pred, kind, info


def _predict_v7(q, db):
    """v7 (01/11/2026): v6 abstain -> pipeline/extra.py (sua loi go telex + 4 nhom cau moi).
    Tat bang DATAMATE_EXTRA=0. Cau tra loi nho extra co info bat dau 'x|' (nhom moi) hoac 'typo|' (luat cu tren cau da sua go)."""
    pred, kind, info = _predict_v6(q, db)
    # kind bi gate.json chan (allowed=False) thi ve sau cung thanh abstain -> cho extra thu
    if EXTRA_OFF or (pred.get("type") != "abstain" and kind not in _GATED_V6):
        return pred, kind, info
    try:
        cq = canon(q["question"])
        s = fix_typos(cq)
        r = build_extra(s, q["as_of_date"], db)
    except Exception:
        return pred, kind, info
    if r:
        t, ans, k, det = r
        return {"id": q["id"], "type": t, "answer": ans}, k, "x|" + str(det)
    if s == cq:
        return pred, kind, info
    try:
        p2, k2, i2 = _predict_strict(dict(q, question=s), db)
    except Exception:
        return pred, kind, info
    if p2.get("type") == "abstain" or k2 not in TYPO_RERUN_KINDS or p2.get("answer") in (0, 0.0):
        return pred, kind, info
    if k2 in ("revenue", "orders-count", "average-order", "best-revenue-day", "cancel-count") and _EXTRA_GUARD.search(s):
        return pred, kind, info
    return p2, k2, "typo|" + str(i2)


def _predict_v6(q, db):
    """v6 (01/11/2026): cau goc abstain -> thu lai voi cau da chuan hoa tieng long (pipeline/canon.py).
    Tat bang DATAMATE_CANON=0. Cau tra loi nho canon co info bat dau 'canon|'."""
    pred, kind, info = _predict_strict(q, db)
    if pred.get("type") != "abstain" or CANON_OFF:
        return pred, kind, info
    try:
        cq = canon(q["question"])
    except Exception:
        return pred, kind, info
    if not MONTHS_OFF:
        try:
            r = build_months(cq, q["as_of_date"], db)
        except Exception:
            r = None
        if r:
            t, ans, k, det = r
            return {"id": q["id"], "type": t, "answer": _num(ans) if t == "percent" else ans}, k, "m6|" + det
    if cq == norm(q["question"]):
        return pred, kind, info
    p2, k2, i2 = _predict_strict(dict(q, question=cq), db)
    if p2.get("type") == "abstain":
        return pred, kind, info
    if p2.get("answer") in (0, 0.0):  # canon: so 0 hay la shop khong ghi loai du lieu -> khong tin
        return pred, kind, info
    # canon: cau co dieu kien (khach/nhom/ca/nhan vien...) ma luat tra so toan shop -> khong tin
    if k2 in ("revenue", "orders-count", "average-order", "best-revenue-day", "cancel-count") and \
            re.search(r"\b(?:khach|nhom|ca sang|ca chieu|nhan vien|kenh|san|zalo|tro len|tro xuong|it nhat|duoi|tren)\b", cq):
        return pred, kind, info
    if k2 == "orders-count" and re.search(r"\b(?:trung binh|binh quan|gia tri)\b", cq):
        return pred, kind, info
    return p2, k2, "canon|" + str(i2)


def _predict_strict(q, db):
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
        if not PC_OFF:  # v5 (01/11/2026): luat doi gia -> % so luong (train 72 dung / 1 sai)
            pc_val, pc_det = build_price_change(q["question"], q["as_of_date"], db, norm)
            if pc_val is not None:
                return {"id": q["id"], "type": "percent", "answer": _num(pc_val)}, "price-change-qty-pct", pc_det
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
from canon import canon  # noqa: E402  (v6)
from months import build_months  # noqa: E402  (v6)
MONTHS_OFF = _os.environ.get("DATAMATE_MONTHS", "1") == "0"
from extra import build_extra, fix_typos, TYPO_RERUN_KINDS  # noqa: E402  (v7) 
from extra2 import build_v8, dialect, health_veto, register as _register_src, V8_OFF  # noqa: E402  (v8)
HEALTH_OFF = _os.environ.get("DATAMATE_HEALTH", "1") == "0"
from extra3 import build_v9, V9_OFF  # noqa: E402  (v9)
from v10 import build_v10, V10_OFF  # noqa: E402  (v10)
from v11 import build_v11, V11_OFF  # noqa: E402  (v11)
from v14 import build_v14  # noqa: E402  (v14, 12/11/2026)
from v15 import build_v15  # noqa: E402  (v15, 13/11/2026)
from v16 import rewrites as v16_rewrites  # noqa: E402  (v16, 13/11/2026)
from v18 import build_v18  # noqa: E402  (v18, 13/11/2026)
from v19 import build_v19  # noqa: E402  (v19, 13/11/2026)
from v20 import build_v20  # noqa: E402  (v20, 13/11/2026)
from v28 import build_v28  # noqa: E402  (v28, 16/11/2026)
from v22 import check_unanswerable  # noqa: E402  (v22, 15/11/2026)
try:
    _GATE_BASE = json.loads((pathlib.Path(__file__).resolve().parents[1] / "config" / "gate.json").read_text(encoding="utf-8"))["kinds"]
except Exception:
    _GATE_BASE = {}
