"""v22 (15/11/2026): cau hoi KHONG TRA LOI DUOC tu du lieu -> type "unanswerable" (gold train ghi unanswerable).
Do tren train (tools/s143_unans_probe.py --wide): 14/14 cau khop dau hieu deu co gold unanswerable, 0 cau tra loi duoc.
  B  hoi theo GIOI TINH khach (khach nu / khach nam)      -> du lieu khong co gioi tinh   (train 4/4)
  C  hoi theo DIA CHI khach (khach o duong X)              -> du lieu khong co dia chi     (train 6/6)
  A  thang duoc hoi KHONG co don nao trong du lieu biz     -> ngoai khoang du lieu         (train 3/3)
  D  so voi thang LIEN TRUOC ma thang truoc khong co du lieu                              (train 1/1)
Chay TRUOC luat (mot cau khop dau hieu nay thi luat co tra so cung la sai: train biz_109 'khach duong ...' luat sai).
Tat: set DATAMATE_V22=0
"""
from __future__ import annotations
import os, re

V22_OFF = os.environ.get("DATAMATE_V22", "1") == "0"
_MON = re.compile(r"\b(?:thang|th|t)\s?(\d{1,2})\s*(?:/|-|nam\s)\s*(\d{4}|\d{2})\b|\b(\d{1,2})[/-](20\d{2})\b")
_MON2 = re.compile(r"(?<![\d/-])(\d{1,2})\s?[/-]\s?(20\d{2}|\d{2})(?![\d/-])")
_PREV = re.compile(r"\b(thang lien truoc|thang truoc do|lien trc|thang lien trc|thang trc)\b")
_months_cache = {}


def _months(s):
    out = []
    s2 = re.sub(r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b", " ", s)  # bo ngay day du dd/mm/yyyy
    for m in _MON2.finditer(s2):
        mm, yy = int(m.group(1)), int(m.group(2))
        yy = yy + 2000 if yy < 100 else yy
        if 1 <= mm <= 12 and 2020 <= yy <= 2030 and (yy, mm) not in out:
            out.append((yy, mm))
    for m in _MON.finditer(s):
        mm, yy = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
        mm, yy = int(mm), int(yy)
        yy = yy + 2000 if yy < 100 else yy
        if 1 <= mm <= 12 and 2020 <= yy <= 2030 and (yy, mm) not in out:
            out.append((yy, mm))
    return out


def _have(db):
    k = db.execute("PRAGMA database_list").fetchone()[2]  # duong dan file sqlite (id(db) co the bi dung lai)
    if k not in _months_cache:
        rows = db.execute("SELECT DISTINCT substr(order_date,1,7) FROM orders WHERE order_date IS NOT NULL").fetchall()
        hv = set()
        for (r,) in rows:
            try:
                y, m = r.split("-")
                hv.add((int(y), int(m)))
            except Exception:
                pass
        _months_cache.clear()
        _months_cache[k] = hv
    return _months_cache[k]


def check_unanswerable(question, db, norm):
    """Tra ve ly do (str) neu cau hoi khong tra loi duoc tu du lieu, nguoc lai None."""
    if V22_OFF:
        return None
    s = norm(question)
    if re.search(r"\bkhach (nu|nam)\b", s):
        return "gender"
    if "khach" in s and re.search(r"\b(o )?duong [a-z]", s):
        return "street"
    try:
        have = _have(db)
    except Exception:
        return None
    if not have:
        return None
    ms = _months(s)
    if ms and any(m not in have for m in ms):
        return "month-no-data"
    if ms and _PREV.search(s):
        y, m = ms[0]
        pm = (y - 1, 12) if m == 1 else (y, m - 1)
        if pm not in have:
            return "prev-month-no-data"
    return None
