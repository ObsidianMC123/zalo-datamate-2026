"""v11 (02/11/2026): SO SUA XE (vd dev_012) - doc thang file goc (Ngay|Xe|Lam gi|Tho|Tien|Ghi chu + DanhSachTho).
Luat theo rulebook public muc 6 "Sua xe":
  - moi dong = 1 luot xe = 1 phieu, KE CA phieu bao hanh; phieu bao hanh = ghi chu co "bao hanh" (Tien 0)
  - TB 1 phieu chia cho so phieu CO THU TIEN; ti le bao hanh = so phieu bao hanh / so phieu co thu tien
  - viec trong o Lam gi: phieu bao hanh KHONG tinh la luot lam viec do; "sua dien" khong gom bong den, ac quy
  - so chiec xe = so bien so khac nhau (ke ca xe chi toi bao hanh); xe khach quen = >=2 phieu co thu tien
  - tho cham chi nhat = nhieu ngay lam viec nhat; tho lam nhieu nhat = so luot xe
  - hoa hong = % (DanhSachTho) x tong Tien cac phieu tho lam trong thang
Khong co cau train cung loai -> kind r-* (chi mo o ban v11b).
"""
from __future__ import annotations
import calendar, datetime as dt, functools, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "datamate"))
from solver import number, date as pdate  # noqa: E402
from v11util import A, period, money_round, r2  # noqa: E402

PL = re.compile(r"(\d{2}[A-Z]{1,2}\d?-\d{3}\.\d{2}|\d{2}[A-Z]{1,2}\d?-\d{4,5})\s*$")
MODEL = {"vision 110": "vision", "vision": "vision", "ab": "air blade", "air blade": "air blade", "airblade": "air blade",
         "alpha": "wave alpha", "wave alpha": "wave alpha", "wave \u03b1": "wave alpha", "wave a": "wave alpha",
         "lead": "lead", "sirius": "sirius", "sirius fi": "sirius", "exciter": "exciter", "ex": "exciter",
         "future": "future", "future 125": "future", "rsx": "wave rsx", "wave rsx": "wave rsx",
         "sh mode": "sh mode", "shmode": "sh mode", "vario": "vario", "vario 125": "vario", "janus": "janus",
         "grande": "grande", "winner": "winner", "winner x": "winner"}
# cach goi trong cau hoi -> khoa dong xe
QMODEL = [(r"\bair ?blade\b|\bab\b", "air blade"), (r"\bwave alpha\b|\bwave a\b|\balpha\b", "wave alpha"),
          (r"\bwave rsx\b|\brsx\b", "wave rsx"), (r"\bsh ?mode\b", "sh mode"), (r"\bvision\b", "vision"),
          (r"\blead\b", "lead"), (r"\bsirius\b", "sirius"), (r"\bexciter\b", "exciter"), (r"\bfuture\b", "future"),
          (r"\bvario\b", "vario"), (r"\bjanus\b", "janus"), (r"\bgrande\b", "grande"), (r"\bwinner\b", "winner")]
PREFIX = {"a", "anh", "chi", "c", "em", "e", "co", "chu", "bac", "ong", "ba"}


def _hdr(vals, names):
    for i, v in enumerate(vals):
        if A(v) in names:
            return i
    return None


