"""v11 (02/11/2026): CUA HANG DIEN THOAI (vd dev_014) - doc thang so tay: SoBanHang (Ghi tat + sheet thang),
ThuMayCu, SoNo (So no / Tra gop / Bao hanh). Luat: rulebook public muc 6 "Cua hang dien thoai" + muc 1/4.
Kind p-*: chi mo o ban v11b (train khong co cau cung loai).
"""
from __future__ import annotations
import calendar, datetime as dt, functools, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "datamate"))
from solver import date as pdate  # noqa: E402
from v11util import A, period, money_round, r2  # noqa: E402


def vnd(v):
    if v is None or v == "":
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).lower().replace("\u0111", "").replace("vnd", "").replace(" ", "").strip()
    m = re.fullmatch(r"(\d+)tr(\d{1,3})", s)
    if m:
        return int(m.group(1)) * 1e6 + int(m.group(2)) * 10 ** (6 - len(m.group(2)))
    m = re.fullmatch(r"(\d+(?:[.,]\d+)?)tr", s)
    if m:
        return round(float(m.group(1).replace(",", ".")) * 1e6)
    m = re.fullmatch(r"(\d+(?:[.,]\d+)?)k", s)
    if m:
        return round(float(m.group(1).replace(",", ".")) * 1e3)
    m = re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+|\d+", s)
    if m:
        return float(re.sub(r"[.,]", "", s))
    return "BAD"


def _rows(ws):
    rows = list(ws.iter_rows(values_only=True))
    for i, r in enumerate(rows[:6]):
        h = [A(x) for x in r]
        if "stt" in h or "ngay nhan" in h or ("ngay" in h and "gia thu" in h) or ("ngay" in h and "no" in h):
            return h, rows[i + 1:]
    return None, []


