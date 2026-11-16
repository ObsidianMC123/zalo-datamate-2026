"""v16 (13/11/2026): VIET LAI cau long/le ve dang cau mau ma luat cu da dung tren train, roi chay lai pipeline.
Chi nhan ket qua neu kind ra dung kind ky vong (allowed) va dap an khac 0/rong. Tat: DATAMATE_V16=0.

  R1 most-frequent-customer : "ai mua nhieu don nhat", "khach mo/nao mua nhieu don nhat", "nhieudon", "nhieuf lan"
  R2 base-unit-quantity     : "tong cong may goi/chai/lon/ly, (tinh het cac mat hang ban theo X)" + moc thoi gian
                              -> "So X ban duoc <thoi gian> la bao nhieu, cong moi mat hang tinh theo X?"
  R3 size-volume            : "ban ra tong cong may ly size M (cong tat ca cac mon)" -> "<thoi gian> quan ban duoc bao nhieu ly size M"
"""
from __future__ import annotations
import os, re, unicodedata

V16_OFF = os.environ.get("DATAMATE_V16", "1") == "0"


def fold(x: str) -> str:
    s = str(x).replace("đ", "d").replace("Đ", "D")
    s = "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s/%-]", " ", s.lower())).strip()


# moc thoi gian (tren cau da fold) -> cum tieng Viet chuan dua vao cau mau
_TIME = [
    (r"\b(\d{1,3}) ngay (?:gan nhat|gan day|qua|vua qua)\b", lambda m: f"{m[1]} ngày gần nhất"),
    (r"\b(?:tuan truoc|tuan roi)\b", lambda m: "tuần trước"),
    (r"\btuan nay\b", lambda m: "tuần này"),
    (r"\b(?:hom qua|hqua|bua qua)\b", lambda m: "hôm qua"),
    (r"\b(?:hom nay|hnay|bua nay)\b", lambda m: "hôm nay"),
    (r"\b(?:thang nay|th nay|thang ni)\b", lambda m: "tháng này"),
    (r"\b(?:thang truoc|thang roi)\b", lambda m: "tháng trước"),
    (r"\b(?:thang|th|t)\s*(\d{1,2})\s*/\s*(20\d\d)\b", lambda m: f"tháng {int(m[1])}/{m[2]}"),
    (r"\b(?:thang|th|t)\s*(\d{1,2})\s*/\s*(\d\d)\b", lambda m: f"tháng {int(m[1])}/20{m[2]}"),
    (r"(?:^|\s)(\d{1,2})\s*[-/]\s*(20\d\d)\b", lambda m: f"tháng {int(m[1])}/{m[2]}"),
    (r"\bthang (\d{1,2}) nam (20\d\d)\b", lambda m: f"tháng {int(m[1])}/{m[2]}"),
]


def _time(f: str):
    hits = []
    for pat, fn in _TIME:
        for m in re.finditer(pat, f):
            hits.append(fn(m))
    hits = list(dict.fromkeys(hits))
    return hits[0] if len(hits) == 1 else None


_UNIT = {"goi": "gói", "chai": "chai", "lon": "lon", "ly": "ly"}
_BAD = re.compile(r"\b(?:khach|nhom|ca sang|ca chieu|nhan vien|nv|kenh|zalo|san|tien|doanh thu|dthu|size|gia|"
                  r"trung binh|%|phan tram|chiem|moi ngay|tung|hang nao|mon nao|mat hang nao|nhap|ton|kho)\b")


