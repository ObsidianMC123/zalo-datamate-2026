"""v11 (02/11/2026): GIA TRI HANG TON KHO theo gia von (rulebook muc 5):
  ton HET ngay D cua tung mat hang x gia von 1 don vi co ban GHI TRONG DANH MUC hang; chi tinh hang con ton (>0).
  - pos.sqlite: the_kho.TonCuoi dong cuoi cung <= het ngay D (theo NgayGioPhatSinh, roi rowid) x san_pham.GiaVonHang
  - xlsx: bang ton (Ma hang | Ton cuoi ky) chi dung khi D = ngay cuoi co du lieu (max ngay don) x danh muc (Ma hang | Gia von)
Kind: i-inv-value
"""
from __future__ import annotations
import datetime as dt, pathlib, re, sqlite3, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "datamate"))
from solver import norm, number  # noqa: E402
from v11util import A, period, money_round  # noqa: E402


def _sqlite_value(f, D):
    con = sqlite3.connect(f"file:{f}?mode=ro", uri=True)
    try:
        tabs = {r[0] for r in con.execute("select name from sqlite_master where type='table'")}
        if not {"the_kho", "san_pham"} <= tabs:
            return None
        cost = {}
        for k, c in con.execute("select MaHangHoa, GiaVonHang from san_pham"):
            if c is None:
                return None
            cost[k] = float(c)
        end = (D + dt.timedelta(days=1)).isoformat()
        last = {}
        for k, t, ton in con.execute("select MaHangHoa, NgayGioPhatSinh, TonCuoi from the_kho order by NgayGioPhatSinh, rowid"):
            if t is None or str(t)[:10] >= end:
                continue
            last[k] = float(ton or 0)
        if not last:
            return None
        if any(k not in cost for k, v in last.items() if v > 0):
            return None
        return sum(v * cost[k] for k, v in last.items() if v > 0)
    finally:
        con.close()


def _xlsx_value(src, D, db):
    import imports as I
    mx = db.execute("select max(substr(order_date,1,10)) from orders").fetchone()[0]
    if not mx or D.isoformat() != mx:
        return None
    ton, cost = None, None
    for t, cols, rows in I._tables(src, lambda n: True):
        ck = I._pick(cols, ["ma hang", "ma sp", "ma hang hoa", "ma h hoa"])
        ct = I._pick(cols, ["ton cuoi ky", "ton kho", "ton cuoi"])
        cc = I._pick(cols, ["gia von", "gia von hien tai"])
        if ck and ct and ton is None:
            ton = {str(r[ck]).strip(): float(number(r[ct])) for r in rows if r.get(ck) not in (None, "")}
        if ck and cc and not ct and cost is None and len(rows) < 5000:
            cost = {str(r[ck]).strip(): float(number(r[cc])) for r in rows if r.get(ck) not in (None, "") and r.get(cc) not in (None, "")}
    if not ton or not cost:
        return None
    if any(k not in cost for k, v in ton.items() if v > 0):
        return None
    return sum(v * cost[k] for k, v in ton.items() if v > 0)


def build_inv11(question, as_of, db, canon, fix):
    a = A(question)
    if not (re.search(r"\bgia von\b", a) and re.search(r"\bkho\b|\bton\b|hang con|con du|nam trong kho", a)):
        return None
    if re.search(r"\b(?:mat hang|mon|san pham|sp)\s+(?:nao|gi)\b|het han|\blo\b|nhap|%|phan tram|so voi", a):
        return None
    import imports as I
    src = I._src_dir(db)
    if not src:
        return None
    asof = dt.date.fromisoformat(as_of[:10])
    p = period(a, asof)
    if not p or p[2] != "now":
        return None
    D = p[0]
    v = None
    sq = sorted(pathlib.Path(src).glob("*.sqlite"))
    if sq:
        v = _sqlite_value(sq[0], D)
    else:
        v = _xlsx_value(src, D, db)
    if v is None:
        return None
    return "number", money_round(v), "i-inv-value", f"D={D}"
