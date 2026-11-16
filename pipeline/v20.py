"""v20 (13/11/2026): "Thang X, trong nhom <nhom hang>, mat hang nao ban duoc nhieu tien / nhieu <don vi> nhat?" -> string.
  - tien/doanh thu: SUM(thanh tien dong) don valid; so luong: SUM(base_quantity) (rulebook "ban chay" = so luong quy ve don vi co ban)
  - chi dong hang thuoc nhom (products.product_group, khop sku hoac ten bo dau nhu v15); bo "Phi phuc vu".
  - bang nhau -> theo ma (sku) tang dan, khong ma thi theo ten. KHONG co cau train cung mau -> kind k20-grp-top, rui ro.
Tat: DATAMATE_V20=0.
"""
from __future__ import annotations
import os, re
from v15 import _A, _month, _match, _names, OTHER  # noqa

V20_OFF = os.environ.get("DATAMATE_V20", "1") == "0"
_UNITQ = r"(?:ly|kg|may|chiec|cai|chai|lon|goi|hop|dia|phan|to|bich|tui|bao|thung|cay|cuon|vien|tuyp|lo)"


def build_v20(question, as_of, db, canon):
    if V20_OFF:
        return None
    import datetime as dt
    s = canon(question)
    if not re.search(r"\bnhom\b", s):
        return None
    if not (re.search(r"\b(?:mat hang|mon|san pham|sp|hang) nao\b", s) and re.search(r"\bnhat\b", s)):
        m_u = re.search(r"\b(?:bao nhieu|bnhiu|bn|may|nhieu|tong so)\s+(" + _UNITQ + r")\b", s)
        if not m_u or re.search(r"\b(?:khach|nhan vien|nv|kenh|ca sang|ca chieu|tien|doanh thu|dthu|%|phan tram|chiem|don|hoa don|bill|trung binh|binh quan|nhap|ton|kho|loi|lai|huy|tra)\b", s):
            return None
        per = _month(s, dt.date.fromisoformat(as_of[:10]))
        if not per:
            return None
        from extra2 import catalog, _src
        src_info = _src(db)
        by_name, by_code, cat_grps, _ = catalog(src_info[0] / "data" / src_info[1]) if src_info else ({}, {}, set(), {})
        all_grps = list(dict.fromkeys(_names(db, "SELECT DISTINCT product_group FROM products") + sorted(cat_grps)))
        g = _match(s, all_grps)
        if not g:
            return None
        a, b = per
        prod = {}
        for sku, name, pg in db.execute("SELECT sku, name, product_group FROM products"):
            if name:
                prod.setdefault(_A(name), set()).add(pg)
        for nm, pg in by_name.items():
            if pg:
                prod.setdefault(_A(nm), set()).add(pg)
        gskus = {r[0] for r in db.execute("SELECT sku FROM products WHERE product_group=? AND sku IS NOT NULL AND sku!=''", (g,))}
        for cd, pg in by_code.items():
            if pg == g:
                gskus.add(cd)
        tot_q = 0.0
        for pn, sku, bq in db.execute(
                "SELECT l.product, l.sku, l.base_quantity FROM order_lines l JOIN orders o ON o.id=l.order_id "
                "WHERE o.status='valid' AND o.order_date>=? AND o.order_date<=?", (a.isoformat(), b.isoformat() + "T99")):
            if not pn or _A(pn) in ("phi phuc vu",):
                continue
            ingrp = (sku in gskus) if (sku and gskus) else None
            if not ingrp:
                gs = prod.get(_A(pn))
                if not gs or (len(gs) > 1 and g in gs):
                    continue
                ingrp = g in gs
            if ingrp:
                tot_q += (bq or 0)
        if tot_q <= 0:
            return None
        val = int(round(tot_q)) if abs(tot_q - round(tot_q)) < 1e-6 else round(tot_q, 2)
        return "number", val, "k20-grp-top", f"{a}..{b} grp={g} unit_qty={val}"
    if re.search(r"\b(?:khach|nhan vien|nv|kenh|ca sang|ca chieu|it nhat|thap nhat|cham nhat|kem nhat|top|\d+ (?:mat hang|mon|san pham)|loi|lai|nhap|tra hang|huy)\b", s):
        return None
    if re.search(r"\b(?:nhieu tien nhat|doanh thu cao nhat|doanh thu lon nhat|thu ve nhieu tien nhat|thu nhieu tien nhat|dthu cao nhat)\b", s):
        metric = "rev"
    elif re.search(r"\bnhieu " + _UNITQ + r" nhat\b|\bban chay nhat\b|\bban duoc nhieu nhat\b|\bban nhieu nhat\b", s):
        metric = "qty"
    else:
        return None
    asof = dt.date.fromisoformat(as_of[:10])
    per = _month(s, asof)
    if not per:
        return None
    from extra2 import catalog, _src
    src_info = _src(db)
    by_name, by_code, cat_grps, _ = catalog(src_info[0] / "data" / src_info[1]) if src_info else ({}, {}, set(), {})
    all_grps = list(dict.fromkeys(_names(db, "SELECT DISTINCT product_group FROM products") + sorted(cat_grps)))
    g = _match(s, all_grps)
    if not g:
        return None
    a, b = per
    prod = {}
    for sku, name, pg in db.execute("SELECT sku, name, product_group FROM products"):
        if name:
            prod.setdefault(_A(name), set()).add(pg)
    for nm, pg in by_name.items():
        if pg:
            prod.setdefault(_A(nm), set()).add(pg)
    gskus = {r[0] for r in db.execute("SELECT sku FROM products WHERE product_group=? AND sku IS NOT NULL AND sku!=''", (g,))}
    for cd, pg in by_code.items():
        if pg == g:
            gskus.add(cd)
    agg = {}
    for pn, sku, amt, bq in db.execute(
            "SELECT l.product, l.sku, l.amount, l.base_quantity FROM order_lines l JOIN orders o ON o.id=l.order_id "
            "WHERE o.status='valid' AND o.order_date>=? AND o.order_date<=?", (a.isoformat(), b.isoformat() + "T99")):
        if not pn or _A(pn) in ("phi phuc vu",):
            continue
        ingrp = (sku in gskus) if (sku and gskus) else None
        if not ingrp:
            gs = prod.get(_A(pn))
            if gs is None:
                continue
            if len(gs) > 1 and g in gs:
                return None
            ingrp = g in gs
        if not ingrp:
            continue
        key = (sku or "", pn)
        v = (amt or 0) if metric == "rev" else (bq or 0)
        agg[key] = agg.get(key, 0) + v
    if len(agg) < 2:
        return None
    names = {}
    for (sku, pn), v in agg.items():
        names.setdefault(_A(pn), []).append((sku, pn, v))
    # gop theo ten bo dau (cung mat hang ghi sku/khong sku)
    tot = []
    for k, lst in names.items():
        skus = sorted({x[0] for x in lst if x[0]})
        tot.append((sum(x[2] for x in lst), skus[0] if skus else "", lst[0][1]))
    tot.sort(key=lambda x: (-x[0], x[1] or "~", x[2]))
    if tot[0][0] <= 0:
        return None
    return "string", tot[0][2], "k20-grp-top", f"{a}..{b} grp={g} metric={metric} top2={tot[:2]}"