@functools.lru_cache(maxsize=4)
def load(src_dir):
    from openpyxl import load_workbook
    d = pathlib.Path(src_dir)
    fb, fm, fn = d / "SoBanHang.xlsx", d / "ThuMayCu.xlsx", d / "SoNo.xlsx"
    if not fb.exists():
        return None
    short, orders, bad = {}, {}, 0
    wb = load_workbook(fb, read_only=True, data_only=True)
    for ws in wb:
        if A(ws.title).startswith("ghi tat"):
            for r in list(ws.iter_rows(values_only=True))[1:]:
                if r and r[0]:
                    short[A(r[0])] = (str(r[1]).strip(), A(r[2]))
            continue
        h, rows = _rows(ws)
        if not h or "stt" not in h:
            continue
        ix = {k: h.index(k) for k in ("ngay", "stt", "khach", "hang", "imei", "sl", "gia", "thanh tien", "bot", "khach tra", "ghi chu", "thu may cu") if k in h}
        if len(ix) < 10:
            return None
        seen = set()
        last = None
        OL = [ix[k] for k in ("ngay", "stt", "khach", "bot", "khach tra", "ghi chu", "thu may cu") if k in ix]
        for r in rows:
            r = list(tuple(r) + (None,) * 14)
            if r[ix["stt"]] is None:
                if r[ix["hang"]] in (None, "") or last is None:
                    last = None if r[ix["hang"]] in (None, "") else last
                    continue
                for i in OL:  # o trong o dong sau cua cung nhom = giong dong dau (rulebook muc 8)
                    if r[i] in (None, ""):
                        r[i] = last[i]
            else:
                last = r
            r = tuple(r)
            key = tuple(str(x) for x in r[:len(h)])
            if key in seen:
                continue  # 2 dong giong het cua cung 1 don = loi xuat file
            seen.add(key)
            try:
                stt = int(r[ix["stt"]])
            except Exception:
                bad += 1; continue
            day = pdate(r[ix["ngay"]])
            sl = vnd(r[ix["sl"]]); am = vnd(r[ix["thanh tien"]])
            if day is None or sl in (None, "BAD") or am in (None, "BAD"):
                bad += 1; continue
            o = orders.setdefault(stt, dict(stt=stt, day=day, cust=str(r[ix["khach"]] or "").strip(), lines=[],
                                            bot=vnd(r[ix["bot"]]) or 0.0, pay=vnd(r[ix["khach tra"]]),
                                            note=A(r[ix["ghi chu"]]) if r[ix["ghi chu"]] else "",
                                            tcol=(vnd(r[ix["thu may cu"]]) or 0.0) if "thu may cu" in ix else None))
            nm = str(r[ix["hang"]] or "").strip()
            info = short.get(A(nm))
            imei = str(r[ix["imei"]] or "").strip()
            if info:
                full, loai = info
            else:
                full = nm
                loai = ("may cu" if re.search(r"\bcu\b", A(nm)) else "may moi") if imei else "phu kien"
            if (loai.startswith("may")) != bool(imei):
                bad += 1
            o["lines"].append(dict(name=nm, full=full, loai=loai, imei=[x.strip() for x in re.split(r"[/,;]", imei) if x.strip()],
                                   sl=sl, am=am))
            if r[ix["ghi chu"]]:
                o["note"] = A(r[ix["ghi chu"]])
    wb.close()
    for o in orders.values():
        o["ret"] = bool(re.search(r"tra lai|mang tra|tra hang|hoan hang", o["note"]))
        o["cancel"] = bool(re.search(r"\bhuy\b", o["note"]))
    trade = []
    if fm.exists():
        wb = load_workbook(fm, read_only=True, data_only=True)
        for ws in wb:
            h, rows = _rows(ws)
            if not h or "gia thu" not in h:
                continue
            cs = [i for i, x in enumerate(h) if x.startswith("tru vao")]
            for r in rows:
                r = tuple(r) + (None,) * 10
                if r[h.index("gia thu")] is None:
                    continue
                g = vnd(r[h.index("gia thu")])
                try:
                    stt = int(r[cs[0]])
                except Exception:
                    bad += 1; continue
                if g in (None, "BAD"):
                    bad += 1; continue
                trade.append(dict(stt=stt, gia=g, day=pdate(r[h.index("ngay")])))
        wb.close()
    has_tcol = any(o["tcol"] is not None for o in orders.values())
    if has_tcol:
        if trade:
            return None
        trade = [dict(stt=o["stt"], gia=o["tcol"], day=o["day"]) for o in orders.values() if o["tcol"]]
    trade_src = has_tcol or fm.exists()
    # kiem tra: Khach tra = tong Thanh tien - Bot - tien may cu (>= 99% don)
    tsum = {}
    for t in trade:
        tsum[t["stt"]] = tsum.get(t["stt"], 0) + t["gia"]
    mis = sum(1 for o in orders.values() if o["pay"] in (None, "BAD") or
              abs(sum(l["am"] for l in o["lines"]) - o["bot"] - tsum.get(o["stt"], 0) - o["pay"]) > 1)
    if __import__("os").environ.get("PHONE_DBG"):
        ex = [o for o in orders.values() if o["pay"] in (None, "BAD") or
              abs(sum(l["am"] for l in o["lines"]) - o["bot"] - tsum.get(o["stt"], 0) - o["pay"]) > 1][:10]
        print("DBG orders", len(orders), "mis", mis, "bad", bad, [(o["stt"], [l["am"] for l in o["lines"]], o["bot"], tsum.get(o["stt"]), o["pay"]) for o in ex])
    if not orders or mis > 0.01 * len(orders):
        return None
    inst, warr = [], []
    if fn.exists():
        wb = load_workbook(fn, read_only=True, data_only=True)
        for ws in wb:
            t = A(ws.title)
            h, rows = _rows(ws)
            if not h:
                continue
            if "gop" in t:
                cur = None
                for r in rows:
                    r = dict(zip(h, r))
                    if r.get("ngay") is not None:
                        gia, tt = vnd(r.get("gia")), vnd(r.get("tra truoc"))
                        try:
                            n, gp, hd = int(r.get("so ky")), vnd(r.get("gop/thang")), int(r.get("han gop ngay"))
                        except Exception:
                            bad += 1; cur = None; continue
                        cur = dict(day=pdate(r["ngay"]), stt=r.get("stt"), cust=str(r.get("khach") or "").strip(),
                                   phone=str(r.get("sdt") or "").strip(), gia=gia, tt=tt or 0.0, n=n, gop=gp, hd=hd, pays=[])
                        inst.append(cur)
                    if cur is not None and r.get("da gop") not in (None, ""):
                        pd_, pv = pdate(r.get("ngay gop")), vnd(r.get("da gop"))
                        if pd_ is None or pv in (None, "BAD"):
                            bad += 1; continue
                        cur["pays"].append((pd_, pv))
            elif "bao hanh" in t:
                for r in rows:
                    r = dict(zip(h, r))
                    if r.get("ngay nhan") is None:
                        continue
                    warr.append(dict(day=pdate(r["ngay nhan"]), may=str(r.get("may") or "").strip(),
                                     imei=str(r.get("imei") or "").strip()))
        wb.close()
    return {"orders": orders, "trade": trade, "inst": inst, "warr": warr, "bad": bad, "trade_src": trade_src,
            "inst_src": fn.exists(), "mis": mis}


