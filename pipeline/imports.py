"""v10 (02/11/2026): cau hoi NHAP HANG doc thang tu file goc (rulebook muc 5).

  v-import-total  : "tong tien nhap hang <ky>"            = tong tien cac phieu nhap co ngay phieu trong ky, bo phieu huy
  v-import-top-ncc: "nha cung cap nao nhap nhieu tien nhat" = NCC co tong tien nhap cao nhat (hoa -> abstain)
  v-import-avgprice: "gia nhap binh quan mot <dvt> X <ky>"  = sum(SL*gia)/sum(SL) theo DON VI NHAP, bo phieu huy
  v-import-net    : "so nhap tru so ban cua X <ky>"        = SL nhap - SL ban (cung don vi) -> chi khi don vi khop

Bang nhap hang nhan dien theo TEN file/sheet/bang co chu "nhap" + ten cot (khong hardcode biz).
Chi chay khi v9 abstain. Tat: set DATAMATE_V10=0
"""
from __future__ import annotations
import csv, datetime as dt, functools, os, pathlib, re, sqlite3, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "datamate"))
from solver import norm, number, date as _date  # noqa: E402

V10_OFF = os.environ.get("DATAMATE_V10", "1") == "0"

C_ID = ["so phieu", "ma nhap hang", "ma phieu nhap", "maphieunhap", "ma don nhap", "so phieu nhap", "ma phieu"]
C_DATE = ["ngay nhap", "ngaynhapkho", "ngay phieu", "thoi gian", "ngay"]
C_NCC = ["nha cung cap", "ma ncc", "manhacungcap", "ma nha cung cap", "ncc", "ten ncc"]
C_STATUS = ["trang thai phieu", "trang thai", "tinhtrang", "tinh trang"]
C_TOTAL = ["can tra ncc", "tong tien phieu", "tonggiatrinhap", "tong gia tri nhap"]
C_NAME = ["ten mat hang", "ten hang hoa", "ten hang", "ten san pham", "product", "hang hoa", "hang", "mat hang", "tengoi"]
C_CODE = ["ma hang", "mahanghoa", "ma sku", "ma hang ban", "ma vach", "sku", "ma hang hoa"]
C_UNIT = ["dvt nhap", "dvt", "donvitinh", "don vi tinh", "don vi"]
C_QTY = ["sl nhap", "so luong nhap", "so luong", "sl"]
C_PRICE = ["gia nhap", "don gia nhap", "dongianhap", "don gia"]
C_AMT = ["thanh tien"]
C_NOTE = ["ghi chu", "ghi chu", "note", "luu y", "noi dung", "dien giai", "mo ta"]


def _pick(cols, wanted):
    nc = {}
    for c in cols:
        if c not in (None, ""):
            nc.setdefault(norm(c), c)
    for w in wanted:
        if w in nc:
            return nc[w]
    return None


def _xlsx_tables(p, want):
    from openpyxl import load_workbook
    wb = load_workbook(p, read_only=True, data_only=True)
    try:
        for ws in wb:
            tname = "%s[%s]" % (p.name, ws.title)
            if not want(tname):
                continue
            it = ws.iter_rows(values_only=True)
            hdr = None
            for ix, row in enumerate(it):
                if ix >= 12:
                    break
                vals = [str(x).strip() if x is not None else "" for x in row]
                if sum(bool(v) for v in vals) >= 3:
                    hdr = vals
                    break
            if not hdr:
                continue
            rows = [{k: v for k, v in zip(hdr, r) if k} for r in it]
            yield tname, hdr, rows
    finally:
        wb.close()


def _csv_table(p):
    for enc in ("utf-8-sig", "cp1258", "latin1"):
        try:
            with open(p, encoding=enc, newline="") as f:
                sample = f.read(4096); f.seek(0)
                try:
                    delim = csv.Sniffer().sniff(sample, delimiters=",;\t").delimiter
                except Exception:
                    delim = ","
                rd = csv.DictReader(f, delimiter=delim)
                rows = list(rd)
                return p.name, list(rd.fieldnames or []), rows
        except UnicodeError:
            continue
    return None


