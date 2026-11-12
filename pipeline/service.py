"""v8 (02/11/2026) viec 4 - mo rong adapter: SO DICH VU co cot THO (vd tiem sua xe dev_012: Ngay|Xe|Lam gi|Tho|Tien|Ghi chu
+ DanhSachTho.xlsx: Ho ten|Ngay vao lam|Hoa hong (%)). Schema chuan (orders/order_lines) khong co tho -> doc lai file goc.

Khong co cau train nao cung loai -> chi mo cac dang cau DON GIAN, dinh nghia lay theo README cua biz:
  "moi dong mot luot xe vao sua (mot phieu)", "Tien la tong ca phieu", "phieu bao hanh Tien 0",
  "Hoa hong (%) tinh tren tong Tien cac phieu tho lam trong thang".
Kind: z-tickets, z-warranty-tickets, z-top-worker-money, z-top-worker-tickets, z-worker-money, z-worker-tickets,
      z-worker-commission, z-top-worker-commission, z-avg-paid-ticket
"""
from __future__ import annotations
import datetime as dt, functools, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "datamate"))
from datamate_rule_planner import norm  # noqa: E402
from solver import number, date as pdate  # noqa: E402

WORKER = ("tho", "ky thuat vien", "tho sua")
PREFIX = {"a", "anh", "chi", "c", "em", "e", "co", "chu", "bac", "ong", "ba"}


def _hdr(vals, names):
    for i, v in enumerate(vals):
        if norm(v) in names:
            return i
    return None


@functools.lru_cache(maxsize=16)
def load(src_dir):
    """-> dict(tickets=[(date, worker_raw, money, note_norm)], staff={fullname: pct}) hoac None."""
    from openpyxl import load_workbook
    d = pathlib.Path(src_dir)
    tickets, staff = [], {}
    for f in sorted(d.glob("*.xlsx")):
        try:
            wb = load_workbook(f, read_only=True, data_only=True)
        except Exception:
            continue
        try:
            for ws in wb:
                it = ws.iter_rows(values_only=True)
                hdr = None
                for ix, row in enumerate(it):
                    if ix >= 8:
                        break
                    vals = [str(x).strip() if x is not None else "" for x in row]
                    if _hdr(vals, ("ho ten",)) is not None:
                        hdr = ("staff", vals)
                        break
                    if _hdr(vals, WORKER) is not None and _hdr(vals, ("tien", "thanh tien")) is not None \
                            and _hdr(vals, ("ngay",)) is not None:
                        hdr = ("ticket", vals)
                        break
                if not hdr:
                    continue
                kind, vals = hdr
                if kind == "staff":
                    ci, cp = _hdr(vals, ("ho ten",)), _hdr(vals, ("hoa hong", "hoa hong %"))
                    for row in it:
                        row = tuple(row) + (None,) * len(vals)
                        if row[ci]:
                            staff[str(row[ci]).strip()] = float(number(row[cp])) if cp is not None and row[cp] is not None else None
                    continue
                cd, cw, cm = _hdr(vals, ("ngay",)), _hdr(vals, WORKER), _hdr(vals, ("tien", "thanh tien"))
                cn = _hdr(vals, ("ghi chu",))
                for row in it:
                    row = tuple(row) + (None,) * len(vals)
                    if not any(x is not None for x in row):
                        continue
                    day = pdate(row[cd]) if row[cd] is not None else None
                    if day is None or row[cw] in (None, ""):
                        tickets.append(None)  # dong khong doc duoc -> dem de kiem tra
                        continue
                    tickets.append((day, str(row[cw]).strip(), float(number(row[cm])) if row[cm] is not None else 0.0,
                                    norm(row[cn]) if cn is not None and row[cn] else ""))
        finally:
            wb.close()
    if not tickets:
        return None
    bad = sum(t is None for t in tickets)
    good = [t for t in tickets if t]
    if bad > 0.01 * len(tickets):
        return None  # viec 6: doc hong qua 1% -> khong tin
    return {"tickets": good, "staff": staff}


def worker_map(data):
    """ten goi ('A.Duc', 'a Duc', 'Duc') -> ho ten day du (khop tu cuoi cung, duy nhat)."""
    full = list(data["staff"])
    by_last = {}
    for n in full:
        by_last.setdefault(norm(n).split()[-1], []).append(n)
    out = {}
    for _, w, _, _ in data["tickets"]:
        if w in out:
            continue
        toks = [t for t in norm(w).split() if t not in PREFIX]
        cand = by_last.get(toks[-1], []) if toks else []
        out[w] = cand[0] if len(cand) == 1 else None
    return out


def _in(t, p):
    return p[0] <= t[0] <= p[1]


FILL = set("cho hoi xem giup gium jum check coi toi biet minh mk e oi ad chi anh la do the vay nhi nha nhe ha a z ta roi "
           "cua hang quan tiem shop trong ne nhe dem duoc ca cua kac ko xin cai he rua nghe hen jup xem coi".split())


