"""v19 (13/11/2026): LO / HAN DUNG tren pos.sqlite (bang lo_hang + chi_tiet_don_lo + tra_hang + phieu_nhap).
Rulebook: "Hang het han trong N ngay toi" = lo con ton co han dung tu D den het D+N; tien von = phan con ton x gia nhap
cua chinh lo (lo_hang.DonGiaNhap, don vi co ban). "Lo gan het han nhat cua mot thuoc" = trong cac lo con ton chua qua han
tai hom nay, lo co han som nhat. Liet ke hang theo han dung: han som nhat cua mat hang truoc, cung han theo ma.
Ton lo het ngay D = SLNhapQuyDoi (phieu nhap <= D) - sum(SLQuyDoi) dong ban (don khong huy, lap <= D) + SLTraQuyDoi (tra <= D).
Tu kiem: tong ton lo theo mat hang phai = the_kho.TonCuoi, lech -> bo.
Kind: k19-lot-nearest (date), k19-lot-value (number), k19-lot-items (list), k19-lot-nitems (number), k19-lot-nlots (number).
Train biz_123 (tools/s132_lot_proto.py): 6/6. Tat: DATAMATE_V19=0.
"""
from __future__ import annotations
import collections, datetime as dt, os, pathlib, re, sqlite3, unicodedata

V19_OFF = os.environ.get("DATAMATE_V19", "1") == "0"


def _A(s):
    s = str(s or "").replace("đ", "d").replace("Đ", "D")
    s = "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s/%.,+-]", " ", s)).strip()


_EXP = re.compile(r"\b(?:het han|han dung|hsd|can date|date|han su dung)\b")
_BAD = re.compile(r"\b(?:nhap (?:ve|them|hang)|ban duoc|doanh thu|dthu|loi|lai|khach|nhan vien|tra hang|huy|thang \d|qua han|da het han)\b")


def _d(dd, mm, yy):
    try:
        return dt.date(int(yy), int(mm), int(dd))
    except ValueError:
        return None


def _window(f, D):
    ds = [(_d(*m), m) for m in re.findall(r"\b(\d{1,2})/(\d{1,2})/(20\d\d)\b", f)]
    m = re.search(r"\b(?:trong|vong|toi|trong vong)?\s*(\d{1,3}) ngay (?:toi|nua|sap toi|ke tiep)\b", f)
    rng = re.search(r"\b(\d{1,2})/(\d{1,2})/(20\d\d)\s+(?:toi|den)\s+(?:het\s+)?(?:ngay\s+)?(\d{1,2})/(\d{1,2})/(20\d\d)\b", f)
    if rng:
        a, b = _d(*rng.groups()[:3]), _d(*rng.groups()[3:])
        if not a or not b or a != D or b < a:
            return None
        if m and (D + dt.timedelta(days=int(m[1]))) != b:
            return None
        return a, b
    if m:
        if any(x for x, _ in ds if x and x != D):
            return None
        return D, D + dt.timedelta(days=int(m[1]))
    return None


def _src(db):
    import imports as I
    s = I._src_dir(db)
    if not s:
        return None
    sq = sorted(pathlib.Path(s).glob("*.sqlite"))
    return sq[0] if sq else None


def _lots(con, D):
    tabs = {r[0] for r in con.execute("select name from sqlite_master where type='table'")}
    if not {"lo_hang", "chi_tiet_don_lo", "don_hang", "phieu_nhap", "san_pham", "the_kho"} <= tabs:
        return None
    Ds = D.isoformat(); end = Ds + " 99"
    pdate = {r[0]: str(r[1] or "")[:10] for r in con.execute("select MaPhieuNhap, NgayNhapKho from phieu_nhap")}
    lots = {}
    for sp, lo, pn, hsd, sl, gia in con.execute("select MaHangHoa, MaLo, MaPhieuNhap, HanSuDung, SLNhapQuyDoi, DonGiaNhap from lo_hang"):
        pd_ = pdate.get(pn)
        if not pd_ or not hsd:
            continue
        if pd_ <= Ds:
            lots[lo] = [sp, str(hsd)[:10], float(sl or 0), float(gia or 0), float(sl or 0)]
    st = {}; tg = {}
    for mhd, t, s in con.execute("select MaHoaDon, ThoiGianLap, TinhTrang from don_hang"):
        tg[mhd] = str(t or "9999"); st[mhd] = s
    ret = {}
    if "tra_hang" in tabs:
        for mhd, t in con.execute("select MaHoaDon, NgayGioTra from tra_hang"):
            ret[mhd] = min(ret.get(mhd, "9999"), str(t or "9999"))
    for mhd, lo, sl, tra in con.execute("select MaHoaDon, MaLo, SLQuyDoi, SLTraQuyDoi from chi_tiet_don_lo"):
        if lo not in lots or tg.get(mhd, "9999") > end or st.get(mhd) == "cancelled":
            continue
        lots[lo][4] -= float(sl or 0)
        if tra and ret.get(mhd, "9999") <= end:
            lots[lo][4] += float(tra)
    # tu kiem voi the kho
    tk = {}
    for sp, t, ton in con.execute("select MaHangHoa, NgayGioPhatSinh, TonCuoi from the_kho order by NgayGioPhatSinh, rowid"):
        if str(t or "")[:10] <= Ds:
            tk[sp] = float(ton or 0)
    agg = collections.Counter()
    for v in lots.values():
        if v[4] < -1e-9:
            return None
        agg[v[0]] += v[4]
    for sp in set(agg) | set(tk):
        if abs(agg.get(sp, 0) - tk.get(sp, 0)) > 1e-6:
            return None
    return lots


