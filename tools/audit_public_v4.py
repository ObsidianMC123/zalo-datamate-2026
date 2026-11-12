"""Buoc 2+3 (02/11/2026 plan): soat public v4 theo doanh nghiep + chia cau abstain theo ly do.
Chi doc checkpoint + cache DB + file du lieu, KHONG dung dap an (public khong co dap an).
  py -X utf8 tools\\audit_public_v4.py > logs\\audit_public_v4.txt
"""
import collections as C, json, pathlib, sqlite3, re
ROOT = pathlib.Path(r'D:\workspacezalo')
PUB = pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test')
ck = json.loads((ROOT / 'logs' / 'public_test_checkpoint.json').read_text(encoding='utf-8'))
sub = {json.loads(l)['id']: json.loads(l) for l in open(ROOT / 'submissions' / 'public_v4.jsonl', encoding='utf-8') if l.strip()}
gate = json.loads((ROOT / 'config' / 'gate.json').read_text(encoding='utf-8'))['kinds']

def reason(c, final):
    if final['type'] != 'abstain':
        return 'ANSWERED'
    p, k, info = c['pred'], c['kind'], str(c.get('info') or '')
    if p['type'] != 'abstain':
        return 'gated:' + k
    if k in ('no-rule', None, ''):
        return 'no-rule'
    if k in ('empty-business-data', 'planner-error'):
        return k
    if info.startswith('strict:'):
        return 'strict:' + info[7:].split(':')[0]
    if info.startswith('sql-error'):
        return 'sql-error'
    return info.split(':')[0] or 'abstain-other'

print('=== B2. THEO DOANH NGHIEP (public v4) ===')
print(f"{'biz':8} {'n':>4} {'tra loi':>7} {'abst':>5} {'%TL':>5} | orders  lines  products customers payments | ngay min..max | status")
bybiz = C.defaultdict(list)
for qid, c in ck.items():
    bybiz[c['business_id']].append((qid, c))
for biz in sorted(bybiz):
    rows = bybiz[biz]
    n = len(rows); ans = sum(sub[q]['type'] != 'abstain' for q, _ in rows)
    db = sqlite3.connect(f"file:{ROOT / 'cache' / 'public_v4b' / (biz + '.sqlite')}?mode=ro", uri=True)
    o, l, p, cu, pa = (db.execute(f'select count(*) from {t}').fetchone()[0] for t in ('orders', 'order_lines', 'products', 'customers', 'payments'))
    dmin, dmax = db.execute('select min(order_date), max(order_date) from orders').fetchone()
    st = ','.join(f'{s}:{k}' for s, k in db.execute('select status,count(*) from orders group by status'))
    db.close()
    files = sorted(x.name for x in (PUB / 'data' / biz).iterdir())
    print(f"{biz:8} {n:4} {ans:7} {n-ans:5} {100*ans/n:4.0f}% | {o:6} {l:6} {p:6} {cu:6} {pa:6} | {dmin}..{dmax} | {st}")
    print(f"           files: {files}")

print()
print('=== B3. 662 CAU ABSTAIN: LY DO x KIND ===')
rc = C.Counter(); rk = C.Counter(); bizr = C.defaultdict(C.Counter)
for qid, c in ck.items():
    r = reason(c, sub[qid])
    if r == 'ANSWERED':
        continue
    rc[r] += 1; rk[(r, c['kind'])] += 1; bizr[c['business_id']][r] += 1
print('-- theo ly do --')
for r, k in rc.most_common():
    print(f'{k:5}  {r}')
print('-- top (ly do, kind) --')
for (r, k), v in rk.most_common(40):
    print(f'{v:5}  {r:40} {k}')
print('-- ly do theo doanh nghiep --')
for b in sorted(bizr):
    print(b, dict(bizr[b].most_common(6)))
print()
print('=== Vi du 8 cau moi nhom lon (de lam bo chan/luat moi) ===')
ex = C.defaultdict(list)
for qid, c in ck.items():
    r = reason(c, sub[qid])
    if r != 'ANSWERED' and len(ex[r]) < 8:
        ex[r].append(f"{qid} [{c['business_id']}] kind={c['kind']} | {c['question']}")
for r, _ in rc.most_common(8):
    print('##', r)
    for s in ex[r]:
        print('   ', s)
