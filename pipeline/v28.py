"""v28 (16/11/2026):
1. k28-line-fee: phi ship, voucher, dung diem tru tien luu duoi dang dong trong order_lines (vd dev_013).
2. k28-cgrp: nhom khach hang doc tu cot 'Nhom khach hang' trong file goc khi bang customers rong (vd dev_007, dev_008).
"""
from __future__ import annotations
import calendar, csv, datetime as dt, functools, os, pathlib, re, unicodedata

V28_OFF = os.environ.get("DATAMATE_V28", "1") == "0"


def _A(s):
    s = str(s or "").replace("đ", "d").replace("Đ", "D")
    s = "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", s).strip()


def _month_v28(s: str, asof: dt.date):
    if re.search(r"\b(?:thang nay|th nay|thang ni)\b", s) and not re.search(r"20\d\d", s):
        return dt.date(asof.year, asof.month, 1), asof
    if re.search(r"\b(?:thang truoc|thang roi|thang trc)\b", s) and not re.search(r"20\d\d", s):
        y, m = (asof.year - 1, 12) if asof.month == 1 else (asof.year, asof.month - 1)
        return dt.date(y, m, 1), min(dt.date(y, m, calendar.monthrange(y, m)[1]), asof)
    hits = []
    for pat in (
        r"\b(?:thang|th|t)\s*(\d{1,2})\s*(?:/|-|\s+nam\s+)\s*(20\d\d|\d{2})\b",
        r"(?<![\d/-])(\d{1,2})\s*[/-]\s*(20\d\d|\d{2})(?![\d/-])",
    ):
        for mm in re.finditer(pat, s):
            m, y = int(mm.group(1)), int(mm.group(2))
            if y < 100:
                y += 2000
            if 1 <= m <= 12 and 2020 <= y <= 2030 and (y, m) not in hits:
                hits.append((y, m))
    if len(hits) != 1:
        return None
    y, m = hits[0]
    a = dt.date(y, m, 1)
    if a > asof:
        return None
    return a, min(dt.date(y, m, calendar.monthrange(y, m)[1]), asof)


@functools.lru_cache(maxsize=16)
def _inline_cgrp(src_dir: str):
    import sys
    ROOT = pathlib.Path(__file__).resolve().parents[1]
    if str(ROOT / "datamate") not in sys.path:
        sys.path.insert(0, str(ROOT / "datamate"))
    from solver import from_excel, norm

    OID_KEYS = {"ma hoa don", "ma don hang", "ma don", "ma bill", "bill", "so phieu", "ma chung tu", "don so", "order id", "ma giao dich"}
    GRP_KEYS = {"nhom khach hang", "nhom kh", "doi tuong kh", "hang khach hang"}

    def pick(cols, wanted):
        for c in cols:
            if norm(c) in wanted:
                return c
        return None

    out = {}
    d = pathlib.Path(src_dir)
    if not d.is_dir():
        return out
    for f in sorted(d.iterdir()):
        suf = f.suffix.lower()
        if suf == ".csv":
            for enc in ("utf-8-sig", "utf-8", "cp1258", "latin1"):
                try:
                    with open(f, encoding=enc, newline="") as fp:
                        sample = fp.read(4096); fp.seek(0)
                        try:
                            delim = csv.Sniffer().sniff(sample, delimiters=",;\t").delimiter
                        except Exception:
                            delim = ","
                        rd = csv.DictReader(fp, delimiter=delim)
                        cols = rd.fieldnames or []
                        co, cg = pick(cols, OID_KEYS), pick(cols, GRP_KEYS)
                        if co and cg:
                            for r in rd:
                                oid, grp = str(r.get(co) or "").strip(), str(r.get(cg) or "").strip()
                                if oid and grp:
                                    out[oid] = _A(grp)
                    break
                except UnicodeError:
                    continue
        elif suf == ".xlsx":
            try:
                sheet_cols = {}
                for r in from_excel(f):
                    sh = r.get("_source_sheet", "")
                    if sh not in sheet_cols:
                        cols = [k for k in r.keys() if k != "_source_sheet"]
                        sheet_cols[sh] = (pick(cols, OID_KEYS), pick(cols, GRP_KEYS))
                    co, cg = sheet_cols[sh]
                    if co and cg:
                        oid, grp = str(r.get(co) or "").strip(), str(r.get(cg) or "").strip()
                        if oid and grp:
                            out[oid] = _A(grp)
            except Exception:
                continue
    return out