def _tables(src_dir, want):
    d = pathlib.Path(src_dir)
    for f in sorted(d.iterdir()):
        suf = f.suffix.lower()
        try:
            if suf == ".xlsx":
                yield from _xlsx_tables(f, want)
            elif suf == ".csv" and want(f.name):
                t = _csv_table(f)
                if t:
                    yield t
            elif suf in (".sqlite", ".db"):
                db = sqlite3.connect(f"file:{f}?mode=ro", uri=True)
                db.row_factory = sqlite3.Row
                try:
                    for (t,) in db.execute("select name from sqlite_master where type='table'").fetchall():
                        tname = f"{f.name}:{t}"
                        if not want(tname):
                            continue
                        cur = db.execute(f'select * from "{t}"')
                        cols = [c[0] for c in cur.description]
                        yield tname, cols, [dict(zip(cols, r)) for r in cur.fetchall()]
                finally:
                    db.close()
        except Exception:
            continue


def _is_import(tname):
    return "nhap" in norm(tname).replace(" ", "")


def _is_small_ref(tname):
    n = norm(tname)
    return not _is_import(tname) and not re.search(r"hoa ?don|don ?hang|ban ?hang|chi ?tiet|giao ?dich|thanh ?toan|the ?kho|so ?quy|ton", n)


def _s(v):
    return "" if v is None else str(v).strip()


def _cancel(v):
    n = norm(v)
    return bool(re.search(r"\bhuy\b|cancel|da xoa|\bxoa\b", n))


@functools.lru_cache(maxsize=32)
def load(src_dir):
    """-> dict(receipts={id:{date,ncc,total,cancel}}, lines=[{rid,name,code,unit,qty,price,amt}], ncc_names, prod_names)"""
    tabs = list(_tables(src_dir, _is_import))
    heads, dets = [], []
    for tname, cols, rows in tabs:
        cid, cd, cq = _pick(cols, C_ID), _pick(cols, C_DATE), _pick(cols, C_QTY)
        if not cid or not rows:
            continue
        if cd and cq:
            heads.append((tname, cols, rows)); dets.append((tname, cols, rows))
        elif cd:
            heads.append((tname, cols, rows))
        elif cq:
            dets.append((tname, cols, rows))
    if not heads:
        return None
    rec = {}
    for tname, cols, rows in heads:
        cid, cd, cn, cs, ct = (_pick(cols, C_ID), _pick(cols, C_DATE), _pick(cols, C_NCC),
                               _pick(cols, C_STATUS), _pick(cols, C_TOTAL))
        cnote = _pick(cols, C_NOTE)
        for r in rows:
            rid = _s(r.get(cid))
            d = _date(r.get(cd)) if r.get(cd) not in (None, "") else None
            if not rid or not d:
                continue
            x = rec.setdefault(rid, {"date": d, "ncc": "", "total": None, "cancel": False})
            if cn and _s(r.get(cn)):
                x["ncc"] = _s(r.get(cn))
            if ct and r.get(ct) not in (None, ""):
                x["total"] = number(r.get(ct))
            if cs and _cancel(r.get(cs)):
                x["cancel"] = True
    lines = []
    for tname, cols, rows in dets:
        cid, cq = _pick(cols, C_ID), _pick(cols, C_QTY)
        cnm, cco, cu, cp, ca = (_pick(cols, C_NAME), _pick(cols, C_CODE), _pick(cols, C_UNIT),
                                _pick(cols, C_PRICE), _pick(cols, C_AMT))
        cs = _pick(cols, C_STATUS)
        for r in rows:
            rid = _s(r.get(cid))
            if not rid or rid not in rec or r.get(cq) in (None, ""):
                continue
            q = number(r.get(cq))
            pr = number(r.get(cp)) if cp and r.get(cp) not in (None, "") else None
            am = number(r.get(ca)) if ca and r.get(ca) not in (None, "") else None
            if cs and _cancel(r.get(cs)):
                rec[rid]["cancel"] = True
            lines.append({"rid": rid, "name": _s(r.get(cnm)) if cnm else "", "code": _s(r.get(cco)) if cco else "",
                          "unit": _s(r.get(cu)) if cu else "", "qty": q, "price": pr, "amt": am})
    # tong tien phieu: uu tien cot tong cua phieu; khong co thi cong thanh tien / SL*gia
    by, bad = {}, set()
    for ln in lines:
        v = ln["amt"] if ln["amt"] is not None else (ln["qty"] * ln["price"] if ln["price"] is not None else None)
        if v is None:
            bad.add(ln["rid"])
        else:
            by[ln["rid"]] = by.get(ln["rid"], 0) + v
    for rid, x in rec.items():
        if x["total"] is None and rid not in bad:
            x["total"] = by.get(rid)
    # ten NCC / ten hang tu bang tham chieu nho
    codes_ncc = {x["ncc"] for x in rec.values() if x["ncc"]}
    codes_prod = {ln["code"] for ln in lines if ln["code"] and not ln["name"]}
    ncc_names, prod_names = {}, {}
    if codes_ncc or codes_prod:
        for tname, cols, rows in _tables(src_dir, _is_small_ref):
            if not rows or len(rows) > 20000:
                continue
            for c in cols:
                if c in (None, ""):
                    continue
                vals = {_s(r.get(c)) for r in rows}
                nmc = None
                if codes_ncc and len(codes_ncc & vals) >= 0.9 * len(codes_ncc) and not (codes_ncc & set(ncc_names)):
                    nmc = _pick([k for k in cols if k != c], ["ten ncc", "ten nha cung cap", "tengoi", "ten goi", "ten", "ten cong ty", "nha cung cap"])
                    if nmc:
                        for r in rows:
                            if _s(r.get(c)) in codes_ncc and _s(r.get(nmc)):
                                ncc_names[_s(r.get(c))] = _s(r.get(nmc))
                if codes_prod and len(codes_prod & vals) >= 0.9 * len(codes_prod) and not prod_names:
                    nmc = _pick([k for k in cols if k != c], ["ten hang", "ten hang hoa", "ten san pham", "tengoi", "ten goi", "ten mat hang", "ten"])
                    if nmc:
                        for r in rows:
                            if _s(r.get(c)) and _s(r.get(nmc)):
                                prod_names[_s(r.get(c))] = _s(r.get(nmc))
    for ln in lines:
        if not ln["name"] and ln["code"] in prod_names:
            ln["name"] = prod_names[ln["code"]]
    return {"rec": rec, "lines": lines, "ncc_names": ncc_names}


