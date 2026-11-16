"""Generic Excel adapters for DataMate. No use of answer labels or question IDs."""
from pathlib import Path
import re

def read_excel_books(store,from_excel,field,number,norm):
    def has(text,*needles):
        a=norm(text).replace(' ','')
        return any(norm(x).replace(' ','') in a for x in needles)
    books=list(store.path.glob("*.xlsx"))
    if not books:return
    # Repair logs are one job/invoice per row and intentionally have no invoice ID.
    repairbooks=[p for p in books if has(p.stem,'so sua xe')]
    if repairbooks:
        seq=0
        order_cols={'oid':['Mã hóa đơn'],'day':['Ngày'],
                    'status':['Trạng thái'],'total':['Tổng bill']}
        for book in repairbooks:
            for row in from_excel(book):
                workday=field(row,'Ngày')
                money=field(row,'Tiền')
                if workday is None or money is None:continue
                seq+=1
                synthetic={'Mã hóa đơn':f'repair_{seq:09d}',
                           'Ngày':workday,'Trạng thái':'valid','Tổng bill':money}
                oid=store.register_order(synthetic,order_cols)
                if oid:store.orders[oid]['rev']=number(money)
        return
    relevant=[p for p in books if has(p.stem,
        'don hang chi tiet','so chi tiet ban hang','so ban hang','bao cao ban hang',
        'danh sach hoa don','du lieu ban hang','du lieu xuat','danh sach san pham',
        'danh sach khach hang','danh sach quy doi','danh sach hang hoa','danh muc','ban hang','chi tiet hoa don','danh muc hang')]
    # Metadata and mapping files first
    conversion={}
    productnames=['Tên hàng','Tên hàng hóa','Tên sản phẩm','Tên SP','Tên món','Mặt hàng','Món']
    for p in relevant:
        name=norm(p.stem)
        if not has(name,'danh sach san pham','danh sach hang hoa','ban hang hang hoa','ban hang khach hang','danh muc','danh sach quy doi','du lieu ban hang','du lieu xuat','quan ly'):
            continue
        for row in from_excel(p):
            keys={norm(x) for x in row}
            tab=norm(row.get('_source_sheet',''))
            if has(name,'danh sach quy doi') or has(tab,'danh sach quy doi'):
                prod=str(field(row,'Tên sản phẩm','Tên hàng') or '')
                unit=str(field(row,'Đơn vị quy đổi') or '')
                factor=number(field(row,'Tỉ lệ quy đổi'))
                if prod and unit and factor:conversion[(norm(prod),norm(unit))]=factor
            sku=str(field(row,'Mã hàng','Mã hàng hóa','Mã SKU','Mã sản phẩm bán','ma_sp') or '')
            prod=str(field(row,*productnames) or '')
            if sku and prod and (('ma hang' in keys or 'ma san pham ban' in keys or 'ma sku' in keys or 'ma hang hoa' in keys or 'ma sp' in keys)):
                store.products[sku]={'name':prod,'group':str(field(row,'Nhóm hàng(3 Cấp)','Nhóm hàng hóa','Nhóm hàng','Danh mục','Phân loại') or ''),
                    'base_unit':str(field(row,'ĐVT','Đơn vị cơ bản','Đơn vị tính','Đơn vị gốc','Đơn vị') or '')}
            # Excel sales with no SKU can use product name as a stable lookup key.
            elif has(name,'danh muc') and has(row.get('_source_sheet','')+' '+name,'danh muc'):
                pname=str(field(row,'Hàng','Tên sản phẩm','Tên hàng') or '')
                if pname:
                    store.products[pname]={'name':pname,
                        'group':str(field(row,'Nhóm hàng','Nhóm') or ''),
                        'base_unit':str(field(row,'ĐV gốc','Đơn vị cơ bản','Đơn vị tính','ĐV nhỏ') or '')}
                    u=str(field(row,'Loại ĐV','Đơn vị quy đổi','ĐV lớn') or '')
                    factor=number(field(row,'Hệ số','Tỉ lệ quy đổi','Hệ số QĐ','Hệ số quy đổi'))
                    if u and factor:conversion[(norm(pname),norm(u))]=factor
            custid=str(field(row,'Mã khách hàng','Mã KH','Customer ID') or '')
            cust=str(field(row,'Tên khách hàng','ten_kh') or '')
            if custid and cust:
                store.customers[custid]={'name':cust,'group':str(field(row,'Nhóm khách hàng','Nhóm','Hạng') or '')}

    order_cols={'oid':['Mã hóa đơn','Mã đơn hàng','Mã giao dịch','Order ID','Mã phiếu','Mã bill','Số phiếu','Bill','HĐ','Ma don','Đơn số','STT'],
        'day':['Ngày đặt hàng','Thời gian','Ngày','Ngày bán','Ngày tháng','Ngày giao dịch','Ngày mua','ngay_ban','Ngày lập','Ngày xuất','Ngày HĐ'],
        'status':['Trạng thái đơn hàng','Trạng thái đơn','Trạng thái','Status','Ghi chú TT','Trạng thái xử lý','TT đơn','Ghi chú','Trạng thái giao'],
        'cust':['Mã KH','Mã KH mua','Tên KH','Tên khách hàng','Khách hàng','Khách','TenKH','Tên khách','Mã người mua','Khách hàng (tên)'],
        'channel':['Kênh bán','Bán qua','Loại bán','Kênh','Nguồn','Nguồn đơn'],'method':['Phương thức thanh toán','Phương thức TT','Thanh toán bằng','Hình thức thanh toán'],
        'total':['Tổng sau giảm giá','Tổng bill','Tổng tiền hàng','Tổng phiếu','Tổng thanh toán','Tong tien','Tiền hàng trước giảm']}
    detail_cols={'product':['Tên hàng','Tên hàng hóa','Tên sản phẩm','Tên SP','Chi tiết hàng','Mặt hàng','Nội dung','Hàng','Product','Tên món','Hàng bán','Hàng hóa'],
        'sku':['Mã hàng','Mã hàng hóa','Mã SKU','Mã sản phẩm bán','Ma hang'],
        'qty':['Số lượng sản phẩm','Số lượng bán','Số lượng','so_luong','Số lượng hàng','SL bán','SLg','SL','S.L'],
        'base':['Số lượng quy đổi','Số lượng lẻ','Quy ra ĐV lẻ','SL quy đổi','SL lẻ','SL (ĐV cơ bản)','SL cơ bản'],
        'amount':['Thành tiền','Tổng tiền','Tổng','Trị giá','Tiền','thanh_tien','TT dòng','TT','Amount','Thành tiền (đ)'],
        'price':['Đơn giá','Giá sản phẩm','Giá','Đơn giá bán','Giá bán','Giá lẻ','Đơn giá (đ)','ĐG','Giá 1 đv','Giá niêm yết'],
        'unit':['Đơn vị tính','ĐVT','Đơn vị','Đ.vị','Unit','DonVi','Đơn vị (tính)','ĐV']}
    flat=[]
    invoices=[]
    details=[]
    # Classify source files, including multi-table workbooks.
    for p in relevant:
        stem=norm(p.stem)
        if has(stem,'danh sach san pham','danh sach hang hoa','ban hang hang hoa','danh muc','danh sach khach hang','ban hang khach hang','danh sach quy doi'):
            continue
        for row in from_excel(p):
            header_keys={norm(x) for x in row if x!='_source_sheet'}
            sheet=norm(row.get('_source_sheet',''))
            oid=field(row,*order_cols['oid'])
            product=field(row,*detail_cols['product'])
            sku=field(row,*detail_cols['sku'])
            has_amount=field(row,*detail_cols['amount']) is not None
            # Ignore metadata/other tables.
            if oid is None and product is None and sku is None and not (field(row,*order_cols['day']) and has_amount):continue
            # POS invoice: order totals separate from line entries
            if has(sheet,'danh sach hoa don') or has(stem,'danh sach hoa don','ban hang hoa don'):
                if has(sheet,'chi tiet') or has(stem,'chi tiet'):pass
                else:
                    if field(row,'Trạng thái','Thời gian','Ngày đặt hàng') is not None and not sku:
                        invoices.append(row);continue
            if has(stem,'du lieu ban hang','du lieu xuat'):
                if has(sheet,'hoa don') and not has(sheet,'chi tiet') and not sku:invoices.append(row);continue
                if has(sheet,'hoa don chi tiet'):details.append(row);continue
            if has(stem,'chi tiet hoa don') and not has(stem,'danh sach hoa don chi tiet','ban hang chi tiet hoa don'):
                flat.append(row);continue
            if has(stem,'chi tiet hoa don','hoa don chi tiet','danh sach hoa don chi tiet','ban hang chi tiet hoa don'):
                details.append(row);continue
            if has(stem,'so chi tiet ban hang','so ban hang','don hang chi tiet','bao cao ban hang','ban hang'):
                flat.append(row);continue
    # Full invoice table before line details.
    for row in invoices:
        store.register_order(row,order_cols)
    seen=set()
    for row in details:
        oid=str(field(row,*order_cols['oid']) or '')
        if not oid or oid not in store.orders:continue
        name=str(field(row,*detail_cols['product']) or '')
        sku=str(field(row,*detail_cols['sku']) or '')
        sig=(oid,name,sku,str(field(row,*detail_cols['amount'])),str(field(row,*detail_cols['qty'])),str(field(row,'STT')))
        if sig in seen:continue
        seen.add(sig)
        store.register_line(row,oid,detail_cols)
    # Flat order-line sheets: forward-fill order metadata when subsequent lines are blank.
    prev_id=None;prev_sheet=None;serial=0
    oid_keys={norm(x) for x in order_cols['oid']}
    for row in flat:
        sheet=str(row.get('_source_sheet',''))
        if sheet!=prev_sheet:prev_id=None;prev_sheet=sheet
        product=field(row,*detail_cols['product'])
        oid=field(row,*order_cols['oid'])
        # So ghi tay khong co cot ma don: moi dong la mot lan mua rieng (khong gop het vao 1 don).
        has_oid_col=any(norm(k) in oid_keys for k in row)
        if oid not in (None,''):
            # Hand-written sales logs restart STT numbering in each month/sheet.
            if has(stem,'so ban hang') and field(row,'STT') not in (None,''):
                oid=str(sheet)+'|'+str(oid)
                row=dict(row)
                row['Mã hóa đơn']=oid
            prev_id=str(oid)
            if prev_id not in store.orders:store.register_order(row,order_cols)
        elif (prev_id is None or not has_oid_col) and product is not None:
            serial+=1
            prev_id=f'line_{serial:09d}_{sheet}'
            # Sale without order code is a single-line pseudo-order.
            keys=dict(row)
            keys['Mã hóa đơn']=prev_id
            store.register_order(keys,order_cols,prev_id)
        if prev_id and product is not None and prev_id in store.orders:
            sig=(prev_id,norm(product),str(field(row,*detail_cols['qty'])),str(field(row,*detail_cols['amount'])),
                 str(field(row,*detail_cols['unit'])))
            if sig in seen:continue
            seen.add(sig)
            store.register_line(row,prev_id,detail_cols)
            line=store.lines[-1] if store.lines else None
            if line and line['oid']==prev_id:
                factor=conversion.get((norm(line['name']),norm(line['unit'])),1)
                if field(row,*detail_cols['base']) is None:
                    line['base']=line['qty']*factor
    return
