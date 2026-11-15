"""Strict guard v3 (31/10/2026) — chặn các câu luật trả lời SAI Ý trên public.

Nguyên tắc: chỉ dùng chữ trong câu hỏi + đáp án + thống kê dữ liệu chung của shop
(KHÔNG dùng id câu hỏi / id doanh nghiệp, KHÔNG dùng nhãn public).
Sai bị trừ 1 điểm, abstain = 0  ->  nghi ngờ là bỏ.
"""
from __future__ import annotations
import os, re, unicodedata
from datamate_rule_planner import norm

_PC2 = os.environ.get("DATAMATE_PC2", "1") != "0"
_PINV = os.environ.get("DATAMATE_PINV", "1") != "0"  # v16 13/11/2026

PCT_KINDS = {"growth-pct", "cancel-rate", "group-share", "customer-group-share",
             "payment-share", "channel-share", "customer-repeat-rate",
             "price-change-qty-pct"}  # v5 02/11/2026
WALKIN = {"", "khach le", "kl", "le", "khach vang lai", "vang lai", "khach", "none", "null", "-"}
NUMWORD = {"hai": 2, "ba": 3, "bon": 4, "nam": 5, "sau": 6, "bay": 7, "tam": 8, "chin": 9, "muoi": 10}
PERIOD_RE = re.compile(r"\b(?:t|th|thang|q|quy)\s*\d{1,2}\b")
LINE_KINDS = {"product-revenue", "product-quantity", "top-products", "size-volume", "group-revenue",
              "group-share", "products-min-orders", "base-unit-quantity", "item-unit-price"}
REV_KINDS = {"revenue", "average-order", "best-revenue-day", "growth-pct", "days-min-revenue",
             "orders-min-revenue", "top-customers", "top-customer", "customer-group-revenue",
             "customer-group-share", "payment-revenue", "payment-share", "channel-share",
             "sales-channel-revenue", "multiple-sales-channels", "multiple-payment-revenues"}
_stats_cache: dict = {}


def fold(x) -> str:
    s = str(x).replace("đ", "d").replace("Đ", "D")
    s = "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", s.lower())).strip()


def has(s, *words):
    return any(w in s for w in words)


def requested_n(s):
    m = re.search(r"\btop\s*(\d{1,2})\b", s) or re.search(r"\b(\d{1,2})\s+(?:mon|mat hang|san pham|sp|hang|khach|dong may|thuoc)\b", s)
    if m:
        return int(m[1])
    m = re.search(r"\b(?:top\s+)?(hai|ba|bon|nam|sau|bay|tam|chin|muoi)\s+(?:mon|mat hang|san pham|sp|khach|hang)\b", s)
    if m:
        return NUMWORD[m[1]]
    return None


def shop_stats(db):
    k = db.execute("PRAGMA database_list").fetchone()[2] or str(id(db))
    if k not in _stats_cache:
        o = db.execute("SELECT COUNT(*), COALESCE(SUM(ABS(revenue)),0) FROM orders").fetchone()
        l = db.execute("SELECT COUNT(*), COALESCE(SUM(ABS(amount)),0), "
                       "SUM(CASE WHEN TRIM(COALESCE(product,''))='' THEN 1 ELSE 0 END) FROM order_lines").fetchone()
        _stats_cache.clear()
        _stats_cache[k] = {"orders": o[0], "rev": o[1], "lines": l[0], "line_amt": l[1], "blank_prod": l[2] or 0}
    return _stats_cache[k]


