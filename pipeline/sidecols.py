"""v9 (02/11/2026): doc THEM cot phu tu file goc ma Store khong giu: GIO tao don (-> ca sang/chieu) va MA NHAN VIEN.

Khong sua solver.py. Quet moi file .xlsx/.csv/.sqlite cua biz:
  - cot ma don  = cot co >=80% gia tri (str) trung voi orders.id trong DB chuan hoa
  - cot gio     = cot co >=80% gia tri la gio trong ngay (datetime co gio != 00:00:00, time, "HH:MM[:SS]")
  - cot nhan vien = ten cot chua "nv"/"nhan vien"/"thu ngan"/"nguoi ban", gia tri ngan
Ket qua cache: <cache>/<biz>.side.json  {"minute": {oid: phut_trong_ngay}, "emp": {oid: ma}}
"""
from __future__ import annotations
import datetime as dt, json, os, pathlib, re, sqlite3, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "datamate"))
from solver import from_excel, read_csv, norm  # noqa: E402

_MEM: dict = {}
_HM = re.compile(r"^\s*(\d{1,2}):(\d{2})(?::(\d{2}))?\s*$")
_DTS = re.compile(r"\b(\d{1,2}):(\d{2})(?::\d{2})?\b")
EMP_RX = re.compile(r"(?:^|\b)(?:ma )?(?:nv|nhan vien|thu ngan|nguoi ban|nv ban|ma nv ban|staff|cashier)(?:\b|$)")


def _minute(v):
    if isinstance(v, dt.datetime):
        if v.hour == 0 and v.minute == 0 and v.second == 0:
            return None
        return v.hour * 60 + v.minute
    if isinstance(v, dt.time):
        return v.hour * 60 + v.minute
    if isinstance(v, float) and 0 < v < 1:  # excel time fraction
        m = int(round(v * 1440))
        return m if 0 < m < 1440 else None
    if isinstance(v, str):
        m = _HM.match(v) or (_DTS.search(v) if len(v) <= 25 else None)
        if m:
            h, mi = int(m.group(1)), int(m.group(2))
            if h < 24 and mi < 60 and (h or mi):
                return h * 60 + mi
    return None


def _rows_of(path: pathlib.Path):
    suf = path.suffix.lower()
    if suf == ".xlsx":
        yield from from_excel(path)
    elif suf == ".csv":
        yield from read_csv(path)
    elif suf in (".sqlite", ".db"):
        con = sqlite3.connect(str(path))  # chi SELECT
        try:
            for (t,) in con.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall():
                cur = con.execute(f"SELECT * FROM [{t}]")
                cols = [d[0] for d in cur.description]
                for r in cur:
                    yield dict(zip(cols, r), _source_sheet=t)
        finally:
            con.close()


def _hname(k):
    return norm(re.sub(r"([a-z])([A-Z])", r"\1 \2", str(k)))


