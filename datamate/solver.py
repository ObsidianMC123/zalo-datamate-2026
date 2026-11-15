"""
DataMate baseline: offline deterministic, generic schema/column inference.
Reads only package data, never train answers. Run: py -3.14 solver.py --split "...\train\train"
"""
from __future__ import annotations
import argparse,csv,datetime as dt,json,re,sqlite3,unicodedata,collections,calendar,sys
from pathlib import Path
from functools import lru_cache
from openpyxl import load_workbook

@lru_cache(maxsize=32768)
def norm(s):
    s=unicodedata.normalize('NFD',str(s or '').lower())
    s=''.join(c for c in s if unicodedata.category(c)!='Mn').replace('đ','d')
    return re.sub(r'\s+',' ',re.sub(r'[^a-z0-9]+',' ',s)).strip()
def number(v):
    if isinstance(v,(float,int)): return float(v)
    if not v: return 0.0
    raw=norm(v)
    # So luong ghi kem don vi: '2 thùng', '1 xe 4m3', '1 cuộn 10m', '-1 kg' -> chi lay so dung dau.
    lead=re.match(r'\s*(-?\d+(?:[.,]\d+)?)\s*(\D.*)$',str(v))
    if lead:
        rest=norm(lead[2])
        tok=rest.split()[0] if rest else ''
        if re.fullmatch(r'[a-z]+',tok) and tok not in ('d','vnd','dong','k','tr','trieu','nghin','ngan','ty','ti') \
                and not re.search(r'[.,]\d{3}$',lead[1]):
            try:return float(lead[1].replace(',','.'))
            except ValueError:pass
    mixed=re.fullmatch(r'\s*(\d+)\s*tr\s*(\d{1,3})\s*(?:đ|d)?\s*',str(v).lower())
    if mixed:return int(mixed[1])*1_000_000+int(mixed[2])*10**(6-len(mixed[2]))
    mul=1_000_000 if re.search(r'tr\b|trieu',raw) else (1000 if re.search(r'k\b|nghin',raw) else 1)
    s=str(v).strip().replace(' ','').replace('₫','').replace('đ','').replace('Đ','')
    s=re.sub(r'[^0-9,.\-]','',s)
    if not s:return 0.0
    if ',' in s and '.' in s:
        # Last separator marks decimals only when it ends in 1 or 2 digits.
        last=max(s.rfind(','),s.rfind('.'))
        if len(s)-last-1 in (1,2,4):
            s=s[:last].replace('.','').replace(',','')+'.'+s[last+1:]
        else:s=s.replace('.','').replace(',','')
    elif ',' in s:
        s=s.replace(',','') if len(s.split(',')[-1])==3 and mul==1 else s.replace(',','.')
    elif '.' in s:
        if len(s.split('.')[-1])==3 and mul==1:s=s.replace('.','')
    try:return float(s)*mul
    except:return 0.0
@lru_cache(maxsize=65536)
def date(v):
    if isinstance(v,dt.datetime):return v.date()
    if isinstance(v,dt.date):return v
    if isinstance(v,(float,int)):
        return (dt.datetime(1899,12,30)+dt.timedelta(days=v)).date()
    s=str(v or '').strip()
    if not s:return None
    if re.fullmatch(r'\d{5}(?:\.0+)?',s):return (dt.datetime(1899,12,30)+dt.timedelta(days=int(float(s)))).date()
    try:return dt.date.fromisoformat(s[:10])
    except:pass
    m=re.search(r'(\d{1,2})\s*(?:thang|thg|tháng)\s*(\d{1,2})\s*(\d{4})',norm(s))
    if m:
        try:return dt.date(int(m[3]),int(m[2]),int(m[1]))
        except:pass
    for fmt in ('%d/%m/%Y','%m/%d/%Y','%d-%m-%Y','%Y/%m/%d','%d.%m.%Y'):
        try:return dt.datetime.strptime(s[:10],fmt).date()
        except:pass
    return None
def partial_date(raw,row=None):
    """Ngay ghi tay thieu nam ('1/4', '1 thg 4'): lay nam tu o ngay-gio khac cung dong
    (vd cot 'Gio' la datetime day du) hoac tu ten sheet ('Thang 04-2025')."""
    s=str(raw or '').strip()
    if not s:return None
    m=re.fullmatch(r'(\d{1,2})\s*[/\-.]\s*(\d{1,2})',s) or re.fullmatch(r'(\d{1,2})\s*(?:thg|thang|th)\s*(\d{1,2})',norm(s))
    if not m:return None
    dd,mm=int(m[1]),int(m[2])
    years=[]
    if row:
        for k,v in row.items():
            if isinstance(v,(dt.datetime,dt.date)) and v.month==mm:years.append(v.year)
        y=re.search(r'(20\d{2})',str(row.get('_source_sheet','')))
        if y:years.append(int(y[1]))
    for yy in years:
        try:return dt.date(yy,mm,dd)
        except ValueError:pass
    return None
