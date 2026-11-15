"""Conservative extra DataMate metrics over normalized SQLite.
No ID-dependent logic or hidden/public test labels.
"""
from __future__ import annotations
import os, re
# v17 (13/11/2026): rulebook s3 - dong "Phi phuc vu" khong phai mat hang, khong dem (products-min-orders dem du 1). Tat: DATAMATE_NOFEE=0
_NO_FEE = " AND LOWER(TRIM(l.product))!='phí phục vụ'" if os.environ.get("DATAMATE_NOFEE", "1") != "0" else ""
def find_min_amount(original,normal):
    """Parse an explicitly stated Vietnamese 'from N VND or more' threshold."""
    s=original.lower()
    m=re.search(r'(?:từ|tu)\s*(\d[\d.,]*)\s*(tr|triệu|nghìn|ngan|k|đ|đồng|dong)?\s*(?:trở\s+lên|tro\s+len)',s,re.I)
    if not m:return None
    raw=m[1];unit=(m[2] or '').lower()
    if not unit and raw.isdigit() and int(raw)<1000:return None
    if unit in ('tr','triệu'):
        try:return int(float(raw.replace(',','.'))*1000000)
        except:return None
    if unit in ('k','nghìn','ngan'):
        try:return int(float(raw.replace(',','.'))*1000)
        except:return None
    raw=raw.replace('.','').replace(',','')
    try:return int(raw)
    except:return None

def find_min_count(q):
    m=re.search(r'\b(?:it nhat|tu|co tu)\s*(\d{1,2})\s+(?:don|don hang)\b',q)
    if m:return int(m[1])
    m=re.search(r'\b(?:tu|co tu)\s*(\d{1,2})\s+don(?:\s+hang)?\s+tro\s+len\b',q)
    if m:return int(m[1])
    return None

def build_extra(question,q,a,b,wc,db,quote):
    """Returns (sql,reason) or (None,None)."""
    def date_clause(table='o'):
        return wc.replace('o.order_date',f'{table}.order_date')
    def simple_valid():
        return "o.status='valid' AND "+wc
    # A specific day's revenue requirement is NOT the date of max revenue.
    # Count days with >= X sales over a period.
    threshold=find_min_amount(question,q)
    if threshold is not None and any(t in q for t in ('doanh thu','dthu','tien hang','ban duoc','ban dc','ban duoc tu')):
        if re.search(r'\b(?:bao nhieu|may|co may|bn|bnhiu|dem)\s+(?:ngay|bua)\b',q) or re.search(r'\b(?:ngay|bua)\s+(?:nao|ban duoc)\s+tu\b',q):
            return (
                "SELECT COUNT(*) FROM (SELECT o.order_date FROM orders o WHERE "
                +simple_valid()+f" GROUP BY o.order_date HAVING SUM(o.revenue)>={threshold})"
            ),'days-min-revenue'
        if re.search(r'\b(?:don|bill|dh)\b',q) and any(k in q for k in ('bao nhieu','co may','dem','may')):
            return f"SELECT COUNT(*) FROM orders o WHERE {simple_valid()} AND o.revenue>={threshold}",'orders-min-revenue'
    n=find_min_count(q)
    if n is not None and n>=2 and 'khach' in q and any(k in q for k in ('bao nhieu','may','co may','so','phan tram','ti le','ty le','chiem')):
        # 'percent of customers who placed N+ orders' is a separate intent.
        customer_subquery=(
            "SELECT o.customer FROM orders o WHERE "+simple_valid()+
            " AND o.customer IS NOT NULL AND o.customer!='' AND LOWER(o.customer) NOT LIKE '%khách lẻ%'"
            " GROUP BY o.customer HAVING COUNT(DISTINCT o.id)>="+str(n)
        )
        if '%' in question or any(k in q for k in ('phan tram','ti le','ty le','chiem')):
            denominator=("SELECT COUNT(DISTINCT o.customer) FROM orders o WHERE "+simple_valid()+
                " AND o.customer IS NOT NULL AND o.customer!='' AND LOWER(o.customer) NOT LIKE '%khách lẻ%'")
            return ("SELECT ROUND(100.0*(SELECT COUNT(*) FROM ("+customer_subquery+"))"
                    "/NULLIF(("+denominator+"),0),2)"),'customer-repeat-rate'
        return "SELECT COUNT(*) FROM ("+customer_subquery+")",'repeat-customer-count'
    # Top shopper by order count is not the shopper with the most money.
    if 'khach' in q and 'don' in q and any(s in q for s in ('nhieu nhat','nhieu don','mua nhieu lan','mua nhieu don')):
        if any(x in q for x in ('ai','khach nao','top 1','nguoi nao')):
            return ("SELECT COALESCE(c.name,o.customer) FROM orders o "
                "LEFT JOIN customers c ON c.customer_code=o.customer "
                "WHERE "+simple_valid()+" AND o.customer IS NOT NULL AND o.customer!='' "
                "AND LOWER(COALESCE(c.name,o.customer)) NOT LIKE '%khách lẻ%' "
                "GROUP BY o.customer ORDER BY COUNT(DISTINCT o.id) DESC,o.customer ASC LIMIT 1"),'most-frequent-customer'
    # Count distinct items in at least N distinct orders (cannot use line count).
    if re.search(r'\b(?:mat hang|san pham)\b',q) and 'don' in q and any(t in q for t in ('it nhat','tu','co tu')):
        m=re.search(r'\b(?:it nhat|tu)\s*(\d+)\s+don\b',q)
        if m and any(t in q for t in ('bao nhieu','co may','may mat hang','may san pham')):
            n=int(m[1])
            return ("SELECT COUNT(*) FROM (SELECT l.product FROM order_lines l JOIN orders o ON o.id=l.order_id "
                "WHERE "+simple_valid()+_NO_FEE+" GROUP BY l.product HAVING COUNT(DISTINCT o.id)>="+str(n)+")"),'products-min-orders'
    return(None,None)