def _due(c, i):
    y, m = c["day"].year, c["day"].month + i
    y += (m - 1) // 12; m = (m - 1) % 12 + 1
    return dt.date(y, m, min(c["hd"], calendar.monthrange(y, m)[1]))


def _amts(c):
    pr = c["gia"] - c["tt"]
    a = [c["gop"]] * c["n"]
    a[-1] = pr - c["gop"] * (c["n"] - 1)
    return a


def _state(c, D):
    paid = sum(v for d, v in c["pays"] if d <= D)
    rem = c["gia"] - c["tt"] - paid
    am = _amts(c)
    due_before = sum(am[i] for i in range(c["n"]) if _due(c, i + 1) < D)
    n_due_incl = sum(1 for i in range(c["n"]) if _due(c, i + 1) <= D)
    return rem, max(0.0, due_before - paid), n_due_incl


def build_phone(question, as_of, db, canon, fix):
    import imports as I
    src = I._src_dir(db)
    if not src or not (pathlib.Path(src) / "SoBanHang.xlsx").exists():
        return None
    data = load(str(src))
    if not data or data["bad"] > 5:
        return None
    a = A(question)
    asof = dt.date.fromisoformat(as_of[:10])
    O = data["orders"]
    # ================= TRA GOP
    if re.search(r"\b(?:tra gop|gop)\b", a) and re.search(r"\b(?:ky|tra gop|tien gop|qua han|cham gop|chua gop|hop dong)\b", a) \
            and not re.search(r"\bgop ca\b|\bgop het\b|\bgop tat ca\b|dong gop|gop mat", a):
        if not data["inst_src"] or not data["inst"] or any(c["day"] is None or c["gia"] in (None, "BAD") for c in data["inst"]):
            return None
        p = period(a, asof)
        if not p or p[2] != "now":
            return None
        D = p[0]
        C = [c for c in data["inst"] if c["day"] <= D]
        cust = [c for c in C if re.search(r"\b" + re.escape(A(c["cust"])) + r"\b", a)]
        names = {A(c["cust"]) for c in cust}
        if len(names) > 1:
            return None
        det = f"D={D} n={len(C)}"
        if cust:
            st = [_state(c, D) for c in cust]
            if re.search(r"\btoi han may ky\b|\bmay ky\b", a) and re.search(r"toi han|den han", a):
                if len(cust) != 1:
                    return None
                return "number", st[0][2], "p-inst-cust-due-n", det
            if re.search(r"con (?:thieu|lai|no)|chua gop", a) and re.search(r"ky chua toi han|ke ca|tinh ca", a):
                return "number", money_round(sum(max(0, s[0]) for s in st)), "p-inst-cust-rem", det
            return None
        st = [(c, _state(c, D)) for c in C]
        if re.search(r"ky chua toi han|ke ca cac ky|tinh ca ky", a) and re.search(r"chua (?:gop|tra|dong)|con lai", a):
            return "number", money_round(sum(max(0, s[0]) for c, s in st)), "p-inst-rem", det
        if re.search(r"qua han|cham gop", a):
            if re.search(r"\b(?:may|bao nhieu|bnhiu|mi|bn) (?:khach|nguoi|ngui)\b|\bkhach .*qua han\b.*\b(?:may|bao nhieu)\b", a) \
                    or re.search(r"\b(?:may|bao nhieu|bnhiu|mi|bn) (?:khach|nguoi|ngui)", a):
                ks = {(A(c["cust"]), c["phone"]) for c, s in st if s[1] > 0.5}
                return "number", len(ks), "p-inst-overdue-cust", det
            if re.search(r"\btien\b", a):
                return "number", money_round(sum(s[1] for c, s in st)), "p-inst-overdue-amt", det
        return None
    p = period(a, asof)
    if not p or p[2] == "now":
        return None
    s0, e0, pk = p
    dmin = min(o["day"] for o in O.values())
    if s0 < dmin:
        return None
    det = f"{s0}..{e0}"
    V = [o for o in O.values() if s0 <= o["day"] <= e0 and not o["ret"] and not o["cancel"]]
    if not V:
        return None
    vstt = {o["stt"] for o in V}
    # ================= BAO HANH
    if re.search(r"\bbao hanh\b", a):
        if not data["warr"]:
            return None
        W = [w for w in data["warr"] if w["day"] and s0 <= w["day"] <= e0]
        if any(w["day"] is None for w in data["warr"]):
            return None
        if re.search(r"may ban (?:ra )?(?:trong )?(?:thang|th|t|quy)|may ban .* da (?:duoc )?mang|ban thang .* da (?:duoc )?mang", a):
            sold = set()
            for o in V:
                for l in o["lines"]:
                    if l["loai"].startswith("may"):
                        sold.update(l["imei"])
            got = {w["imei"] for w in data["warr"] if w["day"] <= asof}
            return "number", len(sold & got), "p-warr-sold-month", det
        if re.search(r"%|phan tram|ti le|ty le|chiem", a):
            n = sum(l["sl"] for o in V for l in o["lines"] if l["loai"].startswith("may"))
            if not n:
                return None
            return "percent", r2(100.0 * len(W) / n), "p-warr-pct", det
        if not data["warr"]:
            return None
        if re.search(r"\b(?:nao|mo|gi)\b", a) and not re.search(r"\bdong may\b|\bmay nao\b|\bhang nao\b", a):
            return None
        if re.search(r"\bdong may\b|\bmay nao\b|\bhang nao\b", a):
            if not re.search(r"\b(?:nhat|nhut)\b", a):
                return None
            d = {}
            for w in W:
                d[w["may"]] = d.get(w["may"], 0) + 1
            r = sorted(d.items(), key=lambda kv: -kv[1])
            if not r or (len(r) > 1 and r[0][1] == r[1][1]):
                return None
            return "string", r[0][0], "p-warr-top-model", det
        if re.search(r"\b(?:bao nhieu|bnhiu|may|mi|bn)\b", a) and re.search(r"\b(?:luot|lan|may)\b", a):
            return "number", len(W), "p-warr-count", det
        return None
    if not data["trade_src"]:
        return None
    tr = [t for t in data["trade"] if t["stt"] in vstt]
    if any(t["stt"] not in O for t in data["trade"]):
        return None
    # ================= KHACH PHAI TRA (sau bot, sau tru may cu)
    if re.search(r"khach phai tra|phai tra", a):
        if any(o["pay"] in (None, "BAD") for o in V):
            return None
        tot = sum(o["pay"] for o in V)
        if re.search(r"\b(?:trung binh|binh quan|tb)\b", a):
            return "number", money_round(tot / len(V)), "p-pay-avg", det
        return "number", money_round(tot), "p-pay-total", det
    # ================= MAY CU THU LAI
    if re.search(r"\b(?:thu (?:lai )?may cu|thu mua may cu|may cu (?:thu|cua khach)|tien may cu|thu may cu)\b", a) and not re.search(r"\bban\b", a):
        if re.search(r"%|phan tram|chiem|ti le|ty le", a):
            n = len({t["stt"] for t in tr})
            return "percent", r2(100.0 * n / len(V)), "p-trade-pct", det
        if re.search(r"\btien\b|\bgia\b", a):
            return "number", money_round(sum(t["gia"] for t in tr)), "p-trade-sum", det
        return None
    # ================= SO MAY BAN / GIA TB MOI MAY
    phone_q = re.search(r"\b(?:dien thoai|may)\b", a)
    if phone_q and re.search(r"\bban\b", a) and not re.search(r"phu kien|op|sac|cap|tai nghe|nhom|hang nao|dong may|hang|samsung|iphone|xiaomi|oppo|vivo|realme|nokia|redmi", a.replace("khong tinh phu kien", "").replace("khong ke phu kien", "")):
        used = re.search(r"\b(?:may cu|dien thoai cu)\b", a)
        both = re.search(r"may moi (?:lan|voi|va) may cu|ca may moi|moi lan cu|gop ca", a)
        newq = re.search(r"\bmay moi\b", a) and not both
        if newq:
            return None
        if used and not both:
            sel = [l for o in V for l in o["lines"] if l["loai"] == "may cu"]
            kind = "p-used-count"
        else:
            sel = [l for o in V for l in o["lines"] if l["loai"].startswith("may")]
            kind = "p-phone-count"
        if re.search(r"\b(?:trung binh|binh quan)\b", a) and re.search(r"\bgia\b|\btien\b", a):
            n = sum(l["sl"] for l in sel)
            return ("number", money_round(sum(l["am"] for l in sel) / n), kind.replace("count", "avgprice"), det) if n else None
        if re.search(r"\b(?:bao nhieu|bnhiu|may|mi|bn) (?:chiec|may|cai)\b|\bmay chiec\b", a):
            return "number", int(sum(l["sl"] for l in sel)), kind, det
    return None