def _scan_group(rows, ids, minute, emp):
    """rows = iterator cac dong CUNG 1 sheet/bang. ids = {ma_don_goc: ma_don_db}."""
    head = []
    for r in rows:
        head.append(r)
        if len(head) >= 400:
            break
    if not head:
        return
    keys = []
    for r in head:
        for k in r:
            if k not in keys and k != "_source_sheet":
                keys.append(k)
    def rate(k, f):
        vals = [r.get(k) for r in head if r.get(k) not in (None, "")]
        if len(vals) < 5:
            return 0.0
        return sum(1 for v in vals if f(v)) / len(vals)
    okeys = [k for k in keys if rate(k, lambda v: str(v).strip() in ids) >= 0.8]
    if not okeys:
        return
    tkeys = [k for k in keys if k not in okeys and rate(k, lambda v: _minute(v) is not None) >= 0.8]
    # cot gio giao/tra/thanh toan/thu khong phai gio tao don -> bo; uu tien ten co "gio"/"tao"/"lap"/"time"
    tkeys = [k for k in tkeys if not re.search(r"giao|tra|thanh toan|\bthu\b|cap nhat|update|ship|hen|phat sinh", _hname(k))]
    def trank(k):  # rulebook: ca theo GIO TAO DON -> uu tien "tao"/"lap"
        h = _hname(k)
        return 0 if re.search(r"\b(?:tao|lap)\b", h) else 1 if re.search(r"\bgio\b", h) else 2 if re.search(
            r"\b(?:time|thoi gian)\b", h) else 3
    tkeys.sort(key=trank)
    ekeys = [k for k in keys if k not in okeys and EMP_RX.search(_hname(k))
             and rate(k, lambda v: isinstance(v, str) and 0 < len(v.strip()) <= 40) >= 0.9]
    if not tkeys and not ekeys:
        return
    ok, tk, ek = okeys[0], (tkeys[0] if tkeys else None), (ekeys[0] if ekeys else None)
    rk = trank(tk) if tk is not None else 9
    def take(r):
        oid = r.get(ok)
        if oid in (None, ""):
            return
        oid = ids.get(str(oid).strip())
        if oid is None:
            return
        if tk is not None:
            m = _minute(r.get(tk))
            if m is not None and (oid not in minute or (rk, m) < minute[oid]):
                minute[oid] = (rk, m)
        if ek is not None:
            e = r.get(ek)
            if isinstance(e, str) and e.strip() and oid not in emp:
                emp[oid] = e.strip()
    for r in head:
        take(r)
    for r in rows:
        take(r)


def _scan_file(path, ids):
    import itertools
    minute, emp = {}, {}
    for _, grp in itertools.groupby(_rows_of(path), key=lambda r: r.get("_source_sheet")):
        _scan_group(grp, ids, minute, emp)
    return minute, emp



SKU_RX = re.compile(r"^(?:ma (?:hang|sku|hh|hang hoa|san pham|thuoc|vach)|sku|ma hang hoa|id sp|ma)$")
NAME_RX = re.compile(r"^(?:ten (?:hang|san pham|goi|thuoc|hang hoa|sp)|ten goi|san pham|hang hoa)$")
ACT_RX = re.compile(r"hoat chat|thanh phan")
RX_RX = re.compile(r"ke don|ban theo don|theo don|can don")


def _rows_cat(path: pathlib.Path):
    """Doc danh muc: xlsx tu tim dong header co cot ma hang (from_excel can >=4 cot nen bo sot file 3 cot)."""
    if path.suffix.lower() != ".xlsx":
        yield from _rows_of(path)
        return
    from openpyxl import load_workbook
    wb = load_workbook(path, read_only=True, data_only=True)
    try:
        for ws in wb:
            it = ws.iter_rows(values_only=True)
            header = None
            for ix, row in enumerate(it):
                if ix >= 12:
                    break
                vals = [str(x).strip() if x is not None else "" for x in row]
                if sum(bool(v) for v in vals) >= 2 and any(SKU_RX.match(_hname(v)) for v in vals if v):
                    header = vals
                    break
            if header is None:
                continue
            for row in it:
                if not any(x is not None for x in row):
                    continue
                yield {"_source_sheet": ws.title, **{k: v for k, v in zip(header, row) if k}}
    finally:
        wb.close()


def name_key(x):
    """Khoa so ten hang: bo dau, thuong, bo moi ky tu khong phai chu/so ('100 ml' == '100ml')."""
    return re.sub(r"[^a-z0-9]", "", norm(str(x or "")))


def _truthy(v):
    if v is None:
        return None
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return bool(v)
    s = norm(str(v)).strip()
    if s in ("1", "x", "co", "yes", "true", "y", "ke don", "thuoc ke don", "rx", "co ke don", "can don"):
        return True
    if s in ("0", "", "khong", "no", "false", "n", "khong ke don", "otc", "-"):
        return False
    return None


