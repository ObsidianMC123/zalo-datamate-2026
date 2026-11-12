"""v11 (02/11/2026): tien ich chung cho repair.py / phone.py / gp11.py.
A(s)      : chu thuong, bo dau, d/D -> d, gom khoang trang (KHONG bo tu nhu canon -> giu ten nguoi)
period(a, asof): ky hoi tu cau da A() -> (start, end, kind) hoac None neu khong ro / nhieu ky.
"""
from __future__ import annotations
import calendar, datetime as dt, re, unicodedata


def A(s):
    s = unicodedata.normalize("NFD", str(s or "").lower()).replace("\u0111", "d")
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    s = re.sub(r"[^a-z0-9%/\-\.\s]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _y(y, asof):
    if y is None:
        return None
    y = int(y)
    return y + 2000 if y < 100 else y


def _mend(y, m):
    return dt.date(y, m, calendar.monthrange(y, m)[1])


MON = r"(?:thang|thg|th|t)"
RX_RANGE = re.compile(MON + r"\s*(\d{1,2})\s*[/\- ]\s*(\d{4}|\d{2})\s+(?:den|toi|-)\s+(?:het\s+)?" + MON + r"?\s*(\d{1,2})\s*[/\- ]\s*(\d{4}|\d{2})\b")
RX_Q = re.compile(r"\bquy\s*([1-4])(?:\s*(?:nam\s+|[/\-]\s*|\s+)(\d{4}|\d{2}))?\b")
RX_M1 = re.compile(r"\b" + MON + r"\s*(\d{1,2})(?:\s*(?:nam\s+|[/\-]\s*|\s+)(\d{4}|\d{2}))?\b(?![/\-]\d)")
RX_M2 = re.compile(r"(?<![\d/\-])\b(\d{1,2})\s*[/\-]\s*(\d{4}|\d{2})\b(?![/\-]\d)")
RX_THIS = re.compile(r"\b(?:thang|th|thg)\s*(?:nay|ni|nì)\b")
RX_PREV = re.compile(r"\b(?:thang|th)\s*(?:truoc|roi)\b")
RX_D = re.compile(r"\b(\d{1,2})[/\-](\d{1,2})[/\-](\d{4})\b")
RX_NOW = re.compile(r"\b(?:hom nay|hnay|bua ni|bua nay|het ngay|den ngay|tai ngay|toi ngay|tinh den|tinh toi|toi hom nay|den hom nay|hien tai|bay gio)\b")


def period(a, asof):
    """-> (start, end, kind) kind in month|quarter|range|this|now"""
    hits = []
    m = RX_RANGE.search(a)
    if m:
        y1, y2 = _y(m.group(2), asof), _y(m.group(4), asof)
        m1, m2 = int(m.group(1)), int(m.group(3))
        if not (1 <= m1 <= 12 and 1 <= m2 <= 12):
            return None
        s, e = dt.date(y1, m1, 1), _mend(y2, m2)
        if e < s:
            return None
        return s, min(e, asof), "range"
    for m in RX_Q.finditer(a):
        q = int(m.group(1)); y = _y(m.group(2), asof) or asof.year
        s = dt.date(y, 3 * q - 2, 1)
        if m.group(2) is None and s > asof:
            y -= 1; s = dt.date(y, 3 * q - 2, 1)
        hits.append((s, _mend(y, 3 * q), "quarter", m.span()))
    taken = [h[3] for h in hits]

    def free(sp):
        return all(sp[1] <= t[0] or sp[0] >= t[1] for t in taken)
    for rx in (RX_M1, RX_M2):
        for m in rx.finditer(a):
            if not free(m.span()):
                continue
            mo = int(m.group(1))
            if not 1 <= mo <= 12:
                continue
            y = _y(m.group(2), asof)
            if y is None:
                y = asof.year
                if dt.date(y, mo, 1) > asof:
                    y -= 1
            if not 2000 <= y <= 2100:
                continue
            hits.append((dt.date(y, mo, 1), _mend(y, mo), "month", m.span()))
            taken.append(m.span())
    if RX_THIS.search(a):
        hits.append((asof.replace(day=1), asof, "this", None))
    if RX_PREV.search(a):
        p = asof.replace(day=1) - dt.timedelta(days=1)
        hits.append((p.replace(day=1), p, "month", None))
    if len(hits) != 1:
        if not hits:
            ds = RX_D.findall(a)
            if len(ds) == 1:
                try:
                    d = dt.date(int(ds[0][2]), int(ds[0][1]), int(ds[0][0]))
                except ValueError:
                    return None
                return (d, d, "now") if d <= asof else None
            if not ds and RX_NOW.search(a):
                return asof, asof, "now"
        return None
    s, e, k, sp = hits[0]
    # nam 20xx nam ngoai ky da doc (vd 'thang 9 nawm 2025') -> khong chac -> bo
    for m in re.finditer(r"\b20\d\d\b", a):
        if sp is None or not (sp[0] <= m.start() < sp[1]):
            return None
    if s > asof:
        return None
    return s, min(e, asof), k


def money_round(v):
    return int(v + 0.5) if v >= 0 else -int(-v + 0.5)


def r2(v):
    return float(f"{v + (1e-9 if v >= 0 else -1e-9):.2f}")