@functools.lru_cache(maxsize=8)
def load(src_dir):
    from openpyxl import load_workbook
    d = pathlib.Path(src_dir)
    T, staff, bad = [], {}, 0
    for f in sorted(d.glob("*.xlsx")):
        try:
            wb = load_workbook(f, read_only=True, data_only=True)
        except Exception:
            continue
        try:
            for ws in wb:
                rows = ws.iter_rows(values_only=True)
                hdr = None
                for ix, row in enumerate(rows):
                    if ix >= 8:
                        break
                    vals = [str(x).strip() if x is not None else "" for x in row]
                    if _hdr(vals, ("ho ten",)) is not None and _hdr(vals, ("hoa hong (%)", "hoa hong %", "hoa hong")) is not None:
                        hdr = ("staff", vals); break
                    if all(_hdr(vals, n) is not None for n in (("ngay",), ("xe",), ("lam gi",), ("tho",), ("tien",))):
                        hdr = ("t", vals); break
                if not hdr:
                    continue
                kind, vals = hdr
                if kind == "staff":
                    ci, cp = _hdr(vals, ("ho ten",)), _hdr(vals, ("hoa hong (%)", "hoa hong %", "hoa hong"))
                    for row in rows:
                        row = tuple(row) + (None,) * len(vals)
                        if row[ci]:
                            staff[str(row[ci]).strip()] = float(number(row[cp])) if row[cp] is not None else None
                    continue
                cd, cx, cj, cw, cm = (_hdr(vals, (n,)) for n in ("ngay", "xe", "lam gi", "tho", "tien"))
                cn = _hdr(vals, ("ghi chu",))
                for row in rows:
                    row = tuple(row) + (None,) * len(vals)
                    if row[cx] is None and row[cw] is None:
                        continue
                    day = pdate(row[cd]) if row[cd] is not None else None
                    m = PL.search(str(row[cx] or "").strip())
                    if day is None or not m or row[cw] in (None, ""):
                        bad += 1; continue
                    raw_model = str(row[cx]).strip()[:m.start()].strip()
                    mk = MODEL.get(raw_model.lower())
                    note = A(row[cn]) if cn is not None and row[cn] else ""
                    jobs = [A(j) for j in re.split(r"\s*[,+]\s*", str(row[cj] or "")) if j.strip()]
                    T.append(dict(day=day, plate=m.group(1), model=mk, raw_model=raw_model, jobs=jobs,
                                  w=str(row[cw]).strip(), money=float(number(row[cm])) if row[cm] not in (None, "") else 0.0,
                                  wr="bao hanh" in note))
        finally:
            wb.close()
    if not T or bad > 0.01 * len(T):
        return None
    return {"t": T, "staff": staff, "bad": bad}


def _wmap(data):
    by_last = {}
    for n in data["staff"]:
        by_last.setdefault(A(n).split()[-1], []).append(n)
    out = {}
    for t in data["t"]:
        w = t["w"]
        if w in out:
            continue
        toks = [x for x in re.split(r"[\s\.]+", A(w)) if x and x not in PREFIX]
        c = by_last.get(toks[-1], []) if toks else []
        out[w] = c[0] if len(c) == 1 else None
    return out


def _top(d, need_unique=True):
    r = sorted(d.items(), key=lambda kv: (-kv[1], kv[0]))
    if not r or (need_unique and len(r) > 1 and r[0][1] == r[1][1]):
        return None
    return r[0][0]


WD = {"hai": 0, "2": 0, "ba": 1, "3": 1, "tu": 2, "4": 2, "nam": 3, "5": 3, "sau": 4, "6": 4, "bay": 5, "7": 5}


