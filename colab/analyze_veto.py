# Phan tich ket qua Kaggle V3 (veto) - 1280 cau TRAIN luat strict_v3 da tra loi. KHONG chay model.
import json, collections as C
W = r'D:\workspacezalo\colab'
R = []
for i in (0, 1):
    R += [json.loads(l) for l in open(fr'{W}\vote_answered{i}.jsonl', encoding='utf-8')]
def P(x):
    return eval(x) if isinstance(x, str) else x
for d in R:
    d['agree'] = float(d.get('agree') or 0)
    d['same'] = str(d.get('same_as_rule')) == 'True'
    d['rtype'] = P(d['rule']).get('type')
    d['qtype'] = P(d['pred']).get('type')
print('N', len(R), 'rule status', C.Counter(d['rule_status'] for d in R))
print('qwen status', C.Counter(d['status'] for d in R))

def show(name, f):
    sel = [d for d in R if f(d)]
    c = C.Counter(d['rule_status'] for d in sel)
    print(f'  {name:40s} n={len(sel):4d} luat dung={c["correct"]:4d} sai={c["wrong"]:4d}  VETO net={c["wrong"] - c["correct"]:+d}')

print('\nVETO = bo (abstain) cau luat khi Qwen KHONG dong y:')
for t in (0.0, 0.34, 0.5, 0.67, 0.84, 1.0):
    show(f'khac & agree>={t}', lambda d, t=t: not d['same'] and d['agree'] >= t and d['qtype'] != 'abstain')
show('qwen abstain/skip', lambda d: d['qtype'] == 'abstain')
print('\nTheo type luat (khac & agree>=0.84):')
for ty in sorted({d['rtype'] for d in R}):
    show(f'type={ty}', lambda d, ty=ty: d['rtype'] == ty and not d['same'] and d['agree'] >= 0.84)
print('\nTheo type luat (tat ca, dong-y vs khac):')
for ty in sorted({d['rtype'] for d in R}):
    show(f'{ty} dong-y', lambda d, ty=ty: d['rtype'] == ty and d['same'])
    show(f'{ty} khac', lambda d, ty=ty: d['rtype'] == ty and not d['same'])
print('\nTheo kind (khac, agree>=0.84) - top 15 theo so sai:')
kc = C.defaultdict(C.Counter)
for d in R:
    if not d['same'] and d['agree'] >= 0.84:
        kc[d.get('kind') or '?'][d['rule_status']] += 1
print('  (khong co truong kind trong vote file)' if set(kc) == {'?'} else '')
print('\nREPLACE = khi khac & agree>=t, dung dap an Qwen thay luat:')
for t in (0.67, 0.84, 1.0):
    sel = [d for d in R if not d['same'] and d['agree'] >= t and d['qtype'] != 'abstain']
    old = sum(1 if d['rule_status'] == 'correct' else -1 for d in sel)
    new = sum(1 if d['status'] == 'correct' else (-1 if d['status'] == 'wrong' else 0) for d in sel)
    print(f'  t={t}: n={len(sel)} diem luat={old:+d} diem qwen={new:+d} chenh={new - old:+d}')
print('\nBusiness co ti le luat sai cao nhat (>=10 cau):')
bc = C.defaultdict(C.Counter)
for d in R:
    bc[d['business_id']][d['rule_status']] += 1
for b, c in sorted(bc.items(), key=lambda x: -x[1]['wrong'] / max(1, sum(x[1].values())))[:10]:
    if sum(c.values()) >= 10:
        print(f'  {b}: dung={c["correct"]} sai={c["wrong"]}')