# ------------------------------------------------------------------ cau hoi
def _src_dir(db):
    from extra2 import _src
    s = _src(db)
    if not s:
        return None
    return str(pathlib.Path(s[0]) / "data" / s[1])


def _period(s, asof, db, data_dates):
    from datamate_rule_planner import parse_period
    a, b, k = parse_period(s, asof)
    if a is None or k in ("unknown",):
        return None
    if len(re.findall(r"\bthang \d{1,2}\b|\bthang (?:nay|truoc)\b|\bquy [1-4]\b|\btuan\b|\bhom (?:nay|qua)\b"
                      r"|\bngay gan nhat\b|\btu dau nam\b|\bnam \d{4}\b", s)) not in (1, 2):
        return None
    b = min(b, asof)
    if not data_dates or a < min(data_dates) or b > max(data_dates) + dt.timedelta(days=40) or b < a:
        return None
    return a, b


IMP = r"\b(?:nhap hang|tien nhap|hang nhap|phieu nhap|nhap vao|nhap ve|danh hang ve|nhap hang hoa)\b"
NUM_Q = r"\b(?:bao nhieu|bnhiu|bn|bao nhiu|nhieu|may|het)\b"
BAD = re.compile(r"\b(?:khach|ban ra|ban duoc|ban dc|doanh thu|tra lai|tra hang|loi|lai|ton|con lai|chiem|%|phan tram"
                 r"|tang|giam|so voi|chenh|trung binh|binh quan|moi phieu|1 phieu|mot phieu|so phieu|bao nhieu phieu|may phieu"
                 r"|chinh|tin cay|uy tin|thuong xuyen|no|cong no|chua tra|tra ncc|thanh toan)\b")


def _valid_rec(L, a, b):
    return {rid: x for rid, x in L["rec"].items() if a <= x["date"] <= b and not x["cancel"]}


def _prod_match(s, L):
    names = {}
    for ln in L["lines"]:
        if ln["name"]:
            names.setdefault(norm(ln["name"]), ln["name"])
    hits = [k for k in names if len(k) >= 4 and re.search(r"(?:^|\s)" + re.escape(k) + r"(?:\s|$)", s)]
    if not hits:
        return None, None
    hits.sort(key=len, reverse=True)
    best = hits[0]
    # ten khac dai bang / chua ten best -> mo ho
    if len(hits) > 1 and len(hits[1]) == len(best):
        return None, None
    return best, names[best]