def build_repair(question, as_of, db, canon, fix):
    import imports as I
    src = I._src_dir(db)
    if not src:
        return None
    data = load(str(src))
    if not data:
        return None
    a = A(question)
    asof = dt.date.fromisoformat(as_of[:10])
    if re.search(r"\b(?:so voi|so thang|tang|giam|nam ngoai|cung ky|doanh thu|dthu)\b", a) and not re.search(r"\btho\b", a):
        return None
    p = period(a, asof)
    if not p:
        return None
    s0, e0, pk = p
    if pk == "now":
        return None
    days = [t["day"] for t in data["t"]]
    if s0 < min(days) or s0 > max(days):
        return None
    T = [t for t in data["t"] if s0 <= t["day"] <= e0]
    if not T:
        return None
    wm = _wmap(data)
    if any(v is None for v in wm.values()):
        return None
    named = [n for n in data["staff"] if re.search(r"\b" + re.escape(A(n)) + r"\b", a)]
    if len(named) > 1:
        return None
    X = named[0] if named else None
    ask = re.search(r"\b(?:bao nhieu|bnhiu|bn|may|mi|nhieu|nhiu|nhieu)\b", a)
    det = f"{s0}..{e0}"
    paid = [t for t in T if not t["wr"]]
    wr = [t for t in T if t["wr"]]

    def per_worker(key):
        d = {}
        for t in T:
            fn = wm[t["w"]]
            d[fn] = d.get(fn, 0) + key(t)
        return d

    one_month = s0.day == 1 and s0.month == e0.month and s0.year == e0.year
    # ---------- tho cu the
    if X:
        if re.search(r"\b(?:hoa hong|hue hong)\b", a):
            pct = data["staff"].get(X)
            if pct is None or not one_month:
                return None
            return "number", money_round(per_worker(lambda t: t["money"]).get(X, 0) * pct / 100.0), "r-worker-comm", det
        if re.search(r"\b(?:luot xe|nuot xe|luot|phieu|xe)\b", a) and ask and not re.search(r"\btien\b", a):
            return "number", per_worker(lambda t: 1).get(X, 0), "r-worker-tickets", det
        if re.search(r"\b(?:tien|doanh thu|dthu)\b", a) and ask:
            return "number", money_round(per_worker(lambda t: t["money"]).get(X, 0)), "r-worker-money", det
        return None
    # ---------- bang hoa hong
    if re.search(r"\b(?:hoa hong|hue hong)\b", a) and re.search(r"\b(?:bang|tung tho|moi tho|cac tho|xep)\b", a):
        if not one_month or any(data["staff"].get(k) is None for k in data["staff"]):
            return None
        mon = per_worker(lambda t: t["money"])
        rows = sorted(([k, money_round(v * data["staff"][k] / 100.0)] for k, v in mon.items()), key=lambda r: (-r[1], r[0]))
        return "table", {"columns": ["tho", "hoa_hong"], "rows": rows}, "r-comm-table", det
    # ---------- tho nao ... nhat
    if re.search(r"\btho\b", a) and re.search(r"\b(?:nao|mo|ai)\b", a) and re.search(r"\bnhat\b", a):
        if re.search(r"\b(?:cham chi|nhiet tinh|sieng|cham nhat)\b", a):
            d = {}
            for fn in set(wm[t["w"]] for t in T):
                d[fn] = len({t["day"] for t in T if wm[t["w"]] == fn})
            r = _top(d)
            return ("string", r, "r-top-worker-days", det) if r else None
        if re.search(r"\b(?:hoa hong|hue hong)\b", a):
            if not one_month:
                return None
            r = _top({k: v * data["staff"][k] for k, v in per_worker(lambda t: t["money"]).items()})
            return ("string", r, "r-top-worker-comm", det) if r else None
        if re.search(r"\b(?:phieu|luot xe|luot|luot xe|nuot xe|lam nhieu)\b", a) and not re.search(r"\btien\b", a):
            r = _top(per_worker(lambda t: 1))
            return ("string", r, "r-top-worker-tickets", det) if r else None
        if re.search(r"\b(?:tien|doanh thu|dthu)\b", a):
            r = _top(per_worker(lambda t: t["money"]))
            return ("string", r, "r-top-worker-money", det) if r else None
        return None
    if re.search(r"\btho\b", a):
        return None
    # ---------- dong xe nao nhieu tien nhat
    if re.search(r"\bdong xe\b", a) and re.search(r"\b(?:nao|mo|gi)\b", a) and re.search(r"\bnhat\b", a):
        if any(t["model"] is None for t in T):
            return None
        if re.search(r"\btien\b|doanh thu|dthu", a):
            d = {}
            for t in T:
                d[t["model"]] = d.get(t["model"], 0) + t["money"]
        elif re.search(r"\b(?:luot|phieu|nhieu xe|lan)\b", a):
            d = {}
            for t in T:
                d[t["model"]] = d.get(t["model"], 0) + 1
        else:
            return None
        k = _top(d)
        if not k:
            return None
        names = {}
        for t in data["t"]:
            if t["model"] == k:
                names[t["raw_model"]] = names.get(t["raw_model"], 0) + 1
        return "string", max(names.items(), key=lambda kv: kv[1])[0], "r-top-model", det
    # ---------- trung binh moi ngay thu X
    m = re.search(r"\b(?:moi|cac|kac|1|mot)?\s*(?:ngay )?thu (hai|ba|tu|nam|sau|bay|[2-7])\b", a)
    if m and re.search(r"\b(?:trung binh|binh quan|tb)\b", a) and re.search(r"\b(?:luot|nuot|xe|phieu)\b", a):
        wd = WD[m.group(1)]
        n = sum(1 for i in range((e0 - s0).days + 1) if (s0 + dt.timedelta(days=i)).weekday() == wd)
        if not n:
            return None
        c = sum(1 for t in T if t["day"].weekday() == wd)
        return "number", r2(c / n), "r-weekday-avg", f"{det} n={n} c={c}"
    # ---------- so chiec xe khac nhau cua mot dong / xe den nhieu lan
    mm = re.search(r"\btu (\d+) lan tro len|\b(\d+) lan tro len", a)
    if mm and re.search(r"\bxe\b", a):
        k = int(mm.group(1) or mm.group(2))
        cnt = {}
        for t in paid:
            cnt[t["plate"]] = cnt.get(t["plate"], 0) + 1
        return "number", sum(1 for v in cnt.values() if v >= k), "r-repeat-cars", det
    if re.search(r"\bkhach quen\b", a) and re.search(r"\bxe\b", a):
        cnt = {}
        for t in paid:
            cnt[t["plate"]] = cnt.get(t["plate"], 0) + 1
        return "number", sum(1 for v in cnt.values() if v >= 2), "r-repeat-cars", det
    qm = [k for rx, k in QMODEL if re.search(rx, a)]
    if len(set(qm)) == 1 and re.search(r"\b(?:khac nhau|moi xe tinh mot lan|chiec xe|bao nhieu xe|may xe|bn chiec)\b", a):
        if any(t["model"] is None for t in T):
            return None
        return "number", len({t["plate"] for t in T if t["model"] == qm[0]}), "r-distinct-model", det
    if qm:
        return None
    # ---------- bao hanh
    if re.search(r"\bbao hanh\b", a):
        if re.search(r"%|phan tram|ti le|ty le|chiem", a):
            if not paid:
                return None
            return "percent", r2(100.0 * len(wr) / len(paid)), "r-warranty-pct", det
        if re.search(r"\b(?:binh quan|trung binh)\b", a):
            pass  # de nhanh TB phieu xu ly
        elif ask and re.search(r"\b(?:phieu|luot|nuot|xe|lan)\b", a):
            return "number", len(wr), "r-warranty-tickets", det
        else:
            return None
    # ---------- TB 1 phieu co thu tien
    if re.search(r"\b(?:binh quan|trung binh)\b", a) and re.search(r"\bphieu\b", a):
        if not paid:
            return None
        return "number", money_round(sum(t["money"] for t in paid) / len(paid)), "r-avg-paid", det
    # ---------- luot xe co lam mot viec
    JOB = None
    if re.search(r"\b(?:sua dien|lam dien)\b", a):
        JOB = ("r-job-dien", lambda j: j in ("sua dien", "lam dien"))
    elif re.search(r"\bva (?:ruot|xe|lop)\b|\bva\b", a):
        JOB = ("r-job-va", lambda j: j == "va" or j.startswith("va "))
    elif re.search(r"\b(?:dau lap|nhot lap|lap)\b", a):
        JOB = ("r-job-lap", lambda j: j == "lap" or j.endswith(" lap") or j == "nhot lap")
    if JOB:
        if not (ask and re.search(r"\b(?:luot|nuot|phieu|xe)\b", a)):
            return None
        return "number", sum(1 for t in paid if any(JOB[1](j) for j in t["jobs"])), JOB[0], det
    # ---------- dem phieu / luot xe
    if ask and re.search(r"\b(?:phieu sua|phieu|luot xe|nuot xe)\b", a) and not re.search(r"\b(?:tien|binh quan|trung binh)\b", a):
        rest = re.sub(r"\b(?:thang|th|t|quy)\s*\d{1,2}(?:\s*[/\- ]\s*\d{2,4})?\b|\bthang (?:nay|ni)\b", " ", a)
        extra = set(rest.split()) - set("cua hang tiem shop len bao nhieu bnhiu bn may mi phieu sua xe luot nuot dem duoc "
                                        "co tong cong tat ca trong thang nay ni nhan ru rua vay z a nhi he ha nha".split())
        if extra:
            return None
        return "number", len(T), "r-tickets", det
    return None