def read_csv(path):
    for enc in ('utf-8-sig','utf-8','cp1258','latin1'):
        try:
            with open(path,encoding=enc,newline='') as f:
                sample=f.read(4096);f.seek(0)
                try:delim=csv.Sniffer().sniff(sample,delimiters=',;\t').delimiter
                except:delim=','
                return list(csv.DictReader(f,delimiter=delim))
        except (UnicodeError,csv.Error):continue
    return []
SUBTOTAL_RE=re.compile(r'(?:(?:tong|cong) (?:ngay|thang|tuan|quy|nam|ky)(?: \d.*)?|tong cong(?: \d.*)?|tong|cong|total|grand total|sub ?total)\Z')
def is_subtotal_row(row):
    # Dong tong phu: co o chu kieu 'TỔNG NGÀY 29/04' VA dong thua (it o co gia tri) -> khong nham ten 'Tống Nam Minh'.
    vals=[x for x in row if x not in (None,'')]
    return len(vals)*2<=len(row)+1 and any(isinstance(x,str) and SUBTOTAL_RE.match(norm(x)) for x in vals)
# v12 (12/11/2026): ten cot tieng Anh (s83 hdr_en: 222 cau dung -> abstain). Chi THEM khoa tieng Viet
# tuong ung (giu nguyen khoa goc) va chi khi file chua co cot tieng Viet do. Tat: DATAMATE_ENHDR=0
_ENHDR_ON=__import__('os').environ.get('DATAMATE_ENHDR','1')!='0'
EN_HEADER={
    'qty':'Số lượng','quantity':'Số lượng','qnty':'Số lượng',
    'amount':'Thành tiền','line amount':'Thành tiền','line total':'Thành tiền',
    'unit price':'Đơn giá','price':'Đơn giá',
    'status':'Trạng thái','order status':'Trạng thái',
    'invoice no':'Mã hóa đơn','invoice id':'Mã hóa đơn','invoice number':'Mã hóa đơn','invoice':'Mã hóa đơn',
    'order id':'Mã đơn hàng','order no':'Mã đơn hàng','order number':'Mã đơn hàng',
    'item name':'Tên hàng','product name':'Tên hàng','item':'Tên hàng',
    'customer':'Khách hàng','customer name':'Tên khách hàng','customer id':'Mã KH',
    'date':'Ngày','order date':'Ngày','sale date':'Ngày','invoice date':'Ngày',
    'money':'Tiền','total':'Tổng','total amount':'Tổng tiền',
    'sku':'Mã hàng','item code':'Mã hàng','product code':'Mã hàng',
    'uom':'Đơn vị tính','channel':'Kênh bán','sales channel':'Kênh bán',
    'payment method':'Phương thức thanh toán',
}
EN_WORDS={'qty','quantity','date','amount','status','invoice','order','item','customer','price','sku','product','total','money'}
def en_aliases(header):
    """[(chi so cot, ten cot tieng Viet)] cho cac cot tieng Anh ma file chua co ban tieng Viet."""
    if not _ENHDR_ON:return []
    have={norm(h) for h in header if h}
    out=[]
    for i,h in enumerate(header):
        vi=EN_HEADER.get(norm(h)) if h else None
        if vi and norm(vi) not in have:
            out.append((i,vi));have.add(norm(vi))
    return out
def from_excel(path):
    wb=load_workbook(path,data_only=True,read_only=True)
    try:
        for ws in wb:
            rows=ws.iter_rows(values_only=True)
            header=None
            # Most formats have header in top 1-5 rows, skip title rows.
            for ix,row in enumerate(rows):
                if ix>=12:break
                values=[str(x or '').strip() for x in row]
                meaningful=sum(bool(x) for x in values)
                names=norm(' '.join(values))
                if meaningful>=4 and any(x in names for x in ('so luong','trang thai','ma hoa don','ma don','ngay','ten hang','tien','he so','dv goc')):
                    header=values;break
                if _ENHDR_ON and meaningful>=4 and len(EN_WORDS & set(names.split()))>=2:
                    header=values;break
            if header is None:continue
            extra=en_aliases(header)
            for row in rows:
                if not any(x is not None for x in row):continue
                # Dong tong phu ('TỔNG NGÀY 29/04', 'Tổng tháng 4/2026', 'Cộng', 'Total') khong phai dong hang.
                if is_subtotal_row(row):continue
                rec={'_source_sheet':ws.title,**{k:v for k,v in zip(header,row) if k}}
                for i,vi in extra:
                    if i<len(row):rec[vi]=row[i]
                yield rec
    finally:wb.close()

