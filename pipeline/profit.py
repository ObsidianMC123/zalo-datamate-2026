"""v10 (02/11/2026): LAI GOP (rulebook muc 5): doanh thu (muc 1) - SL ban x gia von GHI TREN DONG BAN.
Chi chay khi file goc co bang dong ban kem cot gia von (vd pos.sqlite chi_tiet_don.GiaVonLucBan).
  v-gp-total : lai gop <ky>                     (number)
  v-gp-top   : mat hang lai gop cao nhat <ky>   (string)
Tat: set DATAMATE_V10=0
"""
from __future__ import annotations
import datetime as dt, functools, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "datamate"))
from solver import norm, number  # noqa: E402
import imports as I  # noqa: E402

C_OID = ["mahoadon", "ma hoa don", "so hd", "ma don", "ma don hang", "ma bill"]
# chi nhan cot gia von LUC BAN (ghi tren dong ban); cot "gia von" tron co the la gia von hien tai
# (train biz_106: dung "gia von" -> sai 2/2; biz_123 GiaVonLucBan -> dung 5/5)
C_COST = ["giavonlucban", "gia von luc ban", "gia von khi ban", "gia von dong ban"]
C_QTY = ["sl", "so luong"]
C_AMT = ["trigia", "tri gia", "thanh tien"]
C_CODE = ["mahanghoa", "ma hang", "ma hang hoa", "ma sku", "sku"]
C_NAME = ["ten hang", "ten hang hoa", "ten san pham", "ten mat hang", "mat hang", "hang hoa", "ten mon", "mon"]


def _want(t):
    n = norm(t).replace(" ", "")
    return ("chitiet" in n or "dong" in n or "line" in n) and "nhap" not in n


@functools.lru_cache(maxsize=8)
def _lines(src_dir):
    for tname, cols, rows in I._tables(src_dir, _want):
        co, cc, cq, ca = I._pick(cols, C_OID), I._pick(cols, C_COST), I._pick(cols, C_QTY), I._pick(cols, C_AMT)
        if not (co and cc and cq and ca) or not rows:
            continue
        ck, cn = I._pick(cols, C_CODE), I._pick(cols, C_NAME)
        out = []
        for r in rows:
            if r.get(cc) in (None, "") or r.get(cq) in (None, ""):
                return None  # thieu gia von tren dong -> khong tinh
            out.append((str(r.get(co)).strip(), str(r.get(ck) or r.get(cn) or "").strip(), number(r.get(cq)),
                        number(r.get(cc)), number(r.get(ca)) if r.get(ca) not in (None, "") else 0.0))
        return out
    return None


@functools.lru_cache(maxsize=8)
def _pnames(src_dir):
    out = {}
    for tname, cols, rows in I._tables(src_dir, I._is_small_ref):
        ck = I._pick(cols, C_CODE)
        cn = I._pick(cols, ["tengoi", "ten goi", "ten hang", "ten hang hoa", "ten san pham", "ten mat hang", "ten mon"])
        if ck and cn and len(rows) <= 20000:
            for r in rows:
                if r.get(ck) not in (None, "") and r.get(cn) not in (None, ""):
                    out.setdefault(str(r.get(ck)).strip(), str(r.get(cn)).strip())
    return out


def build_profit(question, as_of, db, canon, fix):
    try:
        s = fix(canon(question))
    except Exception:
        return None
    if not re.search(r"\b(?:lai gop|loi gop)\b", s) and not re.search(r"\b(?:loi nhieu nhat|lai nhieu nhat|loi cao nhat|cho loi nhieu nhat)\b", s):
        return None
    if re.search(r"\b(?:lai rong|chi phi|tru|%|phan tram|ti le|ty le|bien|khach|nhom|so voi|tang|giam|trung binh|binh quan|ca sang|ca chieu|nhan vien)\b", s):
        return None
    src = I._src_dir(db)
    if not src:
        return None
    L = _lines(src)
    if not L:
        return None
    ods = db.execute("SELECT id, order_date, status, revenue FROM orders").fetchall()
    if not ods:
        return None
    dates = [dt.date.fromisoformat(o[1][:10]) for o in ods]
    asof = dt.date.fromisoformat(as_of[:10])
    p = I._period(s, asof, None, dates)
    if not p:
        return None
    a, b = p
    valid = {o[0]: o[3] for o, d in zip(ods, dates) if o[2] == "valid" and a <= d <= b}
    if not valid:
        return None
    sel = [x for x in L if x[0] in valid]
    cov = len({x[0] for x in sel}) / len(valid)
    if cov < 0.97:
        return None
    if re.search(r"\b(?:nao|gi|mon nao|sp nao|hang nao|hang mo|mat hang mo|mon mo)\b", s) and re.search(r"\b(?:nhieu nhat|cao nhat|lon nhat)\b", s):
        agg = {}
        for oid, k, q, c, am in sel:
            agg[k] = agg.get(k, 0.0) + am - q * c
        best = sorted(agg.items(), key=lambda kv: -kv[1])
        if len(best) < 2 or abs(best[0][1] - best[1][1]) < 0.5:
            return None
        name = _pnames(src).get(best[0][0], best[0][0])
        if re.fullmatch(r"[A-Za-z]{1,5}[-_]?\d{2,}", name):
            return None
        return "string", name, "v-gp-top", f"{a}..{b} {best[:2]}"
    if re.search(r"\b(?:nao|ai|gi)\b", s):
        return None
    rev = sum(valid.values())
    cost = sum(q * c for oid, k, q, c, am in sel)

    v = round(rev - cost, 2)
    return "number", int(v) if float(v).is_integer() else v, "v-gp-total", f"{a}..{b} rev={rev} cost={cost}"
