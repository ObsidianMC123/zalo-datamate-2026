"""13/11/2026: prototype lo/han dung tren pos.sqlite (biz_123 train, dev_006 public).
Ton lo tai cuoi ngay D = SLNhapQuyDoi (phieu nhap <= D) - sum(SLQuyDoi - SLTra) cac don (khong huy) <= D.
Kiem cheo: tong ton lo theo SP == the_kho.TonCuoi dong cuoi <= D.
"""
import sqlite3, datetime as dt, collections, sys
P = {'biz_123': (r'C:\Users\PC\Downloads\train\train\data\biz_123\pos.sqlite', '2026-06-28'),
     'dev_006': (r'C:\Users\PC\Downloads\public_test\public_test\data\dev_006\pos.sqlite', '2026-08-08')}


def lots_at(db, D, count_cancel=False):
    end = D + ' 99'
    pn_date = {r[0]: r[1] for r in db.execute("select MaPhieuNhap, NgayNhap from phieu_nhap")} if 0 else None
    cols = [r[1] for r in db.execute('pragma table_info(phieu_nhap)')]
    dcol = [c for c in cols if 'Ngay' in c or 'Thoi' in c]
    pdate = {r[0]: str(r[1]) for r in db.execute(f"select MaPhieuNhap, {dcol[0]} from phieu_nhap")}
    lots = {}
    for sp, lo, pn, hsd, sl, gia in db.execute("select MaHangHoa, MaLo, MaPhieuNhap, HanSuDung, SLNhapQuyDoi, DonGiaNhap from lo_hang"):
        if pdate.get(pn, '0000')[:10] <= D:
            lots[lo] = [sp, hsd, sl, gia, sl]
    st = {r[0]: r[1] for r in db.execute("select MaHoaDon, TinhTrang from don_hang")}
    tg = {r[0]: r[1] for r in db.execute("select MaHoaDon, ThoiGianLap from don_hang")}
    ret = {}
    for mhd, t in db.execute("select MaHoaDon, NgayGioTra from tra_hang"):
        ret[mhd] = min(ret.get(mhd, '9999'), str(t))
    for mhd, lo, sl, tra in db.execute("select MaHoaDon, MaLo, SLQuyDoi, SLTraQuyDoi from chi_tiet_don_lo"):
        if lo not in lots or str(tg.get(mhd, '9999')) > end:
            continue
        if st.get(mhd) == 'cancelled' and not count_cancel:
            continue
        lots[lo][4] -= sl
        if tra and ret.get(mhd, '9999') <= end:
            lots[lo][4] += tra
    return lots, dcol, collections.Counter(st.values())


for biz, (p, D) in P.items():
    db = sqlite3.connect(f'file:{p}?mode=ro', uri=True)
    lots, dcol, stc = lots_at(db, D)
    name = {r[0]: r[1] for r in db.execute('select MaHangHoa, TenGoi from san_pham')}
    tk = {}
    for sp, t, ton in db.execute("select MaHangHoa, NgayGioPhatSinh, TonCuoi from the_kho order by NgayGioPhatSinh, MaGiaoDichKho"):
        if str(t)[:10] <= D:
            tk[sp] = ton
    agg = collections.Counter()
    neg = 0
    for lo, (sp, hsd, sl, gia, rem) in lots.items():
        agg[sp] += rem; neg += rem < 0
    diff = [(sp, agg[sp], tk.get(sp)) for sp in set(agg) | set(tk) if agg[sp] != tk.get(sp, 0)]
    print('=====', biz, D, 'phieu_nhap date col', dcol, 'status', dict(stc), 'lots', len(lots), 'neg', neg, 'diff SP vs the_kho', len(diff), diff[:5])
    Dd = dt.date.fromisoformat(D)

    def window(n=None, a=None, b=None):
        a = a or D; b = b or (Dd + dt.timedelta(days=n)).isoformat()
        return [(lo, v) for lo, v in lots.items() if v[4] > 0 and a <= v[1] <= b]

    def nearest(pname):
        sp = [k for k, v in name.items() if v.lower() == pname.lower()]
        c = sorted(v[1] for lo, v in lots.items() if v[0] in sp and v[4] > 0 and v[1] >= D)
        return c[0] if c else None

    def money(ws):
        return sum(v[4] * v[3] for lo, v in ws)

    def plist(ws):
        best = {}
        for lo, v in ws:
            best[v[0]] = min(best.get(v[0], '9999'), v[1])
        return [name[sp] for sp, h in sorted(best.items(), key=lambda x: (x[1], x[0]))]

    if biz == 'biz_123':
        print('Oresol gold 2029-04-20 ->', nearest('Oresol 245 DHG hộp 20 gói'))
        print('acyclovir gold 2029-05-12 ->', nearest('Acyclovir Stella kem 5% tuýp 5g'))
        print('Keo ngam gold 2028-11-20 ->', nearest('Kẹo ngậm Bổ phế Nam Hà Candy hộp 10 vỉ x 8 viên'))
        print('von 28/06..26/09 gold 7899400 ->', money(window(a='2026-06-28', b='2026-09-26')))
        print('so mat hang 90 ngay gold 5 ->', len(plist(window(a='2026-06-28', b='2026-09-26'))))
        print('list 120 ngay ->', plist(window(a='2026-06-28', b='2026-10-26')))
    else:
        print('Berocca ->', nearest('Berocca Performance viên sủi tuýp 10 viên'))
        print('Oresol ->', nearest('Oresol 245 DHG hộp 20 gói'))
        print('Augmentin ->', nearest('Augmentin 625mg hộp 2 vỉ x 7 viên'))
        print('von 08/08..06/12 ->', money(window(a='2026-08-08', b='2026-12-06')))
        print('von 180 ngay ->', money(window(180)))
        print('so lo 120 ngay ->', len(window(120)))
        print('list 90 ngay ->', plist(window(90)))
        print('list ..05/01/2027 ->', plist(window(a='2026-08-08', b='2027-01-05')))