def field(row,*keys):
    clean={norm(k):v for k,v in row.items()}
    first=None;found=False
    for k in keys:
        if norm(k) in clean:
            v=clean[norm(k)]
            # Cot co mat nhung trong (vd 'Noi dung' de trong) -> thu ten cot tiep theo.
            if v is not None and not (isinstance(v,str) and not v.strip()):return v
            if not found:first,found=v,True
    return first
def cleaned(row):
    return {norm(k):v for k,v in row.items()}
_KHACHTRA_ON = __import__('os').environ.get('DATAMATE_KHACHTRA', '1') != '0'
def status(st):
    s=norm(st)
    if any(x in s for x in ('huy','cancel','khong giao duoc','giao that bai','giao khong thanh cong','bom hang','khach bom','failed')):return 'cancel'
    if any(x in s for x in ('tra hang','hoan tra','hoan hang','hang tra ve','doi tra','tra lai','returned','return')):return 'return'
    # v11 (02/11/2026): public dev_003 'Khach tra' (cot Trang thai giao), dev_011/dev_014 'khach mang tra' (Ghi chu)
    # chi bat DUNG cum nay -> khong dinh 'ghi so, khach tra het roi' (tra tien, dev_008)
    # 02/11/2026: set DATAMATE_KHACHTRA=0 -> quay ve cach v10 (ban phu v11k de do 63 cau doi dap an)
    if _KHACHTRA_ON and (s in ('khach tra','khach da tra hang','khach tra ve') or re.search(r'\bmang tra\b',s)):return 'return'
    return 'valid'
def empty_customer(c):
    s=norm(c)
    return s in ('','khach le','kl','le','khach vang lai')
def round_money(n):
    return int(n+0.5) if n>=0 else -int(-n+0.5)
def month_bounds(y,m):
    return dt.date(y,m,1),dt.date(y,m,calendar.monthrange(y,m)[1])
def previous_month(y,m):
    return (y-1,12) if m==1 else (y,m-1)