def question_reason(question: str, kind: str):
    s = norm(question)
    f = fold(question)
    raw = question.lower()
    # 1) câu hỏi % mà kind không phải loại %  (vd revenue trả 319121500 type percent)
    pct_cue = "%" in raw or has(f, "phan tram", "len hay xuong", "tang hay giam", "hon hay kem", "tang giam",
                                "len xuong", "tang truong", "ti le", "ty le", "ti trong", "chiem")
    if pct_cue and kind not in PCT_KINDS:
        return "pct-cue-non-pct-kind"
    # 2) hỏi nhiều đáp án (liệt kê nhiều tháng / từng bên / lần lượt) mà luật trả 1 số
    if kind not in ("multiple-sales-channels", "multiple-payment-revenues"):
        if has(f, "lan luot", "lan nuot", "tung thang", "tung ben", "moi kenh", "moi nguoi", "moi ngui", "tung nguoi"):
            return "multi-answer"
        if kind != "growth-pct" and len(PERIOD_RE.findall(f)) >= 2:
            return "multi-period"
        if kind != "growth-pct" and re.search(r"\bthang\s*\d{1,2}\s*,\s*(?:thang\s*)?\d{1,2}\b", f):
            return "multi-period"
    # 3) câu yes/no, câu hỏi lý do
    if re.search(r"\b(hong|khong|ko|k)\s*$", f) or has(f, "co luon", "luon hon", "luon tang", "luon giam"):
        return "boolean-question"
    # v13 (12/11/2026): cau doi gia co mau co dinh; ten hang "Ong Tho" / "tinh theo ly do" (ly do = ly đó)
    # bi nham la cau hoi tho / ly do -> bo qua 2 luat nay cho price-change-qty-pct. Tat: DATAMATE_PC2=0
    pc_free = kind == "price-change-qty-pct" and _PC2
    if not pc_free and has(f, "vi sao", "tai sao", "ly do", "chu yeu", "giao tre", "giao cham"):
        return "reason-question"
    # 4) mốc thời gian luật hay parse sai
    if re.search(r"\b1\s*/\s*1\b", raw) or re.search(r"\bngay qua\b", f):
        return "fragile-time-expr"
    # 5) theo từng kind
    staff = has(f, " nv ", "nhan vien", " tho ", "thu ngan") or f.startswith("nv ")
    if staff and not pc_free:
        return "staff-question"
    if kind == "revenue":
        if has(f, "trung binh", "binh quan", " bq ", "ngay nao", "bao nhieu ngay", "may ngay", "bnhiu ngay",
               "bn ngay", "hoat chat", "thuoc", "nhom", "khach", "kenh", "chuyen khoan", "tien mat",
               "vi dien tu", "mat hang", "san pham", " sp ", " don ", "size", "ly "):
            return "revenue-qualified"
        m = re.search(r"\btien ban\s+(\w+)", f)
        if m and m[1] not in ("hang", "duoc", "dc", "thang", "quy", "nam", "tuan", "hom", "ngay", "bua", "cua",
                              "trong", "tu", "t", "th", "q", "6", "7", "8", "9", "10", "11", "12") and not m[1].isdigit():
            return "revenue-of-item"
        if re.search(r"\bban\s+(?!duoc|dc|ra|hang|bao|nhieu|may)\w+.*\bduoc bao nhieu tien\b", f):
            return "revenue-of-item"
    if kind == "orders-count" and has(f, "nhom", "mua hang", "ban chiu", "mua chiu", "phai tra", "ghi no", " no ",
                                      "khach", "giao", "san", "online", "zalo", "kenh", "tien mat", "chuyen khoan"):
        return "orders-qualified"
    if kind in ("cancel-count", "cancel-rate") and has(f, "khach nao", "kenh", "mat hang", "san pham"):
        return "cancel-qualified"
    if kind in ("top-products",) and has(f, "dong may", "hang dien thoai", "hang sx", "thuong hieu", "nhom", "doanh thu",
                                         "nhieu tien", "loi", "lai"):
        return "rank-qualified"
    if kind in ("top-customers", "top-customer") and has(f, " no ", "dang no", "con no", "no nhieu", "huy", "trung thanh",
                                                         "sop", "so don", "nhieu don", "ngay"):
        return "customer-rank-qualified"
    # v16 (13/11/2026): "ton" la chuoi con cua "tong"/"boston" -> chan nham ~35 cau train "ban duoc tong cong
    # bao nhieu kg". Doi sang khop nguyen tu. Tat (ve luat cu): DATAMATE_PINV=0
    if kind in ("product-quantity", "product-revenue"):
        if _PINV:
            if re.search(r"\b(?:nhap|tru|con lai|ton)\b", f):
                return "product-inventory"
        elif has(f, "nhap", "tru ", "con lai", "ton"):
            return "product-inventory"
    if kind in ("customer-group-revenue", "group-revenue") and has(f, "trung binh", "binh quan", "moi don", "%"):
        return "group-avg"
    if kind in ("payment-revenue", "sales-channel-revenue"):
        if has(f, " voi ", " va ", "tung", "lan luot", "con don", "moi ben", ","):
            return "two-way-payment"
    if kind in ("debt-repayment",):
        if "no them" in f or ":" in raw or "," in raw or (has(f, "tra no", "tra bot") and has(f, "no them", "mua chiu them")):
            return "debt-two-part"
    if kind in ("total-debt-snapshot", "top-customer-debt-snapshot") and has(f, "qua ", "tren ", "hon ", "tuoi no", "qua han", "ngay"):
        return "debt-snapshot-qualified"
    if kind == "average-order" and has(f, "phai tra", "khach tra", "sau giam", "thu may", "ngay thu"):
        return "avg-qualified"
    if kind == "best-revenue-day" and has(f, "dat khach", "nhieu don", "dong khach"):
        return "best-day-by-orders"
    if kind in ("days-min-revenue", "orders-min-revenue") and has(f, "duoi", "it hon", "khong qua", "tren", "hon "):
        return "threshold-not-from"
    return None


def answer_reason(question: str, kind: str, pred: dict, db):
    t, a = pred.get("type"), pred.get("answer")
    f = fold(question)
    st = shop_stats(db)
    # dữ liệu shop đọc hỏng -> mọi câu liên quan tiền/dòng hàng đều bỏ
    if kind in REV_KINDS and st["rev"] <= 0:
        return "shop-revenue-zero"
    if kind in LINE_KINDS and (st["lines"] == 0 or st["line_amt"] <= 0):
        return "shop-lines-missing"
    if kind in ("top-products",) and st["blank_prod"] > 0:
        return "blank-product-names"
    if t == "percent" and kind not in PCT_KINDS:
        return "percent-type-non-pct-kind"
    if t == "percent" and isinstance(a, (int, float)) and abs(a) > 1000:
        return "percent-out-of-range"
    if t in ("list", "string"):
        items = a if isinstance(a, list) else [a]
        fi = [fold(x) for x in items]
        if any(x in WALKIN or x.startswith("khach le") for x in fi):
            return "walk-in-in-answer"
        if len(set(fi)) != len(fi):
            return "duplicate-items"
        if kind in ("top-customers", "top-customer") and any(re.search(r"\d{4,}", str(x)) for x in items):
            return "customer-name-with-phone"
        n = requested_n(f)
        if kind in ("top-products", "top-customers") and n is not None and n > 1 and len(items) != n:
            return "list-length-mismatch"
        if kind in ("top-products", "top-customers") and t == "string" and n is not None and n > 1:
            return "string-for-topn"
    if kind in ("multiple-sales-channels", "multiple-payment-revenues") and isinstance(a, list):
        if any((x or 0) == 0 for x in a):
            return "zero-in-multi"
    return None


def strict_check(q, kind, pred, db):
    return question_reason(q["question"], kind) or answer_reason(q["question"], kind, pred, db)
