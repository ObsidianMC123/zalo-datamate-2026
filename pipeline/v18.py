"""v18 (13/11/2026): mat hang E (rulebook: "Mat hang khong ban duoc trong ky (e)").
  = mat hang DA TUNG BAN TRUOC KY (don valid, khong huy/tra) nhung trong ky khong co don valid nao mua.
  Dong khong phai hang (Phi phuc vu, Phi ship, Voucher, Dung <n> diem, SL trong/<=0, TT am) khong tinh.
  Ky: "tu dd/mm/yyyy den (het) dd/mm/yyyy" hoac "N ngay gan nhat/qua" (tinh ca hom nay).
  Train (tools/s128_dead_proto.py): 30/30 dung. Tat: DATAMATE_V18=0.
"""
from __future__ import annotations
import datetime as dt, os, re, unicodedata

V18_OFF = os.environ.get("DATAMATE_V18", "1") == "0"


def _A(s):
    s = str(s or "").replace("đ", "d").replace("Đ", "D")
    s = "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", s).strip()


_DEAD = re.compile(r"\b(?:ban cham|e han|(?:mat hang|mawtj hang|hang|mon|san pham|sp)\s+(?:bi\s+)?e)\b"
                   r"|\b(?:khong|ko|k|hong|hok|chua)\s+(?:ai\s+)?(?:ban|mua|bans)\s*(?:ra\s*)?(?:duoc|dc|đc)?\s*(?:cai|lan|mon|mat hang|chiec)\s+nao\b"
                   r"|\bban\s+(?:khong|ko|k|hong|hok)\s+(?:duoc|dc)\s+(?:cai|lan|mon|chiec)\s+nao\b")
_ITEM = re.compile(r"\b(?:mat hang|mawtj hang|mat hangf|mon|san pham|sp|hang)\b")
_CNT = re.compile(r"\b(?:may|bao nhieu|bao nhiu|bnhiu|bn|so|dem|total|tong cong)\b")
_BAD = re.compile(r"\b(?:nhom|khach|nhan vien|nv|kenh|zalo|ton|kho|het hang|chay hang|dut hang|nhap|liet ke|ke ten|"
                  r"nhung (?:mat hang|mon|san pham) nao|(?:mat hang|mon|san pham) nao (?:bi|la)|ten|danh sach|"
                  r"doanh thu|dthu|tien|phan tram|%|ti le|ty le|ca sang|ca chieu|huy|tra hang)\b")
_NONGOOD = re.compile(r"^(?:phi phuc vu|phi ship|phi giao hang|phi van chuyen|voucher|giam gia|chiet khau|dung \d+ diem|tru diem)\b")


def _period(f, asof):
    ds = re.findall(r"\b(\d{1,2})/(\d{1,2})/(20\d\d)\b", f)
    if len(ds) == 2 and re.search(r"\btu\b[^/]*\d{1,2}/\d{1,2}/20\d\d\D+\b(?:den|toi)\b", f):
        try:
            a = dt.date(int(ds[0][2]), int(ds[0][1]), int(ds[0][0]))
            b = dt.date(int(ds[1][2]), int(ds[1][1]), int(ds[1][0]))
        except ValueError:
            return None
        if a > b or b > asof:
            return None
        return a, b
    if ds:
        return None
    m = re.findall(r"\b(\d{1,3}) ngay (?:gan nhat|gan day|qua|vua qua|gan đay)\b", f)
    if len(m) == 1:
        n = int(m[0])
        if 1 <= n <= 366:
            return asof - dt.timedelta(days=n - 1), asof
    return None


def build_v18(question, as_of, db):
    if V18_OFF:
        return None
    f = _A(question)
    if not (_DEAD.search(f) and _ITEM.search(f) and _CNT.search(f)) or _BAD.search(f):
        return None
    asof = dt.date.fromisoformat(as_of[:10])
    p = _period(f, asof)
    if not p:
        return None
    a, b = p
    end = (b + dt.timedelta(days=1)).isoformat()
    q = ("SELECT l.product, l.quantity, l.amount, o.order_date FROM order_lines l JOIN orders o ON o.id=l.order_id "
         "WHERE o.status='valid' AND o.order_date < ?")
    before, inn = set(), set()
    nrows = 0
    for prod, qty, amt, d in db.execute(q, (end,)):
        nrows += 1
        if not prod or not str(prod).strip():
            continue
        if _NONGOOD.search(_A(prod)):
            continue
        if qty is None or qty <= 0 or (amt is not None and amt < 0):
            continue
        k = _A(prod)
        if d < a.isoformat():
            before.add(k)
        else:
            inn.add(k)
    if not before:
        return None
    dead = before - inn
    return "number", len(dead), "k18-dead-items", f"{a}..{b} before={len(before)} in={len(inn)} dead={sorted(dead)[:8]}"