def _product(f, names):
    hits = []
    for sp, n in names.items():
        an = _A(n)
        if an and re.search(r"(?:^|\s)" + re.escape(an) + r"(?:\s|$|[?.,])", f):
            hits.append((len(an), sp))
    if not hits:
        return None
    hits.sort(reverse=True)
    if len(hits) > 1 and hits[0][0] == hits[1][0]:
        return None
    return hits[0][1]


def _oos(f, as_of, db):
    """Mat hang het hang cuoi ngay D (rulebook): ton kho het ngay D = 0 (the_kho.TonCuoi dong cuoi <= D). Chi pos.sqlite."""
    if not re.search(r"\b(?:het hang|chay hang|dut hang)\b", f) or _EXP.search(f):
        return None
    if not re.search(r"\b(?:may|bao nhieu|bao nhiu|bnhiu|bn|so)\s+(?:mat hang|san pham|sp|mon)\b", f):
        return None
    if re.search(r"\b(?:nhom|ban duoc|doanh thu|nhap|thang|tuan|khach|lan|bao nhieu ngay|may ngay)\b", f):
        return None
    D = dt.date.fromisoformat(as_of[:10])
    ds = re.findall(r"\b(\d{1,2})/(\d{1,2})/(20\d\d)\b", f)
    if ds:
        if len(ds) != 1 or _d(*ds[0]) != D:
            return None
    elif not re.search(r"\bhom nay\b|\bhnay\b|\bhien (?:tai|gio)\b|\bbay gio\b", f):
        return None
    p = _src(db)
    if not p:
        return None
    con = sqlite3.connect(f"file:{p}?mode=ro", uri=True)
    try:
        tabs = {r[0] for r in con.execute("select name from sqlite_master where type='table'")}
        if not {"the_kho", "san_pham"} <= tabs:
            return None
        Ds = D.isoformat(); last = {}
        for sp, t, ton in con.execute("select MaHangHoa, NgayGioPhatSinh, TonCuoi from the_kho order by NgayGioPhatSinh, rowid"):
            if t is not None and str(t)[:10] <= Ds:
                last[sp] = float(ton or 0)
        if not last:
            return None
    finally:
        con.close()
    n = sum(1 for v in last.values() if abs(v) < 1e-9)
    return "number", n, "k19-oos", f"D={Ds} sp={len(last)}"


def build_v19(question, as_of, db):
    if V19_OFF:
        return None
    f = _A(question)
    r = _oos(f, as_of, db)
    if r:
        return r
    if not _EXP.search(f) or _BAD.search(f):
        return None
    p = _src(db)
    if not p:
        return None
    D = dt.date.fromisoformat(as_of[:10])
    m = re.search(r"\b(?:tinh (?:den|toi|tai)|den|toi|tai|theo ton kho)\s+(?:het\s+|cuoi\s+)?ngay (\d{1,2})/(\d{1,2})/(20\d\d)\b", f)
    if m and _d(*m.groups()) != D:
        return None
    con = sqlite3.connect(f"file:{p}?mode=ro", uri=True)
    try:
        lots = _lots(con, D)
        if lots is None:
            return None
        names = {r[0]: r[1] for r in con.execute("select MaHangHoa, TenGoi from san_pham")}
    finally:
        con.close()
    Ds = D.isoformat()
    # 1) lo gan het han nhat cua 1 thuoc -> date
    if re.search(r"\b(?:gan het han|can date|sap het han|het han som|gan date) (?:nhat|nhut)\b", f) and re.search(r"\blo\b", f):
        sp = _product(f, names)
        if not sp:
            return None
        c = sorted(v[1] for v in lots.values() if v[0] == sp and v[4] > 0 and v[1] >= Ds)
        if not c:
            return None
        return "date", c[0], "k19-lot-nearest", f"sp={sp} n={len(c)}"
    w = _window(f, D)
    if not w:
        return None
    a, b = w
    ws = [(lo, v) for lo, v in lots.items() if v[4] > 0 and a.isoformat() <= v[1] <= b.isoformat()]
    tag = f"{a}..{b} lots={len(ws)}"
    if re.search(r"\b(?:tien von|von)\b", f):
        from v11util import money_round
        return "number", money_round(sum(v[4] * v[3] for lo, v in ws)), "k19-lot-value", tag
    if re.search(r"\b(?:may|bao nhieu|bao nhiu|bnhiu|bn|so)\s+lo\b", f):
        return "number", len(ws), "k19-lot-nlots", tag
    best = {}
    for lo, v in ws:
        best[v[0]] = min(best.get(v[0], "9999"), v[1])
    order = [sp for sp, h in sorted(best.items(), key=lambda x: (x[1], x[0]))]
    if re.search(r"\b(?:may|bao nhieu|bao nhiu|bnhiu|bn|so)\s+(?:mat hang|san pham|sp|loai|mon)\b", f):
        return "number", len(order), "k19-lot-nitems", tag
    if re.search(r"\b(?:hang nao|sp nao|san pham nao|mat hang nao|thuoc nao|ke|liet ke|nhung|cac sp|cac san pham|cac mat hang|danh sach)\b", f):
        if not order:
            return None
        return "list", [names[sp] for sp in order], "k19-lot-items", tag
    return None