def rewrites(question: str):
    """-> list[(cau_moi, set(kind_chap_nhan), tag)]"""
    if V16_OFF:
        return []
    f = fold(question)
    out = []
    # R1 khach mua nhieu don nhat
    g = f.replace("nhieudon", "nhieu don").replace("nhieuf", "nhieu").replace("nhieu lan", "nhieu don")
    if re.search(r"\b(?:ai|khach (?:mo|nao|hang nao)|ai la khach)\b.*\bmua nhieu don nhat\b", g) \
            and not re.search(r"\b(?:tien|doanh thu|dthu|huy|tra hang|no|nhom|mat hang|mon)\b", g):
        t = _time(g)
        if t:
            out.append((f"{t} khách nào mua nhiều đơn nhất", {"most-frequent-customer"}, "r1"))
    # R2 tong so goi/chai/lon/ly moi mat hang
    m = re.search(r"\b(?:may|bao nhieu|bnhiu|bn|nhieu)\s+(goi|chai|lon|ly)\b", f)
    if m and not _BAD.search(f):
        u = m[1]
        if _only_filler(f[:m.start()]) and _only_filler(f[m.end():]):
            t = _time(f)
            if t:
                out.append((f"Số {_UNIT[u]} bán được {t} là bao nhiêu, cộng mọi mặt hàng tính theo {_UNIT[u]}?",
                            {"base-unit-quantity"}, "r2"))
    # R3 tong so ly size M/L moi mon
    m = re.search(r"\b(?:may|bao nhieu|bnhiu|bn|nhieu)\s+ly\s+size\s+([ml])\b", f)
    if m and not re.search(r"\b(?:khach|nhom|tien|doanh thu|dthu|%|phan tram|chiem|nv|nhan vien|ca sang|ca chieu)\b", f):
        if _only_filler(f[:m.start()]) and _only_filler(f[m.end():]):
            t = _time(f)
            if t:
                out.append((f"{t[0].upper() + t[1:]} quán bán được bao nhiêu ly size {m[1].upper()}?", {"size-volume"}, "r3"))
    # R5 (v18, 13/11/2026): chuan hoa moc thang viet tat "3/26", "T12/2025", "Th4/2026", "10/25" + vai tu long
    #     roi chay lai; CHI nhan kind doanh thu nhom hang / nhom khach / ngay ban nhieu tien nhat. Tat: DATAMATE_R5=0
    if os.environ.get("DATAMATE_R5", "1") != "0":
        T5 = _TIME + [(r"(?:^|\s)(1[0-2]|0?[1-9])/(2[4-9])(?=\s|$|[?,.])", lambda m: f"tháng {int(m[1])}/20{m[2]}")]
        hits = []
        for pat, fn in T5:
            for mm in re.finditer(pat, f):
                hits.append(fn(mm))
        hits = list(dict.fromkeys(hits))
        t = hits[0] if len(hits) == 1 else None
        if t and t.startswith("tháng ") and re.search(r"\d", t):
            g = f
            for pat, _fn in T5:
                g = re.sub(pat, " ", g)
            g = re.sub(r"\s+", " ", g).strip()
            body = None; kinds = None
            if re.search(r"\bngay (?:mo|nao)\b", g) and re.search(r"\bnhieu tien nhat\b", g) \
                    and not re.search(r"\b(?:khach|nhom|mat hang|mon|san pham|don)\b", g):
                body = f"{t[0].upper() + t[1:]} ngày nào cửa hàng bán được nhiều tiền nhất?"
                kinds = {"best-revenue-day"}
            m = re.match(r"^(?:cho hoi |xem giup |e |oi )?khach nhom ([a-z ]+?) (?:mua tong cong|mua tong|mua het) (?:bao nhieu|bnhiu|bn|nhieu) tien hang\b", g)
            if m and not re.search(r"\b(?:trung binh|%|phan tram|chiem|don)\b", g):
                body = f"{t[0].upper() + t[1:]}, các khách thuộc nhóm {m[1]} mua tổng cộng bao nhiêu tiền hàng?"
                kinds = {"customer-group-revenue"}
            m = re.match(r"^(?:cho hoi |xem giup |e |oi )?nhom ([a-z ]+?) (?:ban duoc|ban dc|thu duoc|thu ve|ban) (?:tong cong |tong )?(?:bao nhieu|bnhiu|bn|nhieu|nhiu) tien(?: (?:rua|vay|z|ha|nhi|the))?$", g)
            if m and not re.search(r"\b(?:khach|%|phan tram|chiem|don|mat hang)\b", g):
                body = f"{t[0].upper() + t[1:]} nhóm {m[1]} bán được bao nhiêu tiền?"
                kinds = {"group-revenue", "y-group-revenue"}
            if body:
                out.append((body, kinds, "r5"))
            # R6: "co may mon/mat hang (co mat|duoc mua|xuat hien|gop mat) (trong|o) (it nhat|tu) N don (khac nhau) (tro len)"
            g6 = g.replace("hangf", "hang").replace("mawtj", "mat")
            m = re.search(r"\b(?:may|bao nhieu|bnhiu|bn) (?:mon|mat hang|san pham)\b.*?\b(?:co mat|duoc mua|xuat hien|gop mat|nam)\b.*?"
                          r"\b(?:it nhat|tu|toi thieu)\s+(\d{1,4})\s+(?:don|dong|hoa don)\b", g6)
            if m and not re.search(r"\b(?:khach|nhom|tien|doanh thu|%|phan tram|nhan vien|kenh|huy|tra)\b", g6):
                out.append((f"{t[0].upper() + t[1:]} có bao nhiêu mặt hàng xuất hiện trong ít nhất {int(m[1])} đơn hàng?",
                            {"products-min-orders"}, "r6"))
    # R7..R10 (v25): chuan hoa them cac mau cau bi le tu khoa / teencode
    t_any = _time(f)
    if not t_any:
        T5_any = _TIME + [(r"(?:^|\s)(?:(?:thang|th|t)\s*)?(1[0-2]|0?[1-9])/(2[4-9])(?=\s|$|[?,.])", lambda m: f"tháng {int(m[1])}/20{m[2]}")]
        _hits = []
        for pat, fn in T5_any:
            for mm in re.finditer(pat, f):
                _hits.append(fn(mm))
        _hits = list(dict.fromkeys(_hits))
        if len(_hits) == 1:
            t_any = _hits[0]
    if t_any:
        T_cap = t_any[0].upper() + t_any[1:]
        g_norm = f.replace("nhut", "nhat").replace("nhứt", "nhat").replace("dthu", "doanh thu").replace("bnhiu", "bao nhieu").replace("phan tram", "%")
        # R7: top-customer
        if (re.search(r"\bkhach(?:\s+hang)?\s+(?:nao|mo)\b.*\b(?:tong tien|chi|mua).*\bcao nhat\b", g_norm)
                or re.search(r"\bkhach\s+sop\s+nhat\b", g_norm)) and not re.search(r"\b(?:nhom|mat hang|mon|don|no)\b", g_norm):
            out.append((f"{T_cap} khách hàng nào chi nhiều tiền nhất?", {"top-customer", "x-top-spender"}, "r7"))
        # R8: customer-group-share
        m8 = re.search(r"\b(?:khach\s+nhom|nhom\s+khach(?:\s+hang)?)\s+([a-z0-9 ]+?)\s+(?:chiem|dong gop)\b.*?(?:%|phan tram).*?\bdoanh thu\b", g_norm)
        if m8 and not re.search(r"\b(?:don|so don|trung binh|binh quan)\b", g_norm):
            out.append((f"{T_cap} doanh thu từ nhóm khách {m8[1].strip()} chiếm bao nhiêu % tổng doanh thu?", {"customer-group-share"}, "r8"))
        # R9: group-share
        m9 = re.search(r"\bnhom\s+([a-z0-9 ]+?)\s+(?:chiem|dong gop)\s+(?:bao nhieu|may|bn)?\s*%\s*(?:tong\s+)?doanh thu\b", g_norm)
        if not m9:
            m9 = re.search(r"\b(?:ti|ty)\s+trong\s+(?:cua\s+)?nhom\s+([a-z0-9 ]+?)\s+(?:trong|o)\s+(?:tong\s+)?doanh thu\b", g_norm)
        if m9 and not re.search(r"\b(?:khach|don|mat hang|mon)\b", g_norm):
            out.append((f"{T_cap} nhóm {m9[1].strip()} chiếm bao nhiêu % doanh thu?", {"group-share", "y-group-share"}, "r9"))
        # R10: growth-pct vs last month
        if re.search(r"\b(?:tien ban|doanh thu)\b", g_norm) and re.search(r"\b(?:cao|thap|tang|giam)\s+(?:hay\s+(?:thap|cao|giam|tang)\s+)?hon\b", g_norm) \
                and re.search(r"\bthang\s+(?:truoc|lien\s+truoc|roi|trc)\b", g_norm) and "%" in g_norm \
                and not re.search(r"\b(?:khach|nhom|mat hang|mon|cung ky|nam)\b", g_norm):
            out.append((f"{T_cap} doanh thu thay đổi bao nhiêu % so với tháng trước?", {"growth-pct", "m6-growth"}, "r10"))
        # R11: imports (nhap hagn, cat hang, nha cung cap chinh)
        if re.search(r"\bnha cung cap\s+(?:chinh|lon nhat|nhieu nhat)\b", g_norm) and not re.search(r"\b(?:so luong|mat hang|mon)\b", g_norm):
            out.append((f"{T_cap} nhà cung cấp nào có tổng tiền nhập hàng lớn nhất?", {"v-import-top-ncc"}, "r11a"))
        if re.search(r"\b(?:nhap hagn|cat hang)\b", g_norm) and re.search(r"\btien\b", g_norm) and not re.search(r"\b(?:khach|nhom|mat hang|mon|ncc|nha cung cap)\b", g_norm):
            out.append((f"{T_cap} tổng tiền nhập hàng là bao nhiêu?", {"v-import-total"}, "r11b"))
        # R12: top-products ("ua chuong nhat")
        if re.search(r"\b(?:hang|mat hang|san pham|mon)\s+nao\b.*\bua chuong nhat\b", g_norm) and not re.search(r"\b(?:khach|nhom|nhan vien|nv)\b", g_norm):
            out.append((f"{T_cap} mặt hàng nào bán chạy nhất?", {"top-products"}, "r12"))
    return out


