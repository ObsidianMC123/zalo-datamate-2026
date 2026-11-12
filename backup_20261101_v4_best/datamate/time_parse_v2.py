"""Vietnamese period resolver for DataMate. Grammar-based, no sample IDs/answers.
Returns inclusive (start_date,end_date,source_tag); None when ambiguous.
"""
from __future__ import annotations
import datetime as dt,calendar,re,unicodedata
def norm(x):
    x=unicodedata.normalize('NFD',str(x or '').lower())
    x=''.join(c for c in x if unicodedata.category(c)!='Mn').replace('đ','d')
    return re.sub(r'\s+',' ',re.sub(r'[^a-z0-9/% -]',' ',x)).strip()
def mon(y,m):
    return(dt.date(y,m,1),dt.date(y,m,calendar.monthrange(y,m)[1]))
def year(v):
    n=int(v);return 2000+n if n<100 else n
def parse_period(question,asof):
    q=norm(question)
    if isinstance(asof,str):asof=dt.date.fromisoformat(asof[:10])
    # Price event / promotional comparisons need paired custom windows.
    # A single calendar month would silently misread these questions.
    if (re.search(r'\bngay\s+\d{1,2}\s*/\s*\d{1,2}\s*/\s*(?:20)?\d{2}\b',q)
       and re.search(r'\b(?:ngay|bua)\s+(?:lien\s+)?truoc\b|ke tu|tu ngay|tang gia|len gia',q)
       and re.search(r'\d+\s+ngay',q)):
        return(None,None,'multi-window-ambiguous')
    # Date explicit, e.g. "ngày 09/05/2026", "hôm 09/05/2026".
    # Not equivalent to a month, which may also be present in the question.
    dm=re.search(r'\b(?:ngay|hom|mung)\s+(\d{1,2})\s*[/.\-]\s*(\d{1,2})\s*[/.\-]\s*(20\d{2}|\d{2})\b',q)
    if dm:
        try:
            d=dt.date(year(dm[3]),int(dm[2]),int(dm[1]))
            return(d,d,'explicit-date')
        except ValueError:pass
    dm=re.search(r'\b(?:ngay|hom|mung)\s+(\d{1,2})\s+(\d{1,2})\s+(20\d{2})\b',q)
    if dm:
        try:
            d=dt.date(year(dm[3]),int(dm[2]),int(dm[1]))
            return(d,d,'explicit-date')
        except ValueError:pass
    # Natural date windows before any single-month fallback.
    if re.search(r'\b(?:hom qua|hoom qua|hum qua|bua qua|hqua|h qua|homq)\b',q):
        d=asof-dt.timedelta(days=1);return(d,d,'yesterday')
    if re.search(r'\b(?:tu dau nam|dau nam den hom nay|dau nam toi nay|tu dau nam toi nay)\b',q):
        return(dt.date(asof.year,1,1),asof,'year-to-date')
    if re.search(r'\b(?:hom nay|hoom nay|bua nay|hom ni|hnay|bay gio|homnay)\b',q):
        return(asof,asof,'today')
    if re.search(r'\b(?:tuan truoc|tuan roi|tuan vua roi|tuan trc)\b',q):
        end=asof-dt.timedelta(days=asof.weekday()+1)
        return(end-dt.timedelta(days=6),end,'last-week')
    if 'tuan nay' in q:
        return(asof-dt.timedelta(days=asof.weekday()),asof,'this-week')
    if re.search(r'\b(?:thang nay|th nay|thg nay|th ni)\b',q):
        return(dt.date(asof.year,asof.month,1),asof,'this-month')
    explicit_reference=re.search(r'\b(?:thang|thg|th|t)\s*\d{1,2}\s*(?:/|-|\s+nam\s+|\s+)(?:20\d{2}|\d{2})\b',q)
    if not explicit_reference and re.search(r'\b(?:thang truoc|thang roi|thang vua roi|thang trc)\b',q):
        y,m=(asof.year-1,12) if asof.month==1 else (asof.year,asof.month-1)
        return(*mon(y,m),'previous-month')
    m=re.search(r'\b(\d{1,3})\s+ngay\s+(?:gan\s+nhat|vua\s+qua|qua)\b',q)
    if m:
        n=int(m[1])
        if 1<=n<=366:return(asof-dt.timedelta(days=n-1),asof,'last-n-days')
    # Quarter: "quý 2 năm 2025", "Q3/25".
    m=re.search(r'\b(?:quy|q)\s*([1-4])\s*(?:/|-|\s+nam\s+|\s+)(20\d{2}|\d{2})\b',q)
    if m:
        qn,y=int(m[1]),year(m[2])
        start=3*(qn-1)+1
        return(dt.date(y,start,1),mon(y,start+2)[1],'quarter')
    # Explicit named month and "T5/25", "th 3/26" aliases.
    # Exclude 'thứ' because Vietnamese weekdays never identify a month.
    m=re.search(r'\b(?:thang|thang[s]?|thg|th|t)\s*(\d{1,2})\s*(?:/|-|\s+nam\s+|\s+)(20\d{2}|\d{2})\b',q)
    if not m:
        # Bare "8/26", "05/2026", "6-2025"; safely only month/year when no leading 'ngày'.
        m=re.search(r'(?<!\d)(\d{1,2})\s*[/\-]\s*(20\d{2}|\d{2})\b',q)
    if m:
        mo,yr=int(m[1]),year(m[2])
        if 1<=mo<=12 and 2020<=yr<=2035:return(*mon(yr,mo),'explicit-month')
    # Month only ("tháng 7" relative to as_of_date); too dangerous if month in question is actually day.
    m=re.search(r'\b(?:thang|thg)\s*(\d{1,2})\b',q)
    if m:
        mo=int(m[1])
        if 1<=mo<=12:
            yr=asof.year if mo<=asof.month else asof.year-1
            return(*mon(yr,mo),'month-inferred-year')
    return(None,None,'unknown')
if __name__=='__main__':
    tests=[
        ('Thang 10 nam 2025 co may khach mua tu 5 don tro len?',dt.date(2026,10,31),'2025-10-01'),
        ('T5/2025 trung bình mỗi đơn giá trị bnhiu?',dt.date(2026,10,31),'2025-05-01'),
        ('dthu th 3/26 so th 3/25',dt.date(2026,10,31),'2026-03-01'),
        ('8/26 tiền bán ca chiều',dt.date(2026,10,31),'2026-08-01'),
        ('hôm 09/05/2026 bán ra',dt.date(2026,10,31),'2026-05-09'),
        ('quý 2 năm 2025',dt.date(2026,10,31),'2025-04-01'),
        ('bữa nay có bao nhiêu đơn',dt.date(2026,10,31),'2026-10-31'),
        ('7 ngay gan nhat',dt.date(2026,10,31),'2026-10-25'),
        ('từ đầu năm tới hết hnay',dt.date(2026,10,31),'2026-01-01'),
    ]
    for q,asof,want in tests:
        got=parse_period(q,asof)
        assert got[0] and got[0].isoformat()==want,(q,got,want)
    print('UNIT_TESTS_PASSED',len(tests))