def f_total(s, asof, L):
    if not re.search(IMP, s) or not re.search(NUM_Q, s):
        return None
    if not re.search(r"\b(?:tien|gia tri|tong)\b", s) and not re.search(r"\bnhap hang het\b", s):
        return None
    if BAD.search(s) or re.search(r"\b(?:nha cung cap|cung cap|ncc|nao|ai)\b", s) or re.search(r"\bgia nhap\b", s):
        return None
    pk, _ = _prod_match(s, L)
    if pk:
        return None
    p = _period(s, asof, None, [x["date"] for x in L["rec"].values()])
    if not p:
        return None
    rs = _valid_rec(L, *p)
    if not rs or any(x["total"] is None for x in rs.values()):
        return None
    v = sum(x["total"] for x in rs.values())
    return "number", _n(v), "v-import-total", f"{p[0]}..{p[1]} n={len(rs)}"


def f_top_ncc(s, asof, L):
    if not re.search(r"\b(?:nha cung cap|cung cap|ncc)\b", s) or not re.search(r"\b(?:nao|ai)\b", s):
        return None
    if not re.search(r"\b(?:nhieu tien|tien nhap|tong tien|cao nhat|lon nhat|nhieu nhat)\b", s):
        return None
    if not re.search(r"\bnhap\b", s):
        return None
    if re.search(r"\b(?:chinh|tin cay|uy tin|thuong xuyen|so lan|bao nhieu phieu|may phieu|nhieu phieu|it nhat|thap nhat|so luong)\b", s):
        return None
    pk, _ = _prod_match(s, L)
    if pk:
        return None
    p = _period(s, asof, None, [x["date"] for x in L["rec"].values()])
    if not p:
        return None
    rs = _valid_rec(L, *p)
    if not rs or any(x["total"] is None or not x["ncc"] for x in rs.values()):
        return None
    agg = {}
    for x in rs.values():
        agg[x["ncc"]] = agg.get(x["ncc"], 0) + x["total"]
    best = sorted(agg.items(), key=lambda kv: -kv[1])
    if len(best) > 1 and abs(best[0][1] - best[1][1]) < 0.5:
        return None
    code = best[0][0]
    name = L["ncc_names"].get(code, code)
    if re.fullmatch(r"[A-Za-z]{0,4}[-_ ]?\d+", name):  # chi co ma, khong co ten -> khong tra
        return None
    return "string", name, "v-import-top-ncc", f"{p[0]}..{p[1]} {best[:2]}"


def f_avg_price(s, asof, L):
    if not re.search(r"\bnhap\b", s) or not re.search(r"\b(?:binh quan|trung binh|bq)\b", s):
        return None
    if re.search(r"\b(?:ban|khach|doanh thu|loi|lai)\b", s.replace("ban ra", "")):
        pass
    if re.search(r"\b(?:ban ra|ban duoc|doanh thu|khach|loi|lai|ncc|cung cap)\b", s):
        return None
    m = re.search(r"\b(?:mot|1|moi)\s+([a-z]+)\b", s)
    if not m:
        return None
    unit = m.group(1)
    pk, pname = _prod_match(s, L)
    if not pk:
        return None
    p = _period(s, asof, None, [x["date"] for x in L["rec"].values()])
    if not p:
        return None
    rs = _valid_rec(L, *p)
    sel = [ln for ln in L["lines"] if ln["rid"] in rs and norm(ln["name"]) == pk]
    if not sel or any(ln["price"] is None and ln["amt"] is None for ln in sel):
        return None
    units = {norm(ln["unit"]) for ln in sel}
    if len(units) != 1 or (units != {unit} and units != {""}):
        return None
    if units == {""}:
        return None
    q = sum(ln["qty"] for ln in sel)
    if q <= 0:
        return None
    v = sum(ln["qty"] * ln["price"] if ln["price"] is not None else ln["amt"] for ln in sel)
    return "number", int(v / q + 0.5), "v-import-avgprice", f"{pname} {unit} {p[0]}..{p[1]} n={len(sel)}"


def _n(v):
    r = round(float(v), 2)
    return int(r) if float(r).is_integer() else r


FAM = [f_avg_price, f_top_ncc, f_total]


def build_v10(question, as_of, db, canon, fix):
    src = _src_dir(db)
    if not src:
        return None
    try:
        s = fix(canon(question))
    except Exception:
        return None
    if not re.search(r"\bnhap\b|\bncc\b|cung cap|danh hang ve", s):
        return None
    L = load(src)
    if not L or not L["rec"]:
        return None
    asof = dt.date.fromisoformat(as_of[:10])
    for f in FAM:
        try:
            r = f(s, asof, L)
        except Exception:
            r = None
        if r:
            return r
    return None
