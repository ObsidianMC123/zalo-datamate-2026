# Phan tich vote_public.jsonl (1000 cau) so voi bai nop tot nhat - KHONG chay model.
import json, collections
W = r'D:\workspacezalo'
V = [json.loads(l) for l in open(W + r'\colab\vote_public.jsonl', encoding='utf-8')]
S = {d['id']: d for d in (json.loads(l) for l in open(W + r'\submissions\public_strict_v3.jsonl', encoding='utf-8'))}
print('N vote', len(V), 'N sub', len(S))
print('keys', sorted(V[0].keys()))
def ag(d): return float(d.get('agree') or 0)
ans = [d for d in V if S.get(d['id'], {}).get('type') not in (None, 'abstain')]
abs_ = [d for d in V if S.get(d['id'], {}).get('type') in (None, 'abstain')]
print('strict_v3 tra loi', len(ans), 'abstain', len(abs_))
print('co truong rule:', sum('rule' in d for d in V), ' same_as_rule True:', sum(bool(d.get('same_as_rule')) for d in V))
# so khop Qwen voi strict_v3
def same(p, r):
    import sys; sys.path.insert(0, W + r'\pipeline')
    from qwen_sql_vote import score
    return p.get('type') != 'abstain' and score(p, dict(r, alias=[])) == 'correct'
c = collections.Counter()
for d in ans:
    p = d['pred']; p = eval(p) if isinstance(p, str) else p
    a = ag(d)
    k = 'qwen-abstain' if p.get('type') == 'abstain' else ('dong-y' if same(p, S[d['id']]) else 'khac')
    c[(k, '>=0.84' if a >= 0.84 else ('>=0.67' if a >= 0.67 else '<0.67'))] += 1
for k in sorted(c): print(' ', k, c[k])
print('cau strict abstain ma qwen agree>=0.84:', sum(1 for d in abs_ if ag(d) >= 0.84))