_FILL = re.compile(r"\b(?:tiem|quan|shop|cua hang|mik|minh|cho hoi|cho minh hoi|xem giup|coi giup|coi gium|check gium|"
                   r"oi|e|em|chi|anh|ban|duoc|dc|ra|roa|tong cong|tong|total|het|tat ca|trong|la|thi|da|cong|"
                   r"so|vay|z|ha|nha|nhi)\b")


_ALLITEM = re.compile(r"\b(?:cong|tinh|tinh het|cong het)?\s*(?:tat ca|het|moi|toan bo)\s+(?:cac\s+)?(?:mat hang|mon|loai do uong|do uong|hang)"
                      r"(?:\s+(?:ban|tinh)\s+theo\s+(?:goi|chai|lon|ly))?\b"
                      r"|\b(?:tinh|ban)\s+theo\s+(?:goi|chai|lon|ly)\b")
_TAIL = re.compile(r"\b(?:roi|vay|nhi|nhe|ha|ta|ne|a|z|nha|day|ay|ri|ra|hen|hong|khong)\b")


def _only_filler(prefix: str) -> bool:
    s = _ALLITEM.sub(" ", prefix)
    s = _TAIL.sub(" ", s)
    for pat, _ in _TIME:
        s = re.sub(pat, " ", s)
    s = _FILL.sub(" ", s)
    return not re.sub(r"[\s,.?]+", "", s)
