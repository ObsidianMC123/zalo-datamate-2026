"""15/11/2026: cham submission do GitHub Actions (docker-llm, split=train) chay ra tren de train 3000 cau.
  py -X utf8 tools\\s151_eval_ci_train.py <submission.jsonl> [ten_log]  -> logs\\s151_<ten_log>.txt
Dap an: C:\\Users\\PC\\Downloads\\train\\train\\answers.jsonl (KHONG dua len GitHub). Dung scorer local pipeline\\common.score.
"""
import collections, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline'))
from common import score  # noqa

ANS = pathlib.Path(r'C:\Users\PC\Downloads\train\train\answers.jsonl')
QS = pathlib.Path(r'C:\Users\PC\Downloads\train\train\questions.jsonl')
sub_path = pathlib.Path(sys.argv[1])
tag = sys.argv[2] if len(sys.argv) > 2 else 'ci_train'
rd = lambda p: [json.loads(l) for l in p.read_text(encoding='utf-8').splitlines() if l.strip()]
gold = {r['id']: r for r in rd(ANS)}
qs = {r['id']: r for r in rd(QS)}
sub = {r['id']: (r['pred'] if isinstance(r.get('pred'), dict) else r) for r in rd(sub_path)}  # ho tro ca log *_train.jsonl (co 'pred')
tot = collections.Counter(); biz = collections.defaultdict(collections.Counter); typ = collections.defaultdict(collections.Counter)
wrong = []
for i, g in gold.items():
    p = sub.get(i, {'id': i, 'type': 'abstain'})
    res = score(p, g)
    tot[res] += 1; biz[qs[i]['business_id']][res] += 1; typ[g.get('type')][res] += 1
    if res == 'wrong':
        wrong.append(f"{qs[i]['business_id']} {i} | {qs[i]['question']} | pred={json.dumps(p, ensure_ascii=False)[:120]} | gold={json.dumps(g, ensure_ascii=False)[:120]}")
N = len(gold)
pa = lambda c: (c['correct'] - c['wrong']) / max(1, sum(c.values()))
out = [f"file {sub_path} | {len(sub)} dong | thieu {sum(1 for i in gold if i not in sub)}",
       f"TONG N={N} dung={tot['correct']} sai={tot['wrong']} bo={tot['abstain']} PA={pa(tot):+.4f}", '', 'theo biz:']
out += [f"  {b} n={sum(c.values()):3d} dung={c['correct']:3d} sai={c['wrong']:3d} bo={c['abstain']:3d} PA={pa(c):+.3f}" for b, c in sorted(biz.items())]
out += ['', 'theo type gold:'] + [f"  {t} {dict(c)} PA={pa(c):+.3f}" for t, c in sorted(typ.items(), key=lambda x: str(x[0]))]
out += ['', f'{len(wrong)} cau sai:'] + wrong
(ROOT / 'logs' / f's151_{tag}.txt').write_text('\n'.join(out), encoding='utf-8')
print('\n'.join(out[:2]))
