"""General deterministic DataMate SQL verifier/planner over normalized POS SQLite.

No IDs or answer labels. This is the high-confidence part of a hybrid
Qwen + SQL agent; Qwen should handle unresolved semantic requests.
"""
from __future__ import annotations
import re, calendar, datetime as dt, unicodedata
from functools import lru_cache

def norm(s):
    s=unicodedata.normalize('NFD',str(s or '').lower())
    s=''.join(c for c in s if unicodedata.category(c)!='Mn')
    return re.sub(r'\s+',' ',re.sub(r'[^a-z0-9]+',' ',s.replace('đ','d'))).strip()

def sq(s):return "'"+str(s).replace("'","''")+"'"
def bd(col,a,b):
    return f"{col} >= {sq(a.isoformat())} AND {col} < {sq((b+dt.timedelta(days=1)).isoformat())}"
def month(y,m):
    return dt.date(y,m,1),dt.date(y,m,calendar.monthrange(y,m)[1])
def prior(y,m):return (y-1,12) if m==1 else (y,m-1)

def parse_period(question,asof):
    q=norm(question)
    m=re.search(r'\b(?:thang|thangs|thg|th)\s*(\d{1,2})\s*(?:/|-|\s+nam\s+|\s+)(20\d\d)\b',q)
    if m:
        mm,yy=int(m[1]),int(m[2])
        if 1<=mm<=12:return (*month(yy,mm),"explicit-month")
    # "tháng 7" without year
    m=re.search(r'\bthang\s*(\d{1,2})\b',q)
    if m:
        mm=int(m[1])
        if 1<=mm<=12:
            yy=asof.year if mm<=asof.month else asof.year-1
            return (*month(yy,mm),"month")
    qr=q.replace('hoom','hom').replace('hqua','hom qua').replace('hqua','hom qua')
    if any(s in qr for s in ('hom qua','hum qua','bua qua')):
        return (asof-dt.timedelta(days=1),asof-dt.timedelta(days=1),'yesterday')
    if 'hom nay' in qr or 'hnay' in qr or 'hom ni' in qr:
        return(asof,asof,'today')
    mq=re.search(r'\bquy\s*([1-4])\s*(?:/|-|\s+nam\s+|\s+)(20\d\d)\b',q)
    if mq:
        quarter,y=int(mq[1]),int(mq[2]);start_m=3*quarter-2
        return(dt.date(y,start_m,1),month(y,start_m+2)[1],'quarter')
    if 'thang nay' in q:
        return(dt.date(asof.year,asof.month,1),asof,'this-month')
    if 'thang truoc' in q or 'thang roi' in q:
        a,b=prior(asof.year,asof.month)
        return(*month(a,b),'previous-month')
    if 'tu dau nam' in q or 'dau nam toi nay' in q:
        return(dt.date(asof.year,1,1),asof,'year-to-date')
    if 'tuan nay' in q:
        return(asof-dt.timedelta(days=asof.weekday()),asof,'this-week')
    if 'tuan truoc' in q or 'tuan roi' in q:
        end=asof-dt.timedelta(days=asof.weekday()+1)
        return(end-dt.timedelta(days=6),end,'last-week')
    m=re.search(r'\b(\d{1,3})\s+ngay gan nhat\b',q)
    if m:
        days=int(m[1])
        if days<=366:return(asof-dt.timedelta(days=days-1),asof,'last-n-days')
    m=re.search(r'\bngay\s*(\d{1,2})\s+(\d{1,2})\s+(20\d\d)',q)
    if m:
        try:
            v=dt.date(int(m[3]),int(m[2]),int(m[1]))
            return(v,v,'explicit-date')
        except ValueError:pass
    return(None,None,'unknown')

def col(s,tbl="o"):return tbl+'.'+s
def time_for(a,b,table="o"):return bd(col("order_date",table),a,b)
def valid(a,b):
    return "SELECT * FROM orders o WHERE o.status='valid' AND "+time_for(a,b)

@lru_cache(maxsize=128)
def _fetch_names(db,table,field):
    try:return [x[0] for x in db.execute(f'SELECT DISTINCT {field} FROM {table} WHERE {field} IS NOT NULL') if x[0]]
    except Exception:return []
def match_name(question,items):
    q=norm(question)
    matches=[(len(norm(t)),str(t)) for t in items if norm(t) and norm(t) in q]
    return max(matches,default=(0,None))[1]

