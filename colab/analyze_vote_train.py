# Phan tich vote_train.jsonl (400 cau train luat dang abstain) - KHONG chay model.
import json, collections, sys, re
P = r'D:\workspacezalo\colab\vote_train.jsonl'
L = [json.loads(l) for l in open(P, encoding='utf-8')]
def ev(s):
    try: return eval(s) if isinstance(s, str) else s
    except Exception: return None
for d in L:
    d['agree_f'] = float(d.get('agree') or 0)
    d['pred_d'] = ev(d.get('pred')) or {}
    d['gold_d'] = ev(d.get('gold')) or {}
    s = d.get('sqls')
    try: s = json.loads(s) if isinstance(s, str) else (s or [])
    except Exception: s = []
    d['sql_l'] = s
    d['n_sql'] = len(s)
    d['n_uniq_sql'] = len(set(x.strip() for x in s if x))
    d['ptype'] = d['pred_d'].get('type')
    d['gtype'] = d['gold_d'].get('type')
print('N', len(L))
print('status', collections.Counter(d['status'] for d in L))
print('keys', list(L[0].keys()))

def table(name, keyf, thr=0.67):
    g = collections.defaultdict(lambda: [0, 0])
    for d in L:
        if d['agree_f'] < thr or d['status'] not in ('correct', 'wrong'): continue
        g[keyf(d)][0 if d['status'] == 'correct' else 1] += 1
    print(f'\n== {name} (agree>={thr}) : key  dung/sai  prec  net')
    for k, (c, w) in sorted(g.items(), key=lambda kv: -(kv[1][0] - kv[1][1])):
        print(f'  {str(k)[:40]:40s} {c:3d}/{w:3d}  {c/(c+w):.2f}  {c-w:+d}')

for thr in (0.34, 0.5, 0.67, 0.84, 1.0):
    c = sum(1 for d in L if d['agree_f'] >= thr and d['status'] == 'correct')
    w = sum(1 for d in L if d['agree_f'] >= thr and d['status'] == 'wrong')
    print(f'thr {thr}: {c}/{w} net {c-w:+d}')
table('business', lambda d: d['business_id'])
table('pred type', lambda d: d['ptype'])
table('gold type (tham khao)', lambda d: d['gtype'])
table('so SQL khac nhau', lambda d: d['n_uniq_sql'])
table('skip', lambda d: d.get('skip'))
def kw(d):
    q = d['question'].lower()
    for k, pat in [('percent', r'%|phan tram|phần trăm|ti le|tỉ lệ|tỷ lệ'), ('count', r'bao nhieu don|bnhiu don|so don|số đơn|bill|so bill|đơn'),
                   ('money', r'doanh thu|tien|tiền|dt|revenue'), ('top', r'top|nhieu nhat|nhiều nhất|cao nhat|cao nhất|ban chay|bán chạy'),
                   ('avg', r'trung binh|trung bình|tb\b'), ('yesno', r'co .* khong|có .* không|\?$')]:
        if re.search(pat, q): return k
    return 'other'
table('keyword', kw)
table('SQL co JOIN', lambda d: any(' join ' in x.lower() for x in d['sql_l']))
table('SQL co GROUP BY', lambda d: any('group by' in x.lower() for x in d['sql_l']))
table('SQL co LIMIT', lambda d: any('limit' in x.lower() for x in d['sql_l']))
# combo: number + agree 1.0 + all SQL identical
table('number & uniq_sql==1', lambda d: (d['ptype'], d['n_uniq_sql'] == 1), thr=0.0)