class Store:
    def __init__(self,p):
        self.path=p
        self.orders={}
        self.lines=[]
        self.products={}
        self.customers={}
        self.payments=[]
        self.data_dates=[]
        self.readme=(p/'README.md').read_text(encoding='utf-8',errors='ignore') if (p/'README.md').exists() else ''
        self._load()
        # v12 (12/11/2026): doc duoc don nhung KHONG don nao co tien (doanh thu dong hang = 0 va tong don = 0)
        # = doc lech cot (s83 hdr_en: 51095 don, doanh thu 0 -> 9 cau sai). Bo het, coi nhu khong doc duoc,
        # de cac luat doc file goc (v9/v10/v11) va abstain lo nhu truoc.
        if _ENHDR_ON and self.orders and not any(o['rev'] or o['total'] for o in self.orders.values()):
            self.orders={};self.lines=[];self.data_dates=[]
        self.orders_by_date=collections.defaultdict(list)
        self.lines_by_date=collections.defaultdict(list)
        for o in self.orders.values():self.orders_by_date[o['date']].append(o)
        for x in self.lines:self.lines_by_date[x['date']].append(x)
    def register_order(self,row, cols, fallback=None):
        oid=str(field(row,*cols['oid']) or fallback or '')
        rawday=field(row,*cols['day'])
        d=date(rawday)
        if d is None:d=partial_date(rawday,row)
        if not oid or d is None:return None
        st=status(field(row,*cols['status']))
        cust=field(row,*cols.get('cust',[]))
        channel=field(row,*cols.get('channel',[]))
        method=field(row,*cols.get('method',[]))
        method_norm=norm(method)
        method={'tien mat':'cash','tien tuoi':'cash','chuyen khoan':'transfer',
                'vi dien tu':'ewallet','ghi no':'debt','cod':'cod'}.get(method_norm,method)
        total=number(field(row,*cols.get('total',[])))
        if empty_customer(cust):cust=''   # 'kl', 'le', 'Khach le'... = khach vang lai, khong phai khach
        self.orders[oid]={'id':oid,'date':d,'status':st,'customer':re.sub(r'\s+',' ',str(cust or '')).strip(),'channel':str(channel or ''),'payment':str(method or ''),'total':total,'rev':0.0}
        self.data_dates.append(d)
        return oid
    def register_line(self,row,oid,cols):
        if not oid or oid not in self.orders:return
        product=re.sub(r'\s+',' ',str(field(row,*cols.get('product',[])) or '')).strip()   # 'Rau  muống' == 'Rau muống'
        sku=str(field(row,*cols.get('sku',[])) or '').strip()
        if not product and sku in self.products:product=self.products[sku]['name']
        if not sku and product in self.products:sku=product
        if not product and not sku:return
        qty=number(field(row,*cols.get('qty',[])))
        base=field(row,*cols.get('base',[]))
        base=number(base) if base not in (None,'') else qty
        amount=number(field(row,*cols.get('amount',[])))
        price=number(field(row,*cols.get('price',[])))
        unit=str(field(row,*cols.get('unit',[])) or '')
        self.lines.append({'oid':oid,'name':product,'sku':sku,'qty':qty,'base':base,'amount':amount,'price':price,'unit':unit,'date':self.orders[oid]['date']})
        self.orders[oid]['rev']+=amount
        if qty<0:self.orders[oid]['status']='return'
    def _load(self):
        files=list(self.path.iterdir())
        csvs={p.stem.lower():p for p in files if p.suffix.lower()=='.csv'}
        if 'don_hang' in csvs and 'chi_tiet_don' in csvs:
            self.load_csv_joined(csvs);return
        sqlitefiles=list(self.path.glob('*.sqlite'))
        if sqlitefiles:
            from sqlite_support import read_sqlite_store
            read_sqlite_store(self,sqlitefiles[0]);return
        # Single-file flat sales CSV and invoice-only CSV
        for p in files:
            if p.suffix.lower()!='.csv':continue
            data=read_csv(p)
            if not data:continue
            x=data[0]
            if field(x,'Mã hóa đơn','Mã GD','Số phiếu','Mã bill','Mã đơn') is None:continue
            if field(x,'Thành tiền','Tổng','Amount','Thanh tien','Tien hang','Tổng tiền','Giá trị hàng') is None:continue
            cols={'oid':['Mã hóa đơn','Mã GD','Số phiếu','Mã bill','Mã đơn'],
                  'day':['Ngày tháng','Ngày','Ngày bán','Ngày giao dịch'],
                  'status':['Kết quả','trang_thai','Trạng thái xử lý','Status','Tiến độ','Trạng thái đơn'],
                  'cust':['Đối tác','Tên khách','Khách hàng (tên)','Bên mua','Họ tên khách','Mã khách mua'],
                  'total':['TongTien','Tổng tiền hàng']}
            detail={'product':['Nội dung','Sản phẩm','Hàng bán','Mặt hàng'],
                    'qty':['so_luong','Sluong','SL bán'],
                    'base':['Quy ra ĐV lẻ','Số lượng lẻ'],
                    'amount':['Thanh tien','Tổng','Amount','Tien hang','Thành tiền'],
                    'price':['Giá bán','Giá bán lẻ','Giá 1 đv','Đơn giá (đ)'],
                    'unit':['Đơn vị (tính)','Đơn vị tính','dvt']}
            seen=set()
            for row in data:
                oid=str(field(row,*cols['oid']) or '')
                if not oid:continue
                if oid not in self.orders:self.register_order(row,cols)
                if field(row,*detail['product']) is not None:
                    sig=(oid,tuple(str(x) for x in row.values()))
                    if sig not in seen:self.register_line(row,oid,detail);seen.add(sig)
                else:
                    # Invoice-only data contains order revenue directly.
                    if oid in self.orders:self.orders[oid]['rev']=number(field(row,'Tien hang','Tổng tiền','Thanh tien','Giá trị hàng'))
            if self.orders:return
        # Generic Excel/POS schema adapter; never reads reference answers.
        from excel_support import read_excel_books
        read_excel_books(self,from_excel,field,number,norm)
    def load_csv_joined(self, csvs):
        # Header-driven join, no assumptions about business_id.
        if 'san_pham' in csvs:
            for r in read_csv(csvs['san_pham']):
                sku=str(field(r,'SKU','Mã sản phẩm bán','Mã HH','Mã hàng','Mã vạch') or '')
                name=str(field(r,'Sản phẩm','Tên SP','Tên sản phẩm','Tên hàng','ten_hang') or '')
                if sku:self.products[sku]={'name':name,'group':str(field(r,'Nhom hang','Danh mục','Nhóm hàng') or ''),'base_unit':str(field(r,'Đơn vị','Đơn vị cơ bản','Đơn vị tính') or '')}
        if 'khach_hang' in csvs:
            for r in read_csv(csvs['khach_hang']):
                cid=str(field(r,'ma_kh','Mã KH','Mã khách lẻ/sỉ','Mã khách') or '')
                if cid:self.customers[cid]={'name':str(field(r,'Khách lẻ/sỉ','Khách hàng (tên)','KH') or cid),'group':str(field(r,'Nhóm','Nhóm khách hàng','Loại khách') or '')}
        oc={'oid':['Mã chứng từ','Số phiếu','Mã đơn hàng','Số CT'],'day':['NgayBan','Ngày','Ngày bán','Date'],
            'status':['Xử lý','Tình trạng','Tình trạng đơn'], 'cust':['Số KH','Customer ID','Mã khách mua','Mã thẻ'],
            'channel':['Bán qua','Loại bán','Kênh đặt'],'method':['Phương thức TT','Trả bằng','Hình thức thanh toán'],
            'total':['Tổng bill','Tổng đơn','Phải thu','Thành tiền']}
        for r in read_csv(csvs['don_hang']):self.register_order(r,oc)
        detail={'oid':['Ma don','Mã đơn hàng','Số CT','Mã bill'],'sku':['ID SP','Mã mặt hàng','Mã hàng bán','Mã H.hóa'],
            'qty':['SL','SoLuong','S.L'],'base':['SL quy đổi','Số lượng lẻ','Quy ra ĐV lẻ'],
            'amount':['T.Tiền','Amount','Tiền bán','Cộng'],'price':['Giá đơn vị','Đơn giá (đ)','Giá 1 đv'],
            'unit':['Đơn vị (tính)','DVT','ĐV tính','dvt']}
        seen=set()
        for r in read_csv(csvs['chi_tiet_don']):
            oid=str(field(r,*detail['oid']) or '')
            sig=(oid,tuple(str(x) for x in r.values()))
            if sig in seen:continue
            seen.add(sig)
            self.register_line(r,oid,detail)
        if 'thanh_toan' in csvs:
            for r in read_csv(csvs['thanh_toan']):
                oid=str(field(r,'Số HĐ','Số CT','Mã giao dịch','Mã đơn') or '')
                d=date(field(r,'Thời gian thu','Ngày thu','Thời điểm'))
                amount=number(field(r,'Tiền','Giá trị','So tien'))
                if d and oid:self.payments.append({'oid':oid,'date':d,'amount':amount})
    @lru_cache(maxsize=512)
    def all_orders(self,start,end):
        return [o for day,rows in self.orders_by_date.items() if start<=day<=end for o in rows]
    @lru_cache(maxsize=512)
    def valid(self,start,end):
        return [o for o in self.all_orders(start,end) if o['status']=='valid']
    @lru_cache(maxsize=512)
    def active_lines(self,start,end):
        valid={o['id'] for o in self.valid(start,end)}
        return [x for day,rows in self.lines_by_date.items() if start<=day<=end for x in rows if x['oid'] in valid]
    def has_data(self,start,end):
        return self.data_dates and start<=max(self.data_dates) and end>=min(self.data_dates)