def build_service(s, asof, db, src_dir, period, time_rx):
    data = load(src_dir)
    if not data:
        return None
    # kiem tra khop voi bang orders cua adapter (cung so phieu / tong tien) -> sai thi khong tin
    try:
        n_o, rv = db.execute("SELECT COUNT(*), COALESCE(SUM(revenue),0) FROM orders").fetchone()
    except Exception:
        return None
    tot = sum(t[2] for t in data["tickets"])
    if not n_o or abs(n_o - len(data["tickets"])) > 0.01 * n_o or not rv or abs(rv - tot) > 0.01 * rv:
        return None
    wm = worker_map(data)
    if any(v is None for v in wm.values()):
        return None
    p = period(s, asof, db)
    if not p:
        return None
    T = [t for t in data["tickets"] if _in(t, p)]
    if not T:
        return None
    rest = re.sub(time_rx, " ", s)
    named = [n for n in data["staff"] if re.search(r"\b" + re.escape(norm(n)) + r"\b", rest)]
    if len(named) > 1:
        return None
    X = named[0] if named else None
    if X:
        rest = re.sub(r"\b" + re.escape(norm(X)) + r"\b", " ", rest)
    words = [w for w in rest.split() if w not in FILL]
    ask = re.search(r"\b(?:bao nhieu|may|bnhiu|bn|mi)\b", rest)

    def ok(allowed):
        return all(w in allowed for w in words)

    by_w_money, by_w_cnt = {}, {}
    for t in T:
        fn = wm[t[1]]
        by_w_money[fn] = by_w_money.get(fn, 0) + t[2]
        by_w_cnt[fn] = by_w_cnt.get(fn, 0) + 1

    def top(d):
        r = sorted(d.items(), key=lambda kv: -kv[1])
        if not r or (len(r) > 1 and r[0][1] == r[1][1]):
            return None
        return r[0][0]

    has_tho = "tho" in words
    # --- tho X
    if X:
        if not has_tho:
            return None
        if re.search(r"\b(?:hoa hong|hue hong)\b", rest) and ask:
            if not ok(set("tho lanh nhan duoc bao nhieu may tien hoa hong hue la bnhiu bn".split())):
                return None
            pct = data["staff"].get(X)
            if pct is None or (p[0].day != 1 or p[0].month != p[1].month):
                return None
            return "number", round(by_w_money.get(X, 0) * pct / 100.0), "z-worker-commission", X
        if re.search(r"\b(?:luot xe|phieu sua|phieu)\b", rest) and ask:
            if not ok(set("tho sua lam man nhan duoc bao nhieu may nhieu mi luot xe phieu sua tong cong bnhiu bn".split())):
                return None
            return "number", by_w_cnt.get(X, 0), "z-worker-tickets", X
        if re.search(r"\btien\b", rest) and ask:
            if not ok(set("tho lam duoc ra tong bao nhieu may tien cong lai hang cac phieu dat bnhiu bn".split())):
                return None
            return "number", round(by_w_money.get(X, 0)), "z-worker-money", X
        return None
    # --- tho nao ... nhat
    if has_tho and re.search(r"\b(?:tho nao|tho mo|ai)\b", rest) and re.search(r"\bnhat\b", rest):
        if re.search(r"\b(?:hoa hong|hue hong)\b", rest):
            if not ok(set("tho nao mo ai la hoa hong hue cao nhieu nhat lanh duoc".split())):
                return None
            if p[0].day != 1 or p[0].month != p[1].month or any(data["staff"].get(k) is None for k in by_w_money):
                return None
            return "string", top({k: v * data["staff"][k] / 100.0 for k, v in by_w_money.items()}), "z-top-worker-commission", ""
        if re.search(r"\b(?:phieu|luot xe)\b", rest):
            if not ok(set("tho nao mo ai la nhan lam sua nhieu phieu luot xe nhat duoc".split())):
                return None
            r = top(by_w_cnt)
            return ("string", r, "z-top-worker-tickets", "") if r else None
        if re.search(r"\b(?:doanh thu|tien)\b", rest):
            if not ok(set("tho nao mo ai la lam ra doanh thu tien cao nhieu nhat duoc".split())):
                return None
            r = top(by_w_money)
            return ("string", r, "z-top-worker-money", "") if r else None
        return None
    # --- dem phieu
    if re.search(r"\bphieu\b", rest) and ask and not has_tho and not re.search(r"\b(?:binh quan|trung binh)\b", rest):
        if re.search(r"\bbao hanh\b", rest):
            if not ok(set("tiem nhan bao nhieu may phieu bao hanh co bnhiu bn len".split())):
                return None
            return "number", sum(1 for t in T if "bao hanh" in t[3]), "z-warranty-tickets", ""
        if not ok(set("tiem len bao nhieu may phieu sua xe co bnhiu bn duoc mi tong cong tat".split())):
            return None
        return "number", len(T), "z-tickets", ""
    # --- binh quan 1 phieu co thu tien
    if re.search(r"\b(?:binh quan|trung binh)\b", rest) and re.search(r"\bphieu\b", rest):
        if not ok(set("tinh binh quan trung binh 1 mot moi phieu co thu tien sua het bao nhieu may nhieu duoc bnhiu bn tinh "
                      "khong xe quay lai bao hanh".split())):
            return None
        paid = [t[2] for t in T if t[2] > 0]
        if not paid:
            return None
        v = sum(paid) / len(paid)
        return "number", int(v + 0.5), "z-avg-paid-ticket", ""
    return None
