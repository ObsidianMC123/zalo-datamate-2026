"""VETO: bo (abstain) nhung cau luat da tra loi ma Qwen-vote ra dap an KHAC voi agree >= nguong.
  py -X utf8 pipeline\\veto_vote.py --base submissions\\public_strict_v3.jsonl --vote colab\\vote_public.jsonl \\
      --min-agree 0.84 --out submissions\\public_veto_v4.jsonl
Nguong chon theo colab\\analyze_veto.py (do tren train, Kaggle V3).
"""
import argparse, json, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from qwen_sql_vote import score  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument('--base', required=True)
ap.add_argument('--vote', required=True)
ap.add_argument('--min-agree', type=float, default=0.84)
ap.add_argument('--qwen-abstain', action='store_true', help='veto ca cau Qwen khong ra dap an nao')
ap.add_argument('--out', required=True)
a = ap.parse_args()

rd = lambda p: [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()]  # noqa: E731
base = rd(a.base)
vote = {}
for v in rd(a.vote):
    p = v['pred']
    v['pred'] = eval(p) if isinstance(p, str) else p
    vote[v['id']] = v
n_veto = 0
out = []
for b in base:
    v = vote.get(b['id'])
    if b.get('type') != 'abstain' and v:
        p = v['pred']
        if p.get('type') == 'abstain':
            hit = a.qwen_abstain
        else:
            hit = float(v['agree']) >= a.min_agree - 1e-9 and score(p, dict(b, alias=[])) != 'correct'
        if hit:
            b = {'id': b['id'], 'type': 'abstain'}
            n_veto += 1
    out.append(b)
with open(a.out, 'w', encoding='utf-8') as f:
    for r in out:
        f.write(json.dumps(r, ensure_ascii=False) + '\n')
ans = sum(r.get('type') != 'abstain' for r in out)
print(f'veto {n_veto} cau -> tra loi {ans} / abstain {len(out) - ans} -> {a.out}')
