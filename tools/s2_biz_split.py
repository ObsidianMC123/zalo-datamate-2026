"""Buoc 2 lo trinh: cham v5 theo TUNG cua hang train + uoc diem 'trung thuc' tren cac cua hang
ma ban sua adapter v4 KHONG dong toi (so v2 -> v4 khong doi trang thai cau nao).
  py -X utf8 tools\\s2_biz_split.py
"""
import collections as C, json, random, statistics as S

def load(p):
    return {d['id']: d for d in (json.loads(l) for l in open(p, encoding='utf-8') if l.strip())}

L = r'D:\workspacezalo\logs'
v5 = load(L + r'\v5_train.jsonl')
v4 = load(L + r'\v4_train.jsonl')
v2 = load(L + r'\train_eval_details_v2.jsonl')

biz = C.defaultdict(C.Counter)
chg = C.Counter()
for i, d in v5.items():
    b = d['business_id']
    biz[b][d['status']] += 1
    if i in v2 and v2[i]['status'] != v4[i]['status']:
        chg[b] += 1

def pa(c):
    n = sum(c.values())
    return (c['correct'] - c['wrong']) / n if n else 0.0

print(f"{'biz':8} {'n':>4} {'dung':>5} {'sai':>4} {'bo':>5} {'PA':>8} {'prec':>6} {'v2->v4 doi':>10}")
rows = []
for b in sorted(biz):
    c = biz[b]; n = sum(c.values()); a = c['correct'] + c['wrong']
    prec = c['correct'] / a if a else 0
    rows.append((b, pa(c), chg[b]))
    print(f"{b:8} {n:4} {c['correct']:5} {c['wrong']:4} {c['abstain']:5} {pa(c):+8.4f} {prec:6.3f} {chg[b]:10}")

tot = sum(biz.values(), C.Counter())
print('\nTONG v5 train PA', f'{pa(tot):+.4f}', dict(tot))
pas = [r[1] for r in rows]
print(f'PA theo cua hang: trung binh {S.mean(pas):+.4f}  trung vi {S.median(pas):+.4f}  min {min(pas):+.4f}  max {max(pas):+.4f}')
random.seed(0)
bs = sorted(S.mean(random.choices(pas, k=14)) for _ in range(5000))
print(f'Boc ngau nhien 14 cua hang (giong public): 5%={bs[250]:+.4f}  50%={bs[2500]:+.4f}  95%={bs[4750]:+.4f}')
for thr in (0, 3, 10):
    keep = [b for b, _, k in rows if k <= thr]
    c = sum((biz[b] for b in keep), C.Counter())
    print(f'Cua hang adapter v4 doi <= {thr} cau: {len(keep)} biz, PA {pa(c):+.4f} {dict(c)}')