def periods(question,asof):
    q=norm(question);y=asof.year;m=asof.month
    x=re.search(r'(?:thang|thangs|th)\s*(\d{1,2})\s*(?:/|-|\s+nam\s+|\s+)\s*(20\d{2})',q)
    if x:
        mm,yy=int(x[1]),int(x[2])
        if 1<=mm<=12:return month_bounds(yy,mm),'month'
    x=re.search(r'(?:quy|q)\s*(\d)\s*(?:/|-|\s+nam\s+|\s+)\s*(20\d{2})',q)
    if x:
        qq,yy=int(x[1]),int(x[2])
        if 1<=qq<=4:return (dt.date(yy,(qq-1)*3+1,1),month_bounds(yy,qq*3)[1]),'quarter'
    if re.search(r'(?:tuan truoc|tuan roi|tuan vua roi)',q):
        end=asof-dt.timedelta(days=asof.weekday()+1);return(end-dt.timedelta(days=6),end),'lastweek'
    if 'tuan nay' in q:return (asof-dt.timedelta(days=asof.weekday()),asof),'week'
    if re.search(r'(\d+)\s+ngay gan nhat',q):
        n=int(re.search(r'(\d+)\s+ngay gan nhat',q)[1]);return (asof-dt.timedelta(days=n-1),asof),'recent'
    if re.search(r'(?<!\d)(\d{1,2})[/-](\d{1,2})[/-](20\d{2})',q) and 'ngay' in q:
        x=re.search(r'(?<!\d)(\d{1,2})[/-](\d{1,2})[/-](20\d{2})',q)
        try:d=dt.date(int(x[3]),int(x[2]),int(x[1]));return(d,d),'date'
        except:pass
    if re.search(r'tu dau nam|tu 1 1|dau nam toi nay',q):return(dt.date(y,1,1),asof),'ytd'
    if re.search(r'hom qua|hqua|bua qua|hum qua',q):d=asof-dt.timedelta(days=1);return (d,d),'yesterday'
    if re.search(r'hom nay|hnay|bua nay|hom ni',q):return(asof,asof),'today'
    if 'thang truoc' in q and 'so voi' not in q:
        yy,mm=previous_month(y,m);return month_bounds(yy,mm),'lastmonth'
    if 'thang nay' in q:return(dt.date(y,m,1),asof),'thismonth'
    return (None,None),'unknown'

def match_item(question,names):
    nq=norm(question)
    # Longest exact normalized name substring in question avoids incorrect matches.
    arr=[(len(norm(s)),s) for s in names if norm(s) and norm(s) in nq]
    if not arr:return None
    return max(arr)[1]