def build_v28(question: str, as_of: str, db):
    if V28_OFF:
        return None
    s = _A(question)
    asof = dt.date.fromisoformat(as_of[:10])
    per = _month_v28(s, asof)
    if not per:
        return None
    a, b = per
    a_s, b_s = a.isoformat(), b.isoformat() + "T99"

    # 1. k28-line-fee: phi ship / voucher / dung diem
    if not re.search(r"\b(?:nhom|nhan vien|nv|ca sang|ca chieu|trung binh|binh quan|%|phan tram|ti le|ty le|so don|may don)\b", s):
        kind_fee = None
        if re.search(r"\b(?:phi ship|tien ship|phi giao hang|phi van chuyen)\b", s) and re.search(r"\b(?:bao nhieu|bnhiu|bn|nhieu|tong)\b", s):
            kind_fee = "ship"
        elif re.search(r"\bvoucher\b", s) and re.search(r"\b(?:giam|bao nhieu|bnhiu|bn|nhieu|tong)\b", s):
            kind_fee = "voucher"
        elif re.search(r"\bdung diem\b", s) and re.search(r"\b(?:tru|giam|bao nhieu|bnhiu|bn|nhieu|tong)\b", s):
            kind_fee = "diem"
        if kind_fee:
            rows = db.execute(
                "SELECT l.product, l.amount FROM order_lines l JOIN orders o ON o.id=l.order_id "
                "WHERE o.status='valid' AND o.order_date>=? AND o.order_date<=?", (a_s, b_s)
            ).fetchall()
            tot, hits = 0.0, 0
            for prod, amt in rows:
                ap = _A(prod)
                if kind_fee == "ship" and ap in ("phi ship", "phi giao hang", "phi van chuyen"):
                    tot += (amt or 0); hits += 1
                elif kind_fee == "voucher" and ap == "voucher":
                    tot += (amt or 0); hits += 1
                elif kind_fee == "diem" and re.fullmatch(r"dung \d+ diem", ap):
                    tot += (amt or 0); hits += 1
            if hits > 0 and abs(tot) > 0:
                val = int(round(abs(tot)))
                return "number", val, "k28-line-fee", f"{a}..{b} fee={kind_fee} hits={hits} val={val}"

    # 2. k28-cgrp: nhom khach hang doc tu file goc khi bang customers rong
    if re.search(r"\b(?:khach nhom|nhom khach)\b", s) and not re.search(r"\b(?:mat hang|san pham|mon|huy|tra|so don|bao nhieu don|may don|no|chiu)\b", s):
        if db.execute("SELECT COUNT(*) FROM customers").fetchone()[0] == 0:
            from extra2 import _src
            src_info = _src(db)
            if src_info:
                omap = _inline_cgrp(str(src_info[0] / "data" / src_info[1]))
                if omap:
                    grps = sorted(set(omap.values()))
                    hits_g = [g for g in grps if re.search(r"\bnhom (?:khach )?" + re.escape(g) + r"\b", s)]
                    if not hits_g and "than thiet" in grps and "than thiet" in s:
                        hits_g = ["than thiet"]
                    if len(hits_g) == 1:
                        tg = hits_g[0]
                        ods = db.execute("SELECT id, revenue FROM orders WHERE status='valid' AND order_date>=? AND order_date<=?", (a_s, b_s)).fetchall()
                        if ods:
                            tot_all = sum(r[1] or 0 for r in ods)
                            grp_revs = [r[1] or 0 for r in ods if omap.get(str(r[0]).split("|", 1)[-1]) == tg]
                            if grp_revs and tot_all > 0:
                                if "%" in question or re.search(r"\b(?:phan tram|ti le|ty le|ti trong|chiem|dong gop)\b", s):
                                    return "percent", round(100.0 * sum(grp_revs) / tot_all, 2), "k28-cgrp", f"{a}..{b} cgrp={tg} share"
                                if re.search(r"\b(?:trung binh|binh quan)\b", s):
                                    return "number", int(round(sum(grp_revs) / len(grp_revs))), "k28-cgrp", f"{a}..{b} cgrp={tg} avg"
                                if re.search(r"\b(?:doanh thu|dthu|tien|tong cong|tong)\b", s):
                                    return "number", int(round(sum(grp_revs))), "k28-cgrp", f"{a}..{b} cgrp={tg} rev"
    return None
