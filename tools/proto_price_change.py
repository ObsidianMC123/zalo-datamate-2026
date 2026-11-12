"""Thu nghiem luat 'doi gia -> so luong N ngay sau vs N ngay truoc' tren train (co dap an).
In ra bien the nao khop gold nhieu nhat. KHONG sua pipeline.
  py -X utf8 tools\\proto_price_change.py
"""
import collections as C, datetime as dt, json, pathlib, re, sqlite3, sys
sys.path.insert(0, r'D:\workspacezalo\datamate')
sys.path.insert(0, r'D:\workspacezalo\pipeline')
from datamate_rule_planner import norm
T = pathlib.Path(r'C:\Users\PC\Downloads\train\train')
CACHE = pathlib.Path(r'D:\workspacezalo\cache\train_v4')
qs = [json.loads(l) for l in open(T / 'questions.jsonl', encoding='utf-8') if l.strip()]
gold = {g['id']: g for g in (json.loads(l) for l in open(T / 'answers.jsonl', encoding='utf-8') if l.strip())}
RX = re.compile(r'(len gia|tang gia|doi gia)')

def parse(q):
    s = norm(q)
    n = re.search(r'\b(\d{1,3}) ngay (?:ke tu|dau|tu)', s) or re.search(r'\b(\d{1,3}) ngay', s)
    d = re.search(r'\b(\d{1,2}) (\d{1,2}) (20\d\d)\b', s)
    price = re.search(r'len (?:gia )?(\d{1,3}(?:[ .]\d{3})*|\d+)\s*(k|d|dong)?', s)
    pv = None
    if price:
        pv = int(re.sub(r'\D', '', price[1])) * (1000 if price[2] == 'k' else 1)
    return (int(n[1]) if n else None,
            dt.date(int(d[3]), int(d[2]), int(d[1])) if d else None, pv)

def find_product(s, names):
    best = None
    for nm in names:
        k = norm(nm)
        if k and k in s and (best is None or len(k) > len(norm(best))):
            best = nm
    return best

def qty(db, prod, a, b, col, status):
    st = "AND o.status='valid'" if status == 'valid' else ("AND o.status!='cancel'" if status == 'noncancel' else '')
    return db.execute(f"SELECT COALESCE(SUM(l.{col}),0) FROM order_lines l JOIN orders o ON o.id=l.order_id "
                      f"WHERE LOWER(l.product) IN (SELECT LOWER(product) FROM order_lines WHERE product=?) AND o.order_date>=? AND o.order_date<? {st}",
                      (prod, a.isoformat(), b.isoformat())).fetchone()[0]

def change_date(db, prod, price):
    """Ngay dau tien ban voi don gia >= price (khi cau hoi khong ghi ngay)."""
    r = db.execute("SELECT MIN(o.order_date) FROM order_lines l JOIN orders o ON o.id=l.order_id "
                   "WHERE l.product=? AND ABS(l.unit_price-?)<0.5", (prod, price)).fetchone()[0]
    return dt.date.fromisoformat(r[:10]) if r else None

hits = C.Counter(); tot = 0; fails = C.Counter(); rows = []
for q in qs:
    s = norm(q['question'])
    if not RX.search(s):
        continue
    g = gold[q['id']]
    if g.get('type') != 'percent':
        fails['gold-not-pct:' + str(g.get('type'))] += 1
        continue
    tot += 1
    n, d, pv = parse(q['question'])
    p = CACHE / f"{q['business_id']}.sqlite"
    if not p.exists():
        fails['no-db'] += 1; continue
    db = sqlite3.connect(f'file:{p}?mode=ro', uri=True)
    names = [r[0] for r in db.execute('SELECT DISTINCT product FROM order_lines') if r[0]]
    prod = find_product(s, names)
    if not prod or not n:
        fails['no-prod' if not prod else 'no-n'] += 1; db.close(); continue
    dsrc = 'given'
    if d is None and pv:
        d = change_date(db, prod, pv); dsrc = 'inferred'
    if d is None:
        fails['no-date'] += 1; db.close(); continue
    ok = []
    for col in ('quantity', 'base_quantity'):
        for status in ('valid', 'noncancel', 'all'):
            after = qty(db, prod, d, d + dt.timedelta(days=n), col, status)
            before = qty(db, prod, d - dt.timedelta(days=n), d, col, status)
            if before:
                v = round(100.0 * (after - before) / before, 2)
                if abs(v - float(g['answer'])) < 0.006:
                    ok.append(f'{col}/{status}')
                    hits[f'{col}/{status}/{dsrc}'] += 1
    if not ok:
        fails['no-variant-match/' + dsrc] += 1
        rows.append(f"MISS {q['id']} {q['business_id']} n={n} d={d}({dsrc}) prod={prod} gold={g['answer']} | {q['question'][:110]}")
    db.close()
print('total pct gold', tot)
for k, v in hits.most_common():
    print(f'  match {k}: {v}')
print('fails', dict(fails))
for r in rows[:25]:
    print(r)