def output(x,t='number'):
    if t=='number':
        if isinstance(x,float): x=round_money(x) if x>=1 else round(x,2)
    return {'type':t,'answer':x}
def abstain():return {'type':'abstain'}
def calc(item,store):
    q=item['question'];s=norm(q);asof=date(item['as_of_date'])
    (start,end),kind=periods(q,asof)
    if start is None or not store.orders or not store.has_data(start,end):return abstain()
    cur=store.valid(start,end)
    allorders=store.all_orders(start,end)
    lines=store.active_lines(start,end)
    rev=sum(o['rev'] for o in cur)
    cancel=[o for o in allorders if o['status']=='cancel']
    names=sorted(set(x['name'] for x in store.lines if x['name']))
    selected=match_item(q,names)
    # Special: highest revenue day of a month
    if ('ngay nao' in s or 'ngay nao' in s) and any(p in s for p in ('cao nhat','nhieu tien nhat','dat nhat')):
        by=collections.defaultdict(float)
        for o in cur:by[o['date']]+=o['rev']
        if by:return output(min(by,key=lambda d:(-by[d],d)).isoformat(),'date')
        return abstain()
    # Product sale unit price on a specific day (all statuses included).
    if selected and ('gia ban' in s or 'don gia' in s or 'voi gia' in s or re.search(r'gia (bao nhieu|bn|bao nhieu tien)',s)):
        z=[x for x in store.lines if norm(x['name'])==norm(selected) and start<=x['date']<=end and x['price']>0]
        if z:
            if len(set(x['price'] for x in z))==1:return output(z[0]['price'])
            # multiple units/prices = ambiguous; abstain
        return abstain()
    # Product ranking
    if not selected and any(z in s for z in ('ban chay nhat','hang nao chay nhat','san pham ban chay','hang hot nhat','ban dc nhieu nhat')):
        by=collections.defaultdict(float)
        for x in lines:
            if norm(x['name'])!='phi phuc vu':by[x['name']]+=x['base']
        if by:
            return output(sorted(by,key=lambda n:(-by[n],n))[0],'string')
        return abstain()
    # Cancellation ratio
    if 'huy' in s and any(z in s for z in ('ti le','ty le','phan tram','%','ti trong')):
        return output(round(100*len(cancel)/len(allorders),2),'percent') if allorders else abstain()
    # Cancelled orders count
    if 'huy' in s and any(z in s for z in ('so don','may don','bao nhieu don','dem so don','bill','order','don hang bi huy','don bi huy','don hang huy','huy don')):
        return output(len(cancel))
    # Avg value/order
    if any(z in s for z in ('trung binh moi don','trung binh tren mot don','gia tri trung binh mot don','dthu binh quan moi don','doanh thu binh quan moi don')):
        return output(rev/len(cur)) if cur else abstain()
    # Re-sale by item
    if selected:
        itemlines=[x for x in lines if norm(x['name'])==norm(selected)]
        revenue_keywords=('doanh thu','dthu','tien ban','tienf','thu ve','bao nhieu tien','duoc bn tien','ban dc bn tien','ban duoc bao nhieu tien','ban hang duoc bao nhieu tien')
        if any(z in s for z in revenue_keywords):return output(sum(x['amount'] for x in itemlines))
        if any(z in s for z in ('bao nhieu','bn','may','so ','ban ra','ban dc','ban duoc')):
            return output(sum(x['base'] for x in itemlines))
        return abstain()
    # Revenue all shop
    if any(z in s for z in ('doanh thu','dthu','revenue','bao nhieu tien','bn tien','nhieu tien','ban dc tong cong','ban duoc tong cong')):
        if 'bao nhieu don' not in s and 'co may don' not in s:
            return output(rev)
    # Order count
    if any(z in s for z in ('so don','may don','bao nhieu don','nhieu bill','so bill','order','co bn don','co nhieu don','nhiu don','ddon')):
        return output(len(cur))
    return abstain()