def build(question,as_of_date,db):
    """Return (sql,reason) for proven-safe patterns, else (None,reason)."""
    q=norm(question)
    asof=dt.date.fromisoformat(as_of_date)
    a,b,kind=parse_period(question,asof)
    if a is None:return None,'time-period-not-understood'
    wc=time_for(a,b)
    ovalid="o.status='valid'"
    from extended_templates import build_extra
    extra,extra_reason=build_extra(question,q,a,b,wc,db,sq)
    if extra:return extra,extra_reason
    # Outstanding balance is a snapshot, not sales within a period.
    if kind=='explicit-date' and any(x in q for x in ('con no','cong no','so no','no cua')):
        day=b.isoformat()
        outstanding=(
            "SELECT o.customer, MAX(0.0, o.total - COALESCE("
            "(SELECT SUM(p.amount) FROM payments p "
            f"WHERE p.order_id=o.id AND p.payment_date<={sq(day)}),0)) AS due "
            "FROM orders o "
            f"WHERE o.order_date<={sq(day)} AND o.status!='cancel' AND o.payment='debt'"
        )
        rank=re.search(r'\btop\s*(\d{1,2})\b',q)
        if rank and 'khach' in q:
            n=min(int(rank[1]),20)
            return (
                "SELECT COALESCE(c.name,b.customer) AS khach_hang,"
                "CAST(SUM(b.due)+0.5 AS INTEGER) AS so_tien_no "
                "FROM ("+outstanding+") b LEFT JOIN customers c ON c.customer_code=b.customer "
                "WHERE b.customer!='' AND b.customer IS NOT NULL "
                "GROUP BY b.customer HAVING SUM(b.due)>0 "
                "ORDER BY SUM(b.due) DESC,b.customer ASC LIMIT "+str(n)
            ),'top-customer-debt-snapshot'
        if 'bao nhieu' in q or 'tong cong' in q or 'so tien' in q:
            return ("SELECT CAST(COALESCE(SUM(due),0)+0.5 AS INTEGER) FROM ("+outstanding+")"),'total-debt-snapshot'
        return None,'unsupported-debt-snapshot'
    if re.search(r'tra.{0,8}no|thu.{0,8}no|tra bot|thu hoi no|thu hoi.{0,40}cong no',q):
        if any(x in q for x in ('tien','bao nhieu','thu duoc','tra bot','thu hoi','so tien')):
            return (
                "SELECT COALESCE(SUM(p.amount),0) FROM payments p JOIN orders o ON p.order_id=o.id "
                "WHERE o.payment='debt' AND o.status!='cancel' AND p.payment_date > o.order_date "
                "AND "+bd('p.payment_date',a,b)
            ),'debt-repayment'
        return None,'unsupported-debt'
    # Debt outstanding as of snapshot date, inventory, purchases, profit require different models
    if any(x in q for x in ('con no','cong no','ton kho','gia von','lai gop','lai rong',
        'loi nhuan','nhap hang','phieu nhap','hang het han','no den het','no lon nhat')):
        return None,'unsupported-accounting'
    cancel=bool(re.search(r'\bhuy\b',q))
    is_pct=any(x in q for x in ('ti le','ty le','phan tram','ti trong')) or ('%' in question)
    if cancel:
        if is_pct and ('don' in q or 'huy' in q):
            return (
                "SELECT ROUND(100.0*SUM(CASE WHEN o.status='cancel' THEN 1 ELSE 0 END)"
                "/NULLIF(COUNT(*),0),2) FROM orders o WHERE "+wc
            ),'cancel-rate'
        if any(t in q for t in ('so don','may don','bao nhieu don','don bi huy','don hang huy','don hang bi huy','don o trang thai huy','huy don','don trang thai huy','bill bi huy','co bn bill')):
            return "SELECT COUNT(*) FROM orders o WHERE o.status='cancel' AND "+wc,'cancel-count'
        return None,'cancel-ambiguous'

    def mrev(start,end):
        return "(SELECT COALESCE(SUM(o.revenue),0) FROM orders o WHERE o.status='valid' AND "+time_for(start,end)+")"
    def mord(start,end):
        return "(SELECT COUNT(*) FROM orders o WHERE o.status='valid' AND "+time_for(start,end)+")"
    # Growth and comparative revenue
    if any(x in q for x in ('tang truong','tang hay giam','hon hay kem','so voi','so vs','tang giam','tang hay giam','chênh','chenh','thay doi','cung ky nam truoc','tawng','giamr')):
        allm=re.findall(r'\b(?:thang|thangs|thg|th|t)\s*(\d{1,2})\s*(?:/|-|\s+nam\s+|\s+)(20\d{2}|\d{2})\b',q)
        if len(allm)>=2 and 1<=int(allm[1][0])<=12:
            by=int(allm[1][1]);by=2000+by if by<100 else by
            aa,bb=month(by,int(allm[1][0]))
        elif 'thang truoc' in q or 'thang roi' in q:
            aa,bb=month(*prior(a.year,a.month))
            if 'cung ky' in q or kind=='this-month':
                bb=dt.date(aa.year,aa.month,min(b.day,calendar.monthrange(aa.year,aa.month)[1]))
        elif 'cung ky' in q or 'nam truoc' in q:
            aa,bb=month(a.year-1,a.month)
        else:
            aa,bb=month(*prior(a.year,a.month))
            if kind=='this-month':
                bb=dt.date(aa.year,aa.month,min(b.day,calendar.monthrange(aa.year,aa.month)[1]))
        rv_cur=mrev(a,b)
        rv_prev=mrev(aa,bb)
        if any(x in q for x in ('doanh thu','dthu','ban duoc')) or 'dthu' in q:
            if is_pct or 'tang truong' in q or 'phan tram' in q:
                return f"SELECT ROUND(100.0*({rv_cur}-{rv_prev})/NULLIF({rv_prev},0),2)",'growth-pct'
            return f"SELECT ({rv_cur}-{rv_prev})",'revenue-difference'
        return None,'comparison-other-metric'

    # Product group revenue, share
    groups=_fetch_names(db,'products','product_group')
    group=match_name(question,groups)
    customer_groups=_fetch_names(db,'customers','customer_group')
    customer_group=match_name(question,customer_groups)
    if customer_group and 'khach' in q and any(x in q for x in ('doanh thu','dthu','ti trong','phan tram','tien hang','tien')):
        customer_group_sum=("SELECT COALESCE(SUM(o.revenue),0) FROM orders o "
            "JOIN customers c ON c.customer_code=o.customer "
            f"WHERE c.customer_group={sq(customer_group)} AND o.status='valid' AND {wc}")
        if is_pct:
            return f"SELECT ROUND(100.0*({customer_group_sum})/NULLIF({mrev(a,b)},0),2)",'customer-group-share'
        return customer_group_sum,'customer-group-revenue'
    if group and any(x in q for x in ('nhom hang','nhom','ti trong')) and any(x in q for x in ('doanh thu','dthu','tien','ti trong')):
        group_amount=("SELECT COALESCE(SUM(l.amount),0) FROM order_lines l "
            "JOIN orders o ON o.id=l.order_id JOIN products p ON p.sku=l.sku "
            f"WHERE p.product_group={sq(group)} AND o.status='valid' AND {wc}")
        if is_pct:
            return f"SELECT ROUND(100.0*({group_amount})/NULLIF({mrev(a,b)},0),2)",'group-share'
        return group_amount,'group-revenue'

    # Sales channel revenue. Each channel is a distinct category.
    channel_hits=[]
    for phrase,name in [('tai quay','store'),('dien thoai','phone'),('zalo oa','zalo_oa')]:
        pos=q.find(phrase)
        if pos>=0:channel_hits.append((pos,name))
    channel_hits.sort()
    if channel_hits and any(x in q for x in ('doanh thu','dthu','bao nhieu','tien','chiem','phan tram')):
        channels=[v for _,v in channel_hits]
        subs=[
           "(SELECT COALESCE(SUM(o.revenue),0) FROM orders o "
           f"WHERE o.status='valid' AND o.channel={sq(channel)} AND {wc})"
           for channel in channels]
        if len(subs)>1 and not is_pct:
            return " UNION ALL ".join("SELECT "+s for s in subs),'multiple-sales-channels'
        if len(subs)==1:
            if is_pct:return f"SELECT ROUND(100.0*{subs[0]}/NULLIF({mrev(a,b)},0),2)",'channel-share'
            return f"SELECT {subs[0]}",'sales-channel-revenue'
        return None,'ambiguous-sales-channel-share'

    # Payment channel: sum revenue per order payment type
    methods=[]
    for pattern,value in [('cod','cod'),('tien mat','cash'),('tien tuoi','cash'),('chuyen khoan','transfer'),
                          ('bang ck','transfer'),('bang tm','cash'),('vi dien tu','ewallet'),('ghi no','debt')]:
        match=re.search(r'\b'+re.escape(pattern)+r'\b',q)
        if match and value not in [x[1] for x in methods]:methods.append((match.start(),value))
    methods.sort()
    if len(methods)>1 and not is_pct and (any(x in q for x in ('moi ben','moi loai','voi doanh thu','so doanh thu')) or q.count('doanh thu')>=2):
        subs=[
          "(SELECT COALESCE(SUM(o.revenue),0) FROM orders o WHERE o.status='valid' "
          f"AND o.payment={sq(method)} AND {wc})" for _,method in methods
        ]
        return " UNION ALL ".join("SELECT "+s for s in subs),'multiple-payment-revenues'
    method=methods[0][1] if methods else None
    if method and ('doanh thu' in q or 'dthu' in q or 'tien' in q or 'thu' in q or is_pct):
        sub=f"(SELECT COALESCE(SUM(o.revenue),0) FROM orders o WHERE o.status='valid' AND o.payment={sq(method)} AND {wc})"
        if is_pct:return f"SELECT ROUND(100.0*{sub}/NULLIF({mrev(a,b)},0),2)",'payment-share'
        return f"SELECT {sub}",'payment-revenue'

    # Count items sold by their BASE unit, regardless of selling package.
    wanted_unit=None
    for phrase,unit in [('so lon','lon'),('bao nhieu lon','lon'),('bnhiu lon','lon'),
                        ('so dia','đĩa'),('bao nhieu dia','đĩa'),('so chai','chai'),
                        ('so ly','ly'),('bao nhieu ly','ly'),('bao nhiu lon','lon')]+(
                        [('so goi','gói'),('bao nhieu goi','gói')] if __import__('os').environ.get('DATAMATE_GOI','1')!='0' else []):  # v16 13/11/2026
        if phrase in q:wanted_unit=unit;break
    if wanted_unit and not re.search(r'\bsize\s*[ml]\b',q) and not match_name(question,_fetch_names(db,'products','name')+_fetch_names(db,'order_lines','product')) and not any(t in q for t in ('gia','doanh thu','dthu','nhom')):
        return ("SELECT COALESCE(SUM(l.base_quantity),0) FROM order_lines l "
                "JOIN products pr ON pr.sku=l.sku JOIN orders o ON o.id=l.order_id "
                f"WHERE o.status='valid' AND {wc} AND pr.base_unit={sq(wanted_unit)}"),'base-unit-quantity'

    # In many Excel/POS exports product catalog is incomplete.
    # Line-item descriptions remain the canonical fallback for name matching.
    products=_fetch_names(db,'products','name')+_fetch_names(db,'order_lines','product')
    item=match_name(question,products)
    if item:
        if kind=='explicit-date' and any(x in q for x in ('gia ban','don gia','gia bao nhieu','gia bn','gia mot')):
            return ("SELECT ROUND(l.unit_price*l.quantity/NULLIF(l.base_quantity,0),2) "
                "FROM order_lines l JOIN orders o ON o.id=l.order_id WHERE "
                +wc+f" AND l.product={sq(item)} AND l.base_quantity>0 "
                "ORDER BY l.unit_price*l.quantity/NULLIF(l.base_quantity,0) LIMIT 1"),'item-unit-price'
        base=f"FROM order_lines l JOIN orders o ON l.order_id=o.id WHERE {ovalid} AND {wc} AND l.product={sq(item)}"
        if any(x in q for x in ('doanh thu','dthu','tien ban','ban dc bao nhieu tien','ban duoc bao nhieu tien','thu ve','tienf','bnhiu tien','nhiu tien','nhieu tien')):
            return "SELECT COALESCE(SUM(l.amount),0) "+base,'product-revenue'
        if any(x in q for x in ('ban duoc','ban dc','ban ra','bao nhieu','may','so luong','bao nhiu','bao nhieu dia','bn dia')):
            return "SELECT COALESCE(SUM(l.base_quantity),0) "+base,'product-quantity'

    # Count all drinks of a stated size, identified by the suffix (M)/(L).
    size_match=re.search(r'\bsize\s*([ml])\b',q)
    if size_match and any(k in q for k in ('ban duoc','ban dc','bao nhieu','so ly')):
        suffix='('+size_match[1].upper()+')'
        return ("SELECT COALESCE(SUM(l.base_quantity),0) FROM order_lines l "
                "JOIN orders o ON l.order_id=o.id "
                f"WHERE o.status='valid' AND {wc} AND UPPER(TRIM(l.product)) LIKE {sq('%'+suffix)} "
                "AND (LOWER(l.unit) IN ('ly','lý') OR l.unit IS NULL OR l.unit='')"),'size-volume'
    # Grouped rankings.
    top=re.search(r'\b(?:top|liet ke)\s*(\d{1,2})\b',q)
    topn=min(int(top[1]),20) if top else None
    if not topn:
        cnt=re.search(r'\b(\d{1,2})\s+(?:khach|mat hang|san pham|hang)\s+(?:nao|chi tieu|mua|ban|hot|chay)',q)
        if cnt:topn=min(int(cnt[1]),20)
    singular_customer=(
        ("khach" in q and any(s in q for s in ('nhieu nhat','chi tieu nhieu nhat','mua nhieu tien nhat')))
        or ('ai mua hang nhieu tien nhat' in q)
    )
    if not topn and singular_customer:topn=1
    if topn and ('khach' in q or 'ai mua' in q):
        return (
            "SELECT COALESCE(c.name,o.customer) FROM orders o "
            "LEFT JOIN customers c ON c.customer_code=o.customer "
            "WHERE o.status='valid' AND "+wc+" AND o.customer IS NOT NULL "
            "AND LOWER(TRIM(o.customer)) NOT IN ('','khách lẻ','khach le','kl','lẻ','le','khách vãng lai','khach vang lai','vãng lai') "
            "AND LOWER(COALESCE(c.name,o.customer)) NOT LIKE '%khách lẻ%' AND LOWER(COALESCE(c.name,o.customer)) NOT LIKE '%vãng lai%' "
            "GROUP BY o.customer ORDER BY SUM(o.revenue) DESC,o.customer ASC "
            f"LIMIT {topn}"
        ),'top-customer' if singular_customer and topn==1 else 'top-customers'
    is_product_rank=any(x in q for x in ('ban chay','ban nhieu','hang hot','san pham hot','hang ban chay'))
    if is_product_rank or (topn and any(x in q for x in ('hang','san pham','mat hang','mon'))):
        select=("SELECT l.product FROM order_lines l JOIN orders o ON o.id=l.order_id "
            "WHERE o.status='valid' AND "+wc+" AND LOWER(l.product)!='phí phục vụ' "
            "GROUP BY l.product ORDER BY SUM(l.base_quantity) DESC,l.product ASC "
            f"LIMIT {topn or 1}")
        return select,'top-products'
    # Day ranking uses SUM of all orders per day.
    if any(x in q for x in ('ngay nao','ngay naof','ngay nao trong thang','ngay nao ban','ngay nao ban dat','ngay nao dthu')) or ('ngay' in q and any(t in q for t in ('ban dat nhat','ban nhieu tien nhat'))):
        return (
            "SELECT o.order_date FROM orders o WHERE o.status='valid' AND "+wc+
            " GROUP BY o.order_date ORDER BY SUM(o.revenue) DESC,o.order_date ASC LIMIT 1"
        ),'best-revenue-day'

    if any(x in q for x in ('binh quan moi don','trung binh moi don','trung binh tren mot don','gia tri trung binh','trung binh moi bill','binh quan moi bill','doanh thu binh quan')):
        return (
            "SELECT CAST(COALESCE(SUM(o.revenue),0)*1.0/NULLIF(COUNT(*),0)+0.5 AS INTEGER) "
            "FROM orders o WHERE o.status='valid' AND "+wc
        ),'average-order'

    if ('doanh thu' in q or 'dthu' in q or 'tien ban' in q or
        ('ban' in q and any(t in q for t in ('bao nhieu tien','bn tien','tong cong bn tien')))):
        return f"SELECT {mrev(a,b)}",'revenue'

    if any(x in q for x in ('so don','may don','bao nhieu don','bao nhiu don','don hang','nhieu bill','bao nhieu bill','soos don')):
        if any(x in q for x in ('bao nhieu','bao nhiu','may','so','tong')):
            return f"SELECT {mord(a,b)}",'orders-count'
    return None,'unhandled'

# Strict, independently tested Vietnamese calendar/abbreviation grammar.
# Replace old parser without changing business SQL templates.
from time_parse_v2 import parse_period
