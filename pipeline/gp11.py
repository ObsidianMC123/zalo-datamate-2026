"""v11 (02/11/2026): LAI GOP (rulebook muc 5) lam lai tu dau, thay profit.py.
  lai gop = sum tren dong hang cua don tinh doanh thu (muc 1): Thanh tien - SL(don vi BAN) x Gia von ghi tren dong.
  - bo dong trung nhau hoan toan (loi xuat file, muc 8)
  - KIEM TRA: tong Thanh tien cac dong = tong revenue bang orders cua ky (lech > 1 dong -> khong tra loi)
  train (s68_gp_try): biz_109 5/5, biz_106 2/2 khop gold tung dong.
Kind: g-gp-total (number), g-gp-top (string: mat hang lai gop cao nhat), g-net (lai rong = lai gop - so chi phi thang)
"""
from __future__ import annotations
import datetime as dt, functools, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "datamate"))
from solver import norm, number, date as pdate  # noqa: E402
from v11util import A, period, money_round  # noqa: E402

C_OID = ["ma hoa don", "mahoadon", "don so", "ma don", "so hd", "ma don hang"]
C_QTY = ["so luong", "sl", "s l"]
C_COST = ["gia von", "giavonlucban", "gia von luc ban", "gia von khi ban"]
C_AMT = ["thanh tien", "trigia", "tri gia", "thanh tien d", "thanh tien (d)"]
C_CODE = ["ma hang", "mahanghoa", "ma hang hoa", "ma h hoa", "barcode", "ma sku"]
C_NAME = ["ten hang", "ten hang hoa", "hang hoa", "ten san pham", "ten mon", "mat hang", "tengoi"]


@functools.lru_cache(maxsize=8)
def _lines(src_dir):
    import imports as I
    out, seen = [], set()
    found = False
    for t, cols, rows in I._tables(src_dir, lambda n: "nhap" not in norm(n).replace(" ", "")):
        co, cq, cc, ca = I._pick(cols, C_OID), I._pick(cols, C_QTY), I._pick(cols, C_COST), I._pick(cols, C_AMT)
        if not (co and cq and cc and ca) or not rows:
            continue
        found = True
        ck, cn = I._pick(cols, C_CODE), I._pick(cols, C_NAME)
        for r in rows:
            key = (t,) + tuple(str(v) for v in r.values())
            if key in seen:
                continue
            seen.add(key)
            if r.get(cc) in (None, "") or r.get(cq) in (None, "") or r.get(ca) in (None, ""):
                return None
            out.append((str(r.get(co)).strip(), str(r.get(ck) if ck else r.get(cn)).strip(),
                        str(r.get(cn)).strip() if cn else "", float(number(r.get(cq))), float(number(r.get(cc))),
                        float(number(r.get(ca)))))
    return out if found and out else None


@functools.lru_cache(maxsize=8)
def _pnames(src_dir):
    import imports as I
    out = {}
    for t, cols, rows in I._tables(src_dir, lambda n: True):
        if len(rows) > 5000:
            continue
        ck = I._pick(cols, C_CODE)
        cn = I._pick(cols, ["tengoi", "ten goi", "ten hang", "ten hang hoa", "ten san pham", "ten mat hang", "ten mon"])
        if ck and cn:
            for r in rows:
                if r.get(ck) not in (None, "") and r.get(cn) not in (None, ""):
                    out.setdefault(str(r.get(ck)).strip(), str(r.get(cn)).strip())
    return out


def _expenses(src_dir, a, b):
    """so chi phi: bang co cot ngay + tien chi (+ ten file/ten bang co 'chi phi'). None neu khong co."""
    import imports as I
    tot, found = 0.0, False
    for t, cols, rows in I._tables(src_dir, lambda n: "chiphi" in norm(n).replace(" ", "")):
        cd = I._pick(cols, ["ngay", "ngay mua", "ngay chi", "thoi gian"])
        cm = I._pick(cols, ["tien chi", "so tien", "tien", "thanh tien", "chi phi"])
        if not (cd and cm):
            continue
        found = True
        for r in rows:
            d = pdate(r.get(cd))
            if d is None:
                if any(v not in (None, "") for v in r.values()):
                    return None
                continue
            if a <= d <= b:
                tot += float(number(r.get(cm)))
    return tot if found else None


def build_gp11(question, as_of, db, canon, fix):
    a = A(question)
    gp = re.search(r"\b(?:lai gop|loi gop|loi nhuan gop|laix gop)\b", a)
    top_loi = re.search(r"\b(?:loi|lai) (?:nhieu nhat|nhat|cao nhat)\b|\bcho loi nhieu nhat\b|\blai gop cao nhut\b", a)
    net = re.search(r"\b(?:lai rong|loi nhuan rong|loi that|lai that)\b|tru chi phi", a)
    if not (gp or top_loi or net):
        return None
    if re.search(r"%|phan tram|ti le|ty le|bien|so voi|tang|giam|trung binh|binh quan|ca sang|ca chieu|nhan vien|khach|nhom|top \d|\b\d+ (?:mat hang|mon|san pham)", a):
        return None
    import imports as I
    src = I._src_dir(db)
    if not src:
        return None
    asof = dt.date.fromisoformat(as_of[:10])
    p = period(a, asof)
    if not p or p[2] == "now":
        return None
    s0, e0, _ = p
    ods = db.execute("SELECT id, order_date, status, revenue FROM orders").fetchall()
    if not ods:
        return None
    dmin = min(o[1][:10] for o in ods)
    if s0.isoformat() < dmin:
        return None
    valid = {str(o[0]).split("|", 1)[-1]: o[3] for o in ods if o[2] == "valid" and s0.isoformat() <= o[1][:10] <= e0.isoformat()}
    if not valid:
        return None
    L = _lines(str(src))
    if not L:
        return None
    sel = [x for x in L if x[0] in valid]
    rev = sum(valid.values())
    if abs(sum(x[5] for x in sel) - rev) > 1.0 or len({x[0] for x in sel}) != len(valid):
        return None
    det = f"{s0}..{e0} rev={rev}"
    if (gp or top_loi) and re.search(r"\b(?:nao|gi|mo|sp nao|hang nao|mon nao)\b", a) and re.search(r"\b(?:nhat|nhut)\b", a):
        agg = {}
        for oid, k, nm, q, c, am in sel:
            if re.search(r"phi phuc vu", A(nm or k)):
                continue
            agg[k] = agg.get(k, 0.0) + am - q * c
        best = sorted(agg.items(), key=lambda kv: -kv[1])
        if len(best) < 2 or abs(best[0][1] - best[1][1]) < 0.5:
            return None
        name = _pnames(str(src)).get(best[0][0])
        if not name:
            nms = {x[2] for x in sel if x[1] == best[0][0] and x[2]}
            name = nms.pop() if len(nms) == 1 else None
        if not name:
            return None
        return "string", name, "g-gp-top", det
    if re.search(r"\b(?:nao|ai|gi|mo)\b", a):
        return None
    g = rev - sum(q * c for oid, k, nm, q, c, am in sel)
    if net:
        if not (s0.day == 1 and s0.month == e0.month):
            return None
        ex = _expenses(str(src), s0, e0)
        if ex is None:
            return None
        return "number", money_round(g - ex), "g-net", det + f" ex={ex}"
    return "number", money_round(g), "g-gp-total", det
