"""SQLite adapter for DataMate POS datasets, based on column semantics."""
import sqlite3
def read_sqlite_store(store,path):
    conn=sqlite3.connect(f'file:{path}?mode=ro',uri=True)
    conn.row_factory=sqlite3.Row
    try:
        tables={r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if 'don_hang' not in tables or 'chi_tiet_don' not in tables:return
        def rows(table):
            return conn.execute('SELECT * FROM "'+table+'"')
        def key(r,idfield):return str(r['IDCuaHang'])+'|'+str(r[idfield])
        if 'san_pham' in tables:
            for r in rows('san_pham'):
                k=key(r,'MaHangHoa')
                store.products[k]={'name':str(r['TenGoi'] or ''),'group':str(r['DanhMuc'] or ''),
                                   'base_unit':str(r['DonViCoSo'] or '')}
        if 'khach_hang' in tables:
            for r in rows('khach_hang'):
                k=key(r,'MaKhachHang')
                store.customers[k]={'name':str(r['TenGoi'] or ''),'group':str(r['LoaiKhachHang'] or '')}
        oc={'oid':['Mã hóa đơn'],'day':['Ngày'],'status':['Trạng thái'],'cust':['Mã khách hàng'],
            'method':['Phương thức thanh toán'],'channel':['Kênh bán'],'total':['Tổng đơn']}
        for r in rows('don_hang'):
            c=key(r,'MaKhachHang') if r['MaKhachHang'] is not None else ''
            row={'Mã hóa đơn':key(r,'MaHoaDon'),'Ngày':r['NgayLap'] or r['ThoiGianLap'],
                 'Trạng thái':r['TinhTrang'],'Mã khách hàng':c,
                 'Phương thức thanh toán':r['PhuongThucTT'],'Kênh bán':r['KenhBanHang'],
                 'Tổng đơn':r['TongThanhToan']}
            store.register_order(row,oc)
        dc={'product':['Tên hàng'],'sku':['Mã hàng'],'qty':['Số lượng'],'base':['Số lượng quy đổi'],
            'amount':['Thành tiền'],'price':['Đơn giá'],'unit':['Đơn vị tính']}
        seen_line=set()
        cols_ct={d[1] for d in conn.execute('PRAGMA table_info(chi_tiet_don)')}
        for r in rows('chi_tiet_don'):
            # File POS xuat trung dong: (MaHoaDon, SoThuTu) la khoa dong -> bo dong lap.
            if 'SoThuTu' in cols_ct:
                lk=(key(r,'MaHoaDon'),r['SoThuTu'])
                if lk in seen_line:continue
                seen_line.add(lk)
            sku=key(r,'MaHangHoa')
            row={'Mã hàng':sku,'Tên hàng':store.products.get(sku,{}).get('name'),
                 'Số lượng':r['SL'],'Số lượng quy đổi':r['SLQuyDoi'],
                 'Thành tiền':r['TriGia'],'Đơn giá':r['GiaDonVi'],'Đơn vị tính':r['DonViTinh']}
            store.register_line(row,key(r,'MaHoaDon'),dc)
        if 'tra_hang' in tables:
            for r in rows('tra_hang'):
                oid=key(r,'MaHoaDon')
                if oid in store.orders and store.orders[oid]['status']!='cancel':
                    store.orders[oid]['status']='return'
        if 'thanh_toan' in tables:
            from solver import date,number
            for r in rows('thanh_toan'):
                d=date(r['NgayGioThu'])
                if d:store.payments.append({'oid':key(r,'MaHoaDon'),'date':d,'amount':number(r['SoTienThu'])})
    finally:conn.close()