def drugs(db, src):
    """Thuoc: {'sku': {sku: [hoat_chat, ke_don]}, 'name': {ten: [hoat_chat, ke_don]}} doc tu danh muc thuoc."""
    if not src:
        return {"sku": {}, "name": {}}
    try:
        f = db.execute("PRAGMA database_list").fetchone()[2]
    except Exception:
        f = None
    key = "drug|" + os.path.normcase(str(f or src))
    if key in _MEM:
        return _MEM[key]
    cp = pathlib.Path(f).with_suffix(".drug.json") if f else None
    if cp and cp.exists():
        try:
            _MEM[key] = json.loads(cp.read_text(encoding="utf-8"))
            return _MEM[key]
        except Exception:
            pass
    import itertools
    attrs, names = {}, {}
    d = pathlib.Path(src[0]) / "data" / src[1]
    for p in sorted(d.iterdir()) if d.exists() else []:
        if p.suffix.lower() not in (".xlsx", ".csv", ".sqlite", ".db"):
            continue
        # file ban hang lon -> bo qua (chi doc danh muc): header phai co cot sku
        try:
            for _, grp in itertools.groupby(_rows_cat(p), key=lambda r: r.get("_source_sheet")):
                first = next(grp, None)
                if first is None:
                    continue
                hk = {k: _hname(k) for k in first if k != "_source_sheet"}
                sk = [k for k, h in hk.items() if SKU_RX.match(h)]
                if not sk:
                    continue
                sk = sk[0]
                ak = next((k for k, h in hk.items() if ACT_RX.search(h)), None)
                rk = next((k for k, h in hk.items() if RX_RX.search(h)), None)
                nk = next((k for k, h in hk.items() if NAME_RX.match(h)), None)
                if not (ak or rk or nk):
                    continue
                n = 0
                for r in itertools.chain([first], grp):
                    n += 1
                    if n > 20000:
                        break
                    s = r.get(sk)
                    if s in (None, ""):
                        continue
                    s = str(s).strip()
                    if ak or rk:
                        a = attrs.setdefault(s, [None, None])
                        if ak and r.get(ak) not in (None, ""):
                            a[0] = str(r.get(ak)).strip()
                        if rk:
                            t = _truthy(r.get(rk))
                            if t is not None:
                                a[1] = t
                    if nk and r.get(nk) not in (None, ""):
                        names.setdefault(s, str(r.get(nk)).strip())
        except Exception:
            continue
    res = {"sku": {k: v for k, v in attrs.items() if v[1] is not None or v[0]}, "name": {}}
    for s, v in res["sku"].items():
        if s in names:
            res["name"][name_key(names[s])] = v
    if cp:
        try:
            cp.write_text(json.dumps(res, ensure_ascii=False), encoding="utf-8")
        except Exception:
            pass
    _MEM[key] = res
    return res


def side(db, src):
    """src = (split_dir, biz). Tra dict {'minute':{}, 'emp':{}} (co the rong)."""
    if not src:
        return {"minute": {}, "emp": {}}
    try:
        f = db.execute("PRAGMA database_list").fetchone()[2]
    except Exception:
        f = None
    key = os.path.normcase(str(f or src))
    if key in _MEM:
        return _MEM[key]
    cp = pathlib.Path(f).with_suffix(".side.json") if f else None
    if cp and cp.exists():
        try:
            _MEM[key] = json.loads(cp.read_text(encoding="utf-8"))
            return _MEM[key]
        except Exception:
            pass
    ids = {}
    for (i,) in db.execute("SELECT id FROM orders"):
        ids[i] = i
        if "|" in i:  # sqlite_support gan tien to "<biz>|" vao ma don
            ids.setdefault(i.rsplit("|", 1)[1], i)
    res = {"minute": {}, "emp": {}}
    d = pathlib.Path(src[0]) / "data" / src[1]
    for p in sorted(d.iterdir()) if d.exists() else []:
        try:
            mi, em = _scan_file(p, ids)
        except Exception:
            continue
        for k, v in mi.items():
            if k not in res["minute"] or v < res["minute"][k]:
                res["minute"][k] = v
        for k, v in em.items():
            res["emp"].setdefault(k, v)
    res["minute"] = {k: v[1] for k, v in res["minute"].items()}
    if cp:
        try:
            cp.write_text(json.dumps(res), encoding="utf-8")
        except Exception:
            pass
    _MEM[key] = res
    return res