# General question intents. Uses schema and text only; no business/question IDs or answers.
_base_calc=calc
def calc(item,store):
    q=item['question'];s=norm(q);asof=date(item['as_of_date'])
    (start,end),period=periods(q,asof)
    if start is None or not store.orders or not store.has_data(start,end):return abstain()
    cur=store.valid(start,end)
    orders=store.all_orders(start,end)
    lines=store.active_lines(start,end)
    revenue=sum(o['rev'] for o in cur)
    is_pct=any(k in s for k in ('%','phan tram','ti le','ty le','ti trong','tang truong')) or '%' in q
    is_growth=any(k in s for k in ('so voi thang','so vs thang','so voi cung ky','so cung ky','so vs cung ky','tang hay giam','tang giam','thay doi','tang truong','so voi ky','so vs th','thang lien truoc'))
    if 'huy' in s and ('ti le' in s or 'ty le' in s or 'phan tram' in s or '%' in q):
        return output(round(100*sum(o['status']=='cancel' for o in orders)/len(orders),2),'percent') if orders else abstain()
    if is_growth and not any(k in s for k in ('don huy','don bi huy')):
        if is_pct and period in ('month','thismonth','lastmonth'):
            all_months=re.findall(r'(?:thang|thangs|th)\s*(\d{1,2})\s*(?:/|-|\s+nam\s+|\s+)(20\d{2})',s)
            if len(all_months)>=2:
                prev_start,prev_end=month_bounds(int(all_months[1][1]),int(all_months[1][0]))
            elif ('nam truoc' in s or 'cung ky' in s):
                yy,mm=start.year-1,start.month
                prev_start,prev_end=month_bounds(yy,mm)
                if period=='thismonth':prev_end=min(prev_end,dt.date(yy,mm,min(end.day,calendar.monthrange(yy,mm)[1])))
            else:
                yy,mm=previous_month(start.year,start.month)
                prev_start,prev_end=month_bounds(yy,mm)
                if period=='thismonth':prev_end=dt.date(yy,mm,min(end.day,calendar.monthrange(yy,mm)[1]))
            prev=sum(o['rev'] for o in store.valid(prev_start,prev_end))
            if prev:return output(round(100*(revenue-prev)/prev,2),'percent')
        return abstain()
    # Debt settlements: payments on days strictly after purchase, only purchases on credit.
    if any(k in s for k in ('tra no','thu no','thu hoi no','cong no','tra bot no','khach no')):
        if any(k in s for k in ('tra no','thu no','thu hoi no','tra bot no','tra bot cong no')):
            total=0
            for p in store.payments:
                o=store.orders.get(p['oid'])
                if o and o['status']!='cancel' and norm(o['payment']) in ('debt','ghi no') and start<=p['date']<=end and p['date']>o['date']:
                    total+=p['amount']
            return output(total) if store.payments else abstain()
        return abstain()
    # Percentage of revenue in a product or customer group.
    if any(k in s for k in ('nhom hang','nhoms hang','nhom ','nhoms ','khach nhom')):
        groups={norm(v.get('group')):v.get('group') for v in store.products.values() if v.get('group')}
        match=sorted((g for g in groups if g and g in s),key=len,reverse=True)
        cg={norm(v.get('group')):v.get('group') for v in store.customers.values() if v.get('group')}
        cgroup=sorted((g for g in cg if g and g in s),key=len,reverse=True)
        if 'khach' in s and cgroup:
            group=cgroup[0]
            sub=sum(o['rev'] for o in cur if norm(store.customers.get(o['customer'],{}).get('group'))==group)
        elif match:
            group=match[0]
            sub=sum(x['amount'] for x in lines if norm(store.products.get(x['sku'],{}).get('group'))==group)
        else:return abstain()
        if is_pct:return output(round(100*sub/revenue,2),'percent') if revenue else abstain()
        if any(k in s for k in ('dthu','doanh thu','tien','bao nhieu')):return output(sub)
        return abstain()
    # Revenue by payment method or sales channel.
    labels=[('cod','cod','payment'),('tien mat','cash','payment'),('tien tuoi','cash','payment'),
       ('chuyen khoan','transfer','payment'),('vi dien tu','ewallet','payment'),
       ('zalo oa','zalo_oa','channel'),('dien thoai','phone','channel'),('tai quay','store','channel')]
    hits=[]
    for label,target,axis in labels:
        pos=s.find(label)
        if pos>=0:hits.append((pos,axis,target))
    for m in re.finditer(r'\b(?:tm|ck)\b',s):
        hits.append((m.start(),'payment','cash' if m.group()=='tm' else 'transfer'))
    if hits and ('don' in s or 'bill' in s or 'thanh toan' in s or 'doanh thu' in s or 'dthu' in s):
        hits=sorted(hits)
        selected=[]
        for pos,axis,target in hits:
            if (axis,target) not in selected:selected.append((axis,target))
        vals=[]
        for axis,target in selected:
            vals.append(sum(o['rev'] for o in cur if norm(o[axis])==norm(target)))
        if is_pct and len(vals)==1:return output(round(vals[0]/revenue*100,2),'percent') if revenue else abstain()
        if is_pct:return abstain()
        if len(vals)>=2 and any(k in s for k in ('moi loai','lan luot','so doanh thu','so dthu','voi doanh thu')):
            return output([round_money(x) for x in vals],'list')
        if len(vals)==1:return output(vals[0])
        return abstain()
    # Distinct customers or rankings based on valid orders and revenue.
    if re.search(r'(?:khach nao|top \d+ khach|(?:\d+ )?khach (?:mua|chi tieu) nhieu)',s):
        totals=collections.defaultdict(float)
        for o in cur:
            c=o['customer']
            if empty_customer(c):continue
            totals[c if store.customers else norm(c)]+=o['rev']
        if not totals:return abstain()
        ordered=sorted(totals,key=lambda x:(-totals[x],x))
        names=[store.customers.get(c,{}).get('name',c) if store.customers else c for c in ordered]
        m=re.search(r'(?:top|liet ke|cho toi|(?:^|\s))\s*(\d+)\s+khach',s)
        if not m:m=re.search(r'(?:top)\s*(\d+)',s)
        return output(names[:int(m[1])],'list') if m and int(m[1])<=20 else output(names[0],'string')
    # Ranking products, excluding service fees.
    if any(z in s for z in ('ban chay nhat','hang nao chay nhat','san pham ban chay','hang hot nhat','hang hot','hang nao ban nhieu','ban dc nhieu nhat')):
        by=collections.defaultdict(float)
        display={};codes={}
        for x in lines:
            key=norm(x['name'])
            if key=='phi phuc vu' or not key:continue
            by[key]+=x['base']
            display.setdefault(key,x['name'])
            codes[key]=x['sku'] or key
        if not by:return abstain()
        ranked=sorted(by,key=lambda key:(-by[key],codes[key]))
        m=re.search(r'(?:top|liet ke)\s*(\d+)\s*(?:mat hang|hang|san pham)?',s)
        if not m:m=re.search(r'\b(\d+)\s+(?:mat hang|hang|san pham)\s+(?:ban|chay|hot|nhieu)',s)
        if m and int(m[1])<=20:return output([display[x] for x in ranked[:int(m[1])]],'list')
        return output(display[ranked[0]],'string')
    # Several parallel counts or ranked results not implemented.
    if re.search(r'(top\s*\d+|liet ke|nhieu nhat|lon nhat)',s):
        # Day-ranking is a special supported question.
        if not (('ngay nao' in s or 'ngay naof' in s) and any(k in s for k in ('doanh thu','dthu','nhieu tien','cao nhat','dat nhat'))):
            return abstain()
    if ('ngay naof' in s or 'ngay nao' in s) and any(k in s for k in ('cao nhat','nhieu tien','nhieu nhat','dat nhat')):
        by=collections.defaultdict(float)
        for o in cur:by[o['date']]+=o['rev']
        if by:return output(min(by,key=lambda day:(-by[day],day)).isoformat(),'date')
        return abstain()
    # Count all-size beverages or product families using on-disk names.
    if ('size m' in s or 'size l' in s) and not any(k in s for k in ('gia','tang','giam')):
        size='(M)' if 'size m' in s else '(L)'
        return output(sum(x['base'] for x in lines if x['name'].lower().endswith(size.lower()) and norm(x['unit'])=='ly'))
    # Average orders, including common noisy abbreviations.
    if any(k in s for k in ('trung binh moi bill','binh quan moi bill','trung binh tren mot bill','gia tri trung binh mot don','trung binh mooix don','trung binh moi don','dthu binh quan moi don')):
        return output(revenue/len(cur)) if cur else abstain()
    # Restrict incomplete categories before generic revenue fallback.
    unsafe=('gia von','loi nhuan','lai gop','lai rong','nhap hang','phieu nhap',
       'ton kho','he so','ngay tang gia','gia moi','tang gia','tang len gia','so ngay',
       'don co doanh thu','don co dthu','hoa don co dthu','mat hang dc mua o',
       'mat hang duoc mua o','khach con no','nhan vien','nhom khach','thuoc ke don',
       'hoat chat','het han','duoc gia',)
    if is_pct:return abstain()
    if any(k in s for k in unsafe):return abstain()
    # Questions about explicit channels, price thresholds or inventories abstain until supported.
    if 'tu ' in s and ' tro len' in s:return abstain()
    return _base_calc(item,store)

def run(root,out=None,limit=0):
    qs=[json.loads(x) for x in (root/'questions.jsonl').open(encoding='utf-8')]
    if limit:qs=qs[:limit]
    stores={}
    answers=[]
    for i,q in enumerate(qs):
        b=q['business_id']
        if b not in stores:
            stores[b]=Store(root/'data'/b)
            print(f'Loaded {b}: orders={len(stores[b].orders)} lines={len(stores[b].lines)}',file=sys.stderr,flush=True)
        try:ans=calc(q,stores[b])
        except Exception as exc:
            print('ERROR',q['id'],repr(exc),file=sys.stderr);ans=abstain()
        answers.append({'id':q['id'],**ans})
    if out:
        with open(out,'w',encoding='utf-8') as f:
            for a in answers:f.write(json.dumps(a,ensure_ascii=False)+'\n')
    return answers

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--split',type=Path,required=True);p.add_argument('--out',type=Path,default=Path('predictions.jsonl'));p.add_argument('--limit',type=int,default=0)
    a=p.parse_args();run(a.split,a.out,a.limit)
